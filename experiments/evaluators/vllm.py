from deepeval.models import DeepEvalBaseLLM
from langchain_openai import ChatOpenAI
from pydantic import SecretStr


class VLLMEvaluator(DeepEvalBaseLLM):

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model_name: str,
    ):
        self.model_name = model_name

        self.model = ChatOpenAI(
            model=model_name,
            api_key=SecretStr(api_key),
            base_url=base_url,
            temperature=0,
            timeout=130,
            max_retries=0,
        )

    def load_model(self):
        return self.model

    def generate(self, prompt: str, schema=None):
        if schema is not None:
            structured_model = self.load_model().with_structured_output(
                schema,
                method="json_schema",
            )
            return structured_model.invoke(prompt)

        return self.load_model().invoke(prompt).content

    async def a_generate(self, prompt: str, schema=None):
        if schema is not None:
            structured_model = self.load_model().with_structured_output(
                schema,
                method="json_schema",
            )
            return await structured_model.ainvoke(prompt)

        return (await self.load_model().ainvoke(prompt)).content

    def get_model_name(self) -> str:
        return self.model_name