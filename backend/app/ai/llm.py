from langchain_openai import ChatOpenAI

from backend.app.core.config import get_settings


def create_llm(model: str | None = None) -> ChatOpenAI:
    settings = get_settings()

    return ChatOpenAI(
        model=model or settings.llm_model,
        api_key=settings.litellm_api_key,
        base_url=settings.litellm_base_url,
        temperature=settings.llm_temperature,
        timeout=settings.llm_timeout,
        max_retries=settings.llm_max_retries,
    )