"""
AI Interview Copilot — FastAPI backend entrypoint.

Pipeline for /api/interview/analyze:
    transcript
      -> language detection (deterministic)
      -> classification (LLM + deterministic STAR rule)
      -> knowledge base retrieval
      -> answer generation (LLM)
      -> Pydantic-validated response

Pipeline for /api/interview/evaluate:
    question + reference_answer + user_answer
      -> comparative rubric evaluation (LLM)
      -> Pydantic-validated response

In production (Replit / single-port container) the FastAPI process also
serves the prebuilt Next.js static export at /, so one process handles
both the API and the frontend.
"""

import logging
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.models.schemas import (
    AnalyzeRequest,
    EvaluateRequest,
    EvaluationResult,
    InterviewAnswer,
    TranscribeResponse,
)
from app.services.answer_generator import AnswerGenerationError, generate_answer
from app.services.classifier import ClassificationError, classify_question
from app.services.evaluator import EvaluationError, evaluate_answer
from app.services.llm_provider import LLMProviderError, get_llm_provider
from app.services.whisper_transcriber import TranscriptionError, get_transcriber

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Interview Copilot",
    description="Local AI Interview Copilot / Trainer for Junior DevOps, DevSecOps, and SRE interviews.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Lightweight request log — method, path, status, duration. Never logs bodies or headers."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000.0
    logger.info(
        "%s %s -> %s in %.1fms",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.get("/api/health")
async def health() -> dict:
    """Liveness probe — returns 200 with a small JSON body. Does not touch the LLM or Whisper."""
    return {
        "status": "ok",
        "service": "ai-interview-copilot",
        "version": app.version,
    }


@app.post("/api/interview/analyze", response_model=InterviewAnswer)
async def analyze(request: AnalyzeRequest) -> InterviewAnswer:
    """
    Classify a question and generate a coached answer.
    Works directly on a transcript string so the pipeline is testable
    without audio/Whisper in the loop.
    """
    llm = get_llm_provider(settings)

    try:
        classification = await classify_question(
            question_text=request.transcript,
            llm=llm,
            settings=settings,
            whisper_language=request.whisper_language,
        )
    except ClassificationError as exc:
        logger.error("Classification failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Classification failed: {exc}") from exc
    except LLMProviderError as exc:
        logger.error("LLM provider error during classification: %s", exc)
        raise HTTPException(status_code=502, detail=f"LLM provider error: {exc}") from exc

    try:
        answer = await generate_answer(
            question_text=request.transcript,
            classification=classification,
            llm=llm,
            settings=settings,
            answer_mode=request.mode,
        )
    except AnswerGenerationError as exc:
        logger.error("Answer generation failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Answer generation failed: {exc}") from exc
    except LLMProviderError as exc:
        logger.error("LLM provider error during answer generation: %s", exc)
        raise HTTPException(status_code=502, detail=f"LLM provider error: {exc}") from exc

    return answer


@app.post("/api/interview/evaluate", response_model=EvaluationResult)
async def evaluate(request: EvaluateRequest) -> EvaluationResult:
    """Score a user's spoken answer against a reference answer (Training Mode)."""
    llm = get_llm_provider(settings)

    try:
        result = await evaluate_answer(
            question=request.question,
            reference_answer=request.reference_answer,
            user_answer=request.user_answer,
            language=request.language,
            llm=llm,
            settings=settings,
        )
    except EvaluationError as exc:
        logger.error("Evaluation failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Evaluation failed: {exc}") from exc
    except LLMProviderError as exc:
        logger.error("LLM provider error during evaluation: %s", exc)
        raise HTTPException(status_code=502, detail=f"LLM provider error: {exc}") from exc

    return result


@app.post("/api/interview/transcribe", response_model=TranscribeResponse)
async def transcribe(audio: UploadFile = File(...)) -> TranscribeResponse:
    """
    Speech-to-text for a single recorded question or answer. Runs entirely
    locally via faster-whisper — audio never leaves the machine.

    Returns both the transcript and Whisper's own language detection, so the
    caller can feed both straight into /api/interview/analyze (transcript,
    whisper_language) without a separate detection step.

    Silent or too-short audio returns `transcript: ""` with HTTP 200 — that
    is the normal "no speech yet" case, not an error. Real transcription
    failures still return HTTP 502.
    """
    audio_bytes = await audio.read()

    if not audio_bytes:
        raise HTTPException(status_code=422, detail="Uploaded audio file is empty.")
    if len(audio_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Audio file exceeds the {settings.max_upload_bytes // (1024 * 1024)}MB limit.",
        )

    start = time.perf_counter()
    transcriber = get_transcriber(settings)
    try:
        text, language = await transcriber.transcribe(
            audio_bytes, filename_hint=audio.filename or "audio.webm"
        )
    except TranscriptionError as exc:
        logger.error("Transcription failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Transcription failed: {exc}") from exc

    duration_ms = (time.perf_counter() - start) * 1000.0
    if text:
        logger.info(
            "Transcribed %d bytes in %.0fms (lang=%s, %d chars)",
            len(audio_bytes),
            duration_ms,
            language,
            len(text),
        )
    else:
        # Silent / no speech — log at DEBUG-equivalent INFO level without
        # making it look like an error. This is the normal Copilot "quiet
        # segment" case.
        logger.info(
            "Transcribed %d bytes in %.0fms — no speech detected (lang=%s)",
            len(audio_bytes),
            duration_ms,
            language,
        )

    return TranscribeResponse(transcript=text, whisper_language=language)


@app.exception_handler(LLMProviderError)
async def llm_provider_error_handler(_request, exc: LLMProviderError):
    """Last-resort handler for LLMProviderError raised outside the route bodies."""
    logger.error("Unhandled LLM provider error: %s", exc)
    return JSONResponse(status_code=502, content={"detail": f"LLM provider error: {exc}"})


# ---------------------------------------------------------------------------
# Static frontend (Next.js `output: export` build -> frontend/out/)
# ---------------------------------------------------------------------------
# When the frontend has been built and its static export exists on disk
# (../frontend/out relative to this file), mount it on the FastAPI process
# so a single port serves both the API and the UI — this is the Replit /
# single-container deployment topology.
#
# In API-only / dev-backend mode (no static export on disk), the API
# continues to work standalone — just hit /api/health etc. with curl.
_FRONTEND_OUT = Path(__file__).resolve().parent.parent.parent / "frontend" / "out"

if _FRONTEND_OUT.is_dir():
    # Serve /_next/* (chunks, images, etc.) directly.
    _next_static = _FRONTEND_OUT / "_next"
    if _next_static.is_dir():
        app.mount("/_next", StaticFiles(directory=str(_next_static)), name="next-static")

    # Catch-all for the SPA shell. Any path that is NOT /api/* and NOT a
    # real file on disk falls through to index.html so client-side
    # routing works. We resolve the path safely — no path traversal,
    # since FastAPI's FileResponse is bounded by the directory.
    @app.get("/", include_in_schema=False)
    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_shell(full_path: str = "") -> FileResponse:
        # API routes are handled by their own decorators above; this
        # only fires for non-API paths.
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")

        # If the request matches a real file in the export, serve it
        # directly (e.g. /favicon.ico, /robots.txt, /assets/*).
        candidate = (_FRONTEND_OUT / full_path).resolve()
        try:
            candidate.relative_to(_FRONTEND_OUT.resolve())
        except ValueError:
            # Path traversal attempt — refuse.
            raise HTTPException(status_code=400, detail="Invalid path")
        if candidate.is_file():
            return FileResponse(str(candidate))

        # Otherwise serve the page's index.html (Next.js produces
        # /<page>/index.html for every route thanks to trailingSlash).
        page_index = _FRONTEND_OUT / full_path / "index.html"
        if page_index.is_file():
            return FileResponse(str(page_index))

        # Final fallback — the root index.html.
        root_index = _FRONTEND_OUT / "index.html"
        if root_index.is_file():
            return FileResponse(str(root_index))

        raise HTTPException(status_code=404, detail="Not found")

    logger.info("Serving static frontend from %s", _FRONTEND_OUT)
else:
    logger.info(
        "No static frontend export found at %s — running in API-only mode. "
        "Build the frontend (cd frontend && npm run build) to enable the UI.",
        _FRONTEND_OUT,
    )


if __name__ == "__main__":
    # Local dev / Replit entrypoint. Uses HOST + PORT env vars (defaults
    # 0.0.0.0:8000) so the same code works in `python app/main.py` and
    # in Replit's `uvicorn` invocation. For production behind gunicorn/
    # a process manager, run `uvicorn app.main:app --host $HOST --port $PORT`.
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )
