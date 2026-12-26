import asyncio
import logging
import random
import time

from collections import deque
from time import perf_counter

from deepeval.models import DeepEvalBaseLLM
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage
from openai import APIConnectionError, APITimeoutError

from experiments.config import get_evaluation_settings
from experiments.evaluators.judge_tracking import (
    JudgeCallRecord,
    extract_judge_call,
)


logger = logging.getLogger(__name__)


class GroqEvaluator(DeepEvalBaseLLM):
    """Configurable LLM judge using a direct OpenAI-compatible API."""

    def __init__(self):
        self.settings = get_evaluation_settings()

        if not self.settings.judge_api_key.get_secret_value():
            raise ValueError("JUDGE_API_KEY is not configured.")

        self.model_name = self.settings.judge_model
        self.call_records: list[JudgeCallRecord] = []

        # Track requests and token consumption over a rolling minute.
        self.request_history = deque()
        self.token_history = deque()

        self.model = ChatOpenAI(
            model=self.model_name,
            api_key=self.settings.judge_api_key,
            base_url=self.settings.judge_base_url,
            temperature=self.settings.judge_temperature,
            timeout=self.settings.judge_timeout,
            max_retries=0,
            include_response_headers=True,
        )

        logger.info(
            "Judge initialized: model=%s, timeout=%s, rpm=%s, tpm=%s",
            self.model_name,
            self.settings.judge_timeout,
            self.settings.judge_requests_per_minute,
            self.settings.judge_tokens_per_minute,
        )

    def load_model(self):
        return self.model

    def get_model_name(self):
        return self.model_name

    def get_call_records(self) -> list[JudgeCallRecord]:
        return self.call_records.copy()

    def clear_call_records(self) -> None:
        self.call_records.clear()

    def record_call(
        self,
        response: AIMessage,
        latency_seconds: float,
    ) -> None:

        record = extract_judge_call(
            response=response,
            requested_model=self.model_name,
            latency_seconds=latency_seconds,
        )

        self.call_records.append(record)

        if record.total_tokens is not None:
            self.token_history.append(
                (time.monotonic(), record.total_tokens)
            )

        logger.info(
            "Judge response: model=%s, input_tokens=%s, "
            "output_tokens=%s, total_tokens=%s, finish_reason=%s",
            record.actual_model,
            record.input_tokens,
            record.output_tokens,
            record.total_tokens,
            record.finish_reason,
        )

    def wait_for_rate_limit(self) -> None:
        """Wait until the local request and token budgets allow a call."""

        while True:
            now = time.monotonic()

            # Remove requests older than 60 seconds.
            while (
                self.request_history
                and now - self.request_history[0] >= 60
            ):
                self.request_history.popleft()

            # Remove token records older than 60 seconds.
            while (
                self.token_history
                and now - self.token_history[0][0] >= 60
            ):
                self.token_history.popleft()

            used_tokens = sum(
                tokens for _, tokens in self.token_history
            )

            wait_times = []

            if (
                len(self.request_history)
                >= self.settings.judge_requests_per_minute
            ):
                wait_times.append(
                    60 - (now - self.request_history[0])
                )

            if used_tokens >= self.settings.judge_tokens_per_minute:
                wait_times.append(
                    60 - (now - self.token_history[0][0])
                )

            if not wait_times:
                self.request_history.append(now)
                return

            wait_seconds = max(wait_times) + 0.1

            logger.info(
                "Judge rate limit reached: requests=%s/%s, "
                "tokens=%s/%s. Waiting %.2f seconds.",
                len(self.request_history),
                self.settings.judge_requests_per_minute,
                used_tokens,
                self.settings.judge_tokens_per_minute,
                wait_seconds,
            )

            time.sleep(wait_seconds)

    @staticmethod
    def is_retryable(exc: Exception) -> bool:
        """Retry temporary failures, not permanent request errors."""

        current = exc

        while current is not None:

            if isinstance(
                current,
                (APIConnectionError, APITimeoutError),
            ):
                return True

            status_code = getattr(current, "status_code", None)

            if status_code in {408, 429, 500, 502, 503, 504}:
                return True

            current = current.__cause__

        return False

    def invoke_with_retry(self, model, prompt: str):
        """Execute a judge request with controlled retries."""

        max_attempts = self.settings.judge_max_retries + 1

        for attempt in range(max_attempts):

            self.wait_for_rate_limit()

            start = perf_counter()

            logger.info(
                "Judge request started: model=%s, attempt=%s/%s",
                self.model_name,
                attempt + 1,
                max_attempts,
            )

            try:
                response = model.invoke(prompt)

                latency = perf_counter() - start

                logger.info(
                    "Judge request completed in %.2f seconds.",
                    latency,
                )

                return response, latency

            except Exception as exc:

                latency = perf_counter() - start

                if (
                    not self.is_retryable(exc)
                    or attempt == max_attempts - 1
                ):
                    logger.error(
                        "Judge request failed: error=%s, "
                        "attempt=%s/%s, latency=%.2f seconds.",
                        type(exc).__name__,
                        attempt + 1,
                        max_attempts,
                        latency,
                    )

                    raise

                delay = min(
                    self.settings.judge_retry_base_delay
                    * (2 ** attempt)
                    + random.uniform(0, 1),
                    self.settings.judge_retry_max_delay,
                )

                logger.warning(
                    "Judge request failed: error=%s, "
                    "attempt=%s/%s. Retrying in %.2f seconds.",
                    type(exc).__name__,
                    attempt + 1,
                    max_attempts,
                    delay,
                )

                time.sleep(delay)

    def generate(self, prompt: str, schema=None):

        if schema is not None:

            prompt += (
                "\n\nReturn all fields required by the JSON schema. "
                "For verdicts where no reason is required, "
                "return reason as null. "
                "Do not omit required fields."
            )

            logger.info(
                "Generating structured judge response: schema=%s",
                getattr(schema, "__name__", "unknown"),
            )

            structured_model = (
                self.load_model().with_structured_output(
                    schema,
                    method="json_schema",
                    include_raw=True,
                )
            )

            result, latency = self.invoke_with_retry(
                structured_model,
                prompt,
            )

            self.record_call(result["raw"], latency)

            if result["parsing_error"] is not None:

                logger.error(
                    "Judge response parsing failed: error=%s",
                    type(result["parsing_error"]).__name__,
                )

                raise result["parsing_error"]

            if result["parsed"] is None:

                logger.error(
                    "Judge returned no parsed response."
                )

                raise ValueError(
                    "Judge returned no parsed response."
                )

            return result["parsed"]

        response, latency = self.invoke_with_retry(
            self.load_model(),
            prompt,
        )

        self.record_call(response, latency)

        return response.content

    async def a_generate(self, prompt: str, schema=None):

        return await asyncio.to_thread(
            self.generate,
            prompt,
            schema,
        )