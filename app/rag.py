"""Page-cited PDF ingestion and vector search using PyPDF and ChromaDB."""

from __future__ import annotations

import io
from typing import Any

import chromadb
from pypdf import PdfReader

_chroma_client = chromadb.PersistentClient(path="./chroma_db")
_collection = _chroma_client.get_or_create_collection(name="welfare_circulars")


def _chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split text into overlapping character chunks."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        chunks.append(cleaned[start:end])
        if end == len(cleaned):
            break
        start += chunk_size - overlap
    return chunks


def ingest_pdf_bytes(filename: str, file_bytes: bytes) -> int:
    """Extract text per page from a PDF and store chunks with page metadata in ChromaDB."""
    reader = PdfReader(io.BytesIO(file_bytes))
    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, Any]] = []

    for page_num, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        for idx, chunk in enumerate(_chunk_text(page_text), start=1):
            ids.append(f"{filename}:p{page_num}:c{idx}")
            documents.append(chunk)
            metadatas.append({"source": filename, "page": page_num})

    if documents:
        _collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    return len(documents)


def retrieve_policy_context(query: str, top_k: int = 3) -> tuple[str, list[str]]:
    """Retrieve top matching PDF snippets and formatted 'source (Page N)' citations."""
    if _collection.count() == 0:
        return "No official PDF circulars uploaded yet.", []

    n_results = min(top_k, _collection.count())
    results = _collection.query(query_texts=[query], n_results=n_results)

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]

    context_blocks: list[str] = []
    citations: list[str] = []
    for doc, meta in zip(docs, metas):
        source = str(meta.get("source", "uploaded.pdf"))
        page = meta.get("page", "?")
        cite = f"{source} (Page {page})"
        if cite not in citations:
            citations.append(cite)
        context_blocks.append(f"[{cite}] {doc}")

    return "\n\n".join(context_blocks), citations

DEFAULT_CIRCULARS: list[tuple[str, int, str]] = [
    (
        "Telangana_ePASS_GO_26.pdf",
        1,
        "Telangana ePASS Post-Matric Scholarship Guidelines: Available to Telangana permanent "
        "resident students aged 16 to 35 enrolled in post-matric courses whose annual family "
        "income does not exceed INR 2,00,000. Mandatory documents: Aadhaar Card, valid Telangana "
        "Income Certificate, Caste/Study/Bonafide Certificate, SSC Memo, and Student Bank Passbook.",
    ),
    (
        "Telangana_Rythu_Bharosa_Circular.pdf",
        2,
        "Telangana Rythu Bharosa Farmer Investment Support: Provides direct seasonal financial "
        "assistance to registered agricultural land-owning farmers in Telangana aged 18 and above. "
        "Mandatory documents: Pattadar Passbook / Land Record, Aadhaar Card, and Aadhaar-seeded Bank Account.",
    ),
    (
        "Rajiv_Aarogyasri_Health_Guidelines.pdf",
        1,
        "Rajiv Aarogyasri Community Health Insurance Scheme: Covers cashless secondary and tertiary "
        "hospital care for Telangana families holding a White Ration Card / Food Security Card or "
        "annual household income up to INR 5,00,000.",
    ),
    (
        "PM_KISAN_Central_Guidelines.pdf",
        1,
        "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN): Central income support of INR 6,000 per year "
        "in three installments for eligible landholding farmer families aged 18+ with annual income "
        "up to INR 6,00,000.",
    ),
]


def seed_default_circulars() -> None:
    """Pre-load official Telangana & Central welfare circular excerpts if collection is empty."""
    if _collection.count() > 0:
        return
    ids = [f"{src}:p{page}:seed" for src, page, _ in DEFAULT_CIRCULARS]
    documents = [text for _, _, text in DEFAULT_CIRCULARS]
    metadatas = [{"source": src, "page": page} for src, page, _ in DEFAULT_CIRCULARS]
    _collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
