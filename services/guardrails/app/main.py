import logging
from contextlib import asynccontextmanager
from time import perf_counter

import anyio
from fastapi import FastAPI, HTTPException, Request

from .classifier import InjectionClassifier, InputTooLongError
from .config import get_settings
from .schemas import PredictionRequest, PredictionResponse


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    classifier = await anyio.to_thread.run_sync(
        InjectionClassifier, settings
    )

    # Warm up the model before accepting requests.
    await anyio.to_thread.run_sync(
        classifier.predict, "Hello"
    )

    app.state.classifier = classifier
    app.state.inference_limiter = anyio.CapacityLimiter(1)

    logger.info("Guardrail service ready")

    try:
        yield
    finally:
        app.state.classifier = None
        logger.info("Guardrail service stopped")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/ready")
async def readiness(request: Request):
    if getattr(request.app.state, "classifier", None) is None:
        raise HTTPException(
            status_code=503,
            detail="Classifier unavailable",
        )

    return {"status": "ready"}


@app.post("/api/v1/predict", response_model=PredictionResponse)
async def predict(
    payload: PredictionRequest,
    request: Request,
):
    classifier = getattr(
        request.app.state, "classifier", None
    )

    if classifier is None:
        raise HTTPException(
            status_code=503,
            detail="Classifier unavailable",
        )

    start = perf_counter()

    try:
        prediction = await anyio.to_thread.run_sync(
            classifier.predict,
            payload.text,
            limiter=request.app.state.inference_limiter,
        )

    except InputTooLongError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.error(
            "Inference failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=503,
            detail="Guardrail prediction failed",
        ) from exc

    latency_ms = (perf_counter() - start) * 1000

    logger.info(
        "Prediction completed: attack=%s score=%.4f latency_ms=%.2f",
        prediction.is_attack,
        prediction.attack_score,
        latency_ms,
    )

    return PredictionResponse(
        attack_score=prediction.attack_score,
        safe_score=prediction.safe_score,
        is_attack=prediction.is_attack,
        threshold=settings.attack_threshold,
        latency_ms=latency_ms,
    )