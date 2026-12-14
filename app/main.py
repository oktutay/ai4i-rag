"""HTTP service on port 9007. Everything is local; no outbound calls."""

import base64
import hmac
import io
import logging
import os
import re
import threading
import time
import unicodedata
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import formulas

from retrieval import Encoder, Reranker, Retriever, load_chunks
from solver import Config, Solver

DATA = Path(os.environ.get("DATA_DIR", "/app/data/corpus"))
MODELS = Path(os.environ.get("MODELS_DIR", "/models"))
DEVICE = os.environ.get("DEVICE", "cuda:0")
AUX_DEVICE = os.environ.get("AUX_DEVICE", DEVICE)  # embedder/reranker; "cpu" frees ~2 GB of a 12 GB card
EMBED_DEVICE = os.environ.get("EMBED_DEVICE", AUX_DEVICE)  # "cpu" saves 1 GB on a 12 GB card
STATIC = Path(__file__).parent / "static"
USE_IMAGES = os.environ.get("USE_IMAGES", "0") == "1"
MAX_CHUNKS = int(os.environ.get("MAX_CHUNKS", "7"))
ACCESS_KEY = os.environ.get("ACCESS_KEY", "")  # empty = no key (organiser server)

PRELOAD = os.environ.get("PRELOAD", "1") == "1"  # load weights at start, not on the first question


def _warm_up():
    try:
        solver()
        logging.getLogger("uvicorn.error").info("models ready")
    except Exception:  # the first request will retry and report it
        logging.getLogger("uvicorn.error").exception("preload failed")


@asynccontextmanager
async def lifespan(_app):
    if PRELOAD:
        threading.Thread(target=_warm_up, daemon=True).start()
    yield


app = FastAPI(title="AI4Industry RAG", lifespan=lifespan)
_solver: Solver | None = None
_lock = threading.Lock()  # one question at a time on one GPU


@app.middleware("http")
async def require_key(request: Request, call_next):
    """Only used when the app is exposed through a public tunnel."""
    if not ACCESS_KEY or request.url.path == "/health":
        return await call_next(request)
    given = request.query_params.get("key") or request.cookies.get("k") or ""
    if not hmac.compare_digest(given.encode(), ACCESS_KEY.encode()):
        return JSONResponse({"detail": "forbidden"}, status_code=403)
    response = await call_next(request)
    if request.query_params.get("key"):
        response.set_cookie("k", ACCESS_KEY, httponly=True, samesite="lax")
    return response


def solver() -> Solver:
    global _solver
    if _solver is None:
        with _lock:
            if _solver is None:
                from llm import QwenLLM

                device = DEVICE
                encoder = Encoder(str(MODELS / "embedding"), EMBED_DEVICE)
                reranker = Reranker(str(MODELS / "reranker"), AUX_DEVICE)
                retriever = Retriever(load_chunks(DATA / "chunks.jsonl"), encoder, reranker,
                                      cache=DATA / "vectors.pt")
                llm = QwenLLM(str(MODELS / "qwen"), device)
                _solver = Solver(retriever, llm, DATA / "pages",
                                Config(use_images=USE_IMAGES, max_chunks=MAX_CHUNKS))
    return _solver


class Ask(BaseModel):
    question: str | None = None
    options: dict[str, str] | None = None
    text: str | None = None  # whole question pasted as one block
    image: str | None = None  # screenshot of the question, as a data URL
    kind: str | None = None
    excluded: list[str] = []
    ensemble: bool = False


KIND_LABELS = (("nhiều", "multi"), ("đúng", "truefalse"), ("1 đáp án", "single"), ("một đáp án", "single"))


def parse_block(text: str) -> tuple[str, dict[str, str], str | None]:
    """'Câu 1. (Chọn 1 đáp án) ... \nA. ...' -> (question, {'A': ...}, kind from the label or None)"""
    text = unicodedata.normalize("NFC", text).strip()
    text = re.sub(r"^\s*(Câu\s*\d+\s*[.:)]?\s*)?", "", text)
    kind = None
    label = re.match(r"[(\[]([^)\]]{0,40})[)\]]\s*", text)
    if label:
        found = next((k for word, k in KIND_LABELS if word in label.group(1).lower()), None)
        if found:
            kind, text = found, text[label.end():]
    parts = re.split(r"(?:^|\n|\s)([A-F])[.)]\s+", text)
    if len(parts) < 5:  # true/false shown as two buttons: "Đúng" and "Sai" without letters
        lines = [re.sub(r"^\s*(?:[○◯●◉☐□▢•*-]|\(\s*\)|\[\s*\])\s*", "", line).strip() for line in text.split("\n")]
        lines = [line for line in lines if line]
        if len(lines) >= 3 and [line.strip(" .").lower() for line in lines[-2:]] == ["đúng", "sai"]:
            return " ".join(lines[:-2]), {"A": lines[-2], "B": lines[-1]}, kind
        raise ValueError("không tách được các đáp án A, B, C...")
    options = {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
    return parts[0].strip(), options, kind


class Calc(BaseModel):
    id: str
    values: dict[str, str]


@app.get("/api/formulas")
def list_formulas(text: str = ""):
    return {"formulas": formulas.catalog(), "suggested": formulas.suggest(text)}


@app.post("/api/compute")
def compute(calc: Calc):
    """Hand-operated calculator: never touches the model, so it answers instantly."""
    try:
        return {"result": formulas.compute(calc.id, calc.values)}
    except ValueError as error:
        raise HTTPException(422, str(error))


@app.get("/health")
def health():
    return {"ok": True, "loaded": _solver is not None}


def decode_image(data_url: str):
    from PIL import Image

    try:
        raw = base64.b64decode(data_url.split(",", 1)[-1], validate=True)
        image = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        raise HTTPException(422, "không đọc được tệp ảnh")
    image.thumbnail((1600, 1600))  # enough to read, keeps the answer fast
    return image


@app.post("/api/solve")
def solve(ask: Ask):
    question, options, kind, text = ask.question, ask.options, ask.kind, ask.text
    image = decode_image(ask.image) if ask.image else None
    try:
        engine = solver()
    except Exception as error:  # e.g. weights still being copied
        raise HTTPException(503, f"model chưa sẵn sàng, thử lại sau ít phút ({type(error).__name__})")
    start = time.time()
    with _lock:
        if image is not None:
            text = engine.read_image(image)
        if text:
            try:
                question, options, labelled = parse_block(text)
                kind = kind or labelled
            except ValueError as error:  # send the transcript back so it can be fixed by hand
                return JSONResponse({"detail": str(error), "read_text": text}, status_code=422)
        if not question or not options or len(options) < 2:
            raise HTTPException(422, "cần câu hỏi và ít nhất 2 đáp án")
        result = engine.answer(question, options, kind, tuple(ask.excluded), ask.ensemble)
    result.update(question=question, options=options, read_text=text if image is not None else None,
                  total_seconds=round(time.time() - start, 1))
    return result


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")
app.mount("/pages", StaticFiles(directory=str(DATA / "pages")), name="pages") if (
    DATA / "pages"
).exists() else None


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
