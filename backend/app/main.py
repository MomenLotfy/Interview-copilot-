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
"""

import logging

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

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

logging.basicConfig(level=get_settings().log_level)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Interview Copilot",
    description="Local AI Interview Copilot / Trainer for Junior DevOps, DevSecOps, and SRE interviews.",
    version="0.1.0",
)

settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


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

    return result


@app.post("/api/interview/transcribe", response_model=TranscribeResponse)
async def transcribe(audio: UploadFile = File(...)) -> TranscribeResponse:
    """
    Speech-to-text for a single recorded question or answer. Runs entirely
    locally via faster-whisper — audio never leaves the machine.

    Returns both the transcript and Whisper's own language detection, so the
    caller can feed both straight into /api/interview/analyze (transcript,
    whisper_language) without a separate detection step.
    """
    audio_bytes = await audio.read()

    if not audio_bytes:
        raise HTTPException(status_code=422, detail="Uploaded audio file is empty.")
    if len(audio_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Audio file exceeds the {settings.max_upload_bytes // (1024 * 1024)}MB limit.",
        )

    transcriber = get_transcriber(settings)
    try:
        text, language = await transcriber.transcribe(audio_bytes, filename_hint=audio.filename or "audio.webm")
    except TranscriptionError as exc:
        logger.error("Transcription failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Transcription failed: {exc}") from exc

    return TranscribeResponse(transcript=text, whisper_language=language)


@app.exception_handler(LLMProviderError)
async def llm_provider_error_handler(_request, exc: LLMProviderError):
    from fastapi.responses import JSONResponse

    logger.error("LLM provider error: %s", exc)
    return JSONResponse(status_code=502, content={"detail": f"LLM provider error: {exc}"})
