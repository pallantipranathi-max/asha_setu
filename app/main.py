"""FastAPI application for Asha Setu — Civic Welfare Scheme Eligibility Navigator."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select

from app.agent import run_eligibility_agent
from app.database import get_session, init_db
from app.models import CitizenProfile, EligibilityRecord, EligibilityResponse
from app.rag import ingest_pdf_bytes, seed_default_circulars


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables on server startup."""
    init_db()
    seed_default_circulars()
    yield


app = FastAPI(
    title="Asha Setu — Civic Welfare Scheme Eligibility Navigator",
    version="0.1.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def serve_home() -> FileResponse:
    """Serve the Asha Setu civic portal frontend."""
    return FileResponse("static/index.html")


@app.get("/health")
def health_check() -> dict[str, str]:
    """Simple liveness endpoint for cloud deployment health checks."""
    return {"status": "ok", "service": "asha-setu"}


@app.post("/upload-scheme")
async def upload_scheme_pdf(file: UploadFile = File(...)) -> dict[str, str | int]:
    """Ingest an official welfare scheme PDF circular into ChromaDB with page citations."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded PDF file is empty.")
    chunks_added = ingest_pdf_bytes(file.filename, data)
    return {
        "filename": file.filename,
        "chunks_indexed": chunks_added,
        "message": f"Indexed {chunks_added} policy chunks from {file.filename}.",
    }


@app.post("/check-eligibility", response_model=EligibilityResponse)
def check_eligibility(
    profile: CitizenProfile,
    session: Session = Depends(get_session),
) -> EligibilityResponse:
    """Evaluate citizen eligibility via Python tools + RAG and save an audit record in SQLite."""
    result = run_eligibility_agent(profile)
    eligible_count = sum(1 for item in result.matched_schemes if item.eligible)
    record = EligibilityRecord(
        age=profile.age,
        annual_income_inr=profile.annual_income_inr,
        occupation=profile.occupation,
        state=profile.state,
        question=profile.question,
        matched_count=eligible_count,
    )
    session.add(record)
    session.commit()
    return result


@app.get("/history", response_model=list[EligibilityRecord])
def list_history(session: Session = Depends(get_session)) -> list[EligibilityRecord]:
    """Return the 10 most recent eligibility checks from SQLite."""
    statement = select(EligibilityRecord).order_by(EligibilityRecord.id.desc()).limit(10)
    return list(session.exec(statement).all())
