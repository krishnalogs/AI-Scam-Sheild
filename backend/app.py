import logging
import os
import time
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator

from .engine import SEVERITY_ORDER, analyze as analyze_text, score_from_weight, verdict_for_score
from .llm import analyze_with_llm
from .ocr import InvalidImage, OCRUnavailable, extract_text
from .reputation import check_url

ROOT = Path(__file__).resolve().parents[1]
logger = logging.getLogger(__name__)
load_dotenv(ROOT / ".env")

MAX_TEXT_LENGTH = 15_000
MAX_IMAGE_BYTES = 5 * 1024 * 1024
RATE_LIMIT = 30
RATE_WINDOW_SECONDS = 60
_rate_state: dict[str, tuple[float, int]] = {}
_rate_requests = 0

app = FastAPI(title="ScamShield", version="1.0.0")
allowed_origins = [
    origin.strip()
    for origin in os.environ.get("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class AnalysisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)
    source: Literal["sms", "email", "whatsapp", "web", "call", "telegram", "screenshot"] = "web"
    lang: Literal["en", "hi", "kn", "hinglish"] = "en"
    use_llm: bool = True

    @field_validator("text")
    @classmethod
    def non_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Text cannot be blank.")
        return value


def _error(code: str, message: str, status: int, details: list | None = None) -> JSONResponse:
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(body, status_code=status)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, error: RequestValidationError):
    safe_details = [
        {"field": ".".join(str(item) for item in issue["loc"][1:]), "message": issue["msg"]}
        for issue in error.errors()
    ]
    return _error("invalid_request", "Check the submitted fields and try again.", 422, safe_details)


@app.exception_handler(HTTPException)
async def http_error_handler(_request: Request, error: HTTPException):
    code = "request_error" if error.status_code < 500 else "service_error"
    return _error(code, str(error.detail), error.status_code)


@app.exception_handler(Exception)
async def unexpected_error_handler(_request: Request, _error: Exception):
    logger.exception("Unhandled API error")
    return _error("internal_error", "The analysis could not be completed. Please try again.", 500)


@app.middleware("http")
async def request_limits(request: Request, call_next):
    global _rate_requests
    if request.url.path not in {"/analyze", "/analyze-image", "/extract-image"} or request.method != "POST":
        return await call_next(request)

    try:
        content_length = int(request.headers.get("content-length", "0"))
    except ValueError:
        return _error("invalid_content_length", "The request size could not be validated.", 400)
    if content_length > MAX_IMAGE_BYTES + 64_000:
        return _error("request_too_large", "The request exceeds the local size limit.", 413)

    now = time.monotonic()
    client = request.client.host if request.client else "local"
    window_start, count = _rate_state.get(client, (now, 0))
    if now - window_start >= RATE_WINDOW_SECONDS:
        window_start, count = now, 0
    if count >= RATE_LIMIT:
        return _error("rate_limited", "Too many checks. Wait a minute and try again.", 429)
    _rate_state[client] = (window_start, count + 1)
    _rate_requests += 1
    if _rate_requests % 256 == 0:
        for address, (start, _) in list(_rate_state.items()):
            if now - start >= RATE_WINDOW_SECONDS:
                _rate_state.pop(address, None)
    return await call_next(request)


def assess_message(text: str, source: str, lang: str, use_llm: bool) -> dict:
    result = analyze_text(text)
    findings = result["findings"]
    score_units = result.pop("_score_units")
    for item in result["urls"]:
        reputation_findings = check_url(item["url"])
        if reputation_findings:
            item["flags"].extend(finding["id"] for finding in reputation_findings)
            findings.extend(reputation_findings)
            score_units += sum(finding["weight"] for finding in reputation_findings)

    if findings:
        findings.sort(key=lambda finding: (SEVERITY_ORDER[finding["severity"]], finding["title"]))
    score = score_from_weight(score_units)
    result["score"] = score
    result["verdict"] = verdict_for_score(score)
    result["findings"] = [
        {key: finding[key] for key in ("id", "title", "why", "severity", "evidence")}
        for finding in findings[:50]
    ]
    result["llm"] = analyze_with_llm(text, result["findings"], lang) if use_llm else None
    selected_provider = os.environ.get("LLM_PROVIDER", "ollama").strip().lower()
    if result["llm"]:
        result["llm_status"] = "available"
    elif not use_llm or selected_provider == "none":
        result["llm_status"] = "disabled"
    else:
        result["llm_status"] = "unavailable"
    result["source"] = source
    return result


@app.get("/")
async def home():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "llm_provider": os.environ.get("LLM_PROVIDER", "ollama").lower()}


@app.get("/test-samples/{filename}")
async def test_sample(filename: str):
    allowed = {"bank_phish.jpg", "fake job.jpg", "parcel_free.jpg", "sms_sample.png", "whatsapp_sample.jpg"}
    if filename not in allowed:
        raise HTTPException(status_code=404, detail="Test image not found.")
    return FileResponse(ROOT / "tests" / "test_samples" / filename)


async def extract_uploaded_text(file: UploadFile, lang: str) -> str:
    if file.content_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise HTTPException(status_code=415, detail="Upload a PNG, JPEG, or WEBP screenshot.")
    image = await file.read(MAX_IMAGE_BYTES + 1)
    if len(image) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 5 MB limit.")
    try:
        text = await run_in_threadpool(extract_text, image, lang)
    except InvalidImage as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except OCRUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    if not text:
        raise HTTPException(status_code=422, detail="No readable text was found in the screenshot.")
    if len(text) > MAX_TEXT_LENGTH:
        raise HTTPException(status_code=413, detail="Extracted text exceeds the 15,000 character limit.")
    return text


@app.post("/extract-image")
async def extract_image(
    file: UploadFile = File(...),
    lang: Literal["en", "hi", "kn", "hinglish"] = Form("en"),
):
    return {"extracted_text": await extract_uploaded_text(file, lang)}


@app.post("/analyze")
async def analyze(request: AnalysisRequest):
    return await run_in_threadpool(assess_message, request.text, request.source, request.lang, request.use_llm)


@app.post("/analyze-image")
async def analyze_image(
    file: UploadFile = File(...),
    lang: Literal["en", "hi", "kn", "hinglish"] = Form("en"),
    use_llm: bool = Form(True),
):
    text = await extract_uploaded_text(file, lang)
    result = await run_in_threadpool(assess_message, text, "screenshot", lang, use_llm)
    result["extracted_text"] = text
    return result
