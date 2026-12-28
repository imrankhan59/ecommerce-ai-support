import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from anyio import to_thread
from fastapi import FastAPI

from backend.app.ai.agents.react import build_react_agent
from backend.app.ai.guardrails.client import GuardrailClient
from backend.app.ai.guardrails.injection import InjectionGuardrail
from backend.app.ai.guardrails.middleware import InputGuardrailMiddleware
from backend.app.ai.llm import create_llm
from backend.app.ai.memory.checkpointer import create_checkpointer
from backend.app.ai.observability.client import (
    initialize_langfuse,
    shutdown_langfuse,
)
from backend.app.ai.prompts.customer_support import CUSTOMER_SUPPORT_PROMPT
from backend.app.ai.tools.orders import (
    list_customer_orders,
    track_customer_order,
)
from backend.app.api.router import api_router
from backend.app.core.config import get_settings
from backend.app.core.exception_handlers import (
    register_exception_handlers,
)
from backend.app.core.logging import configure_logging
from backend.app.db.engine import engine


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()

    try:
        await to_thread.run_sync(initialize_langfuse)

        async with httpx.AsyncClient(
            base_url=settings.guardrail_base_url,
            timeout=settings.guardrail_timeout,
            limits=httpx.Limits(
                max_connections=20,
                max_keepalive_connections=10,
            ),
        ) as http_client:

            guardrail_client = GuardrailClient(http_client)

            injection_guardrail = InjectionGuardrail(
                guardrail_client
            )

            input_guardrails = InputGuardrailMiddleware(
                guardrails=[injection_guardrail]
            )

            async with create_checkpointer() as checkpointer:
                llm = create_llm()

                agent = build_react_agent(
                    llm=llm,
                    tools=[
                        list_customer_orders,
                        track_customer_order,
                    ],
                    system_prompt=CUSTOMER_SUPPORT_PROMPT,
                    checkpointer=checkpointer,
                )

                app.state.agent = agent
                app.state.input_guardrails = input_guardrails

                logger.info("Input guardrails initialized")
                logger.info("Memory-enabled agent initialized")
                logger.info("Application startup completed")

                yield

    finally:
        await to_thread.run_sync(shutdown_langfuse)

        engine.dispose()

        logger.info("Database connection pool disposed")
        logger.info("Application shutdown completed")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    register_exception_handlers(app)

    app.include_router(api_router)

    return app


app = create_app()