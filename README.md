# Asha Setu — Bridge of Hope

AI-powered civic welfare scheme eligibility navigator built with **FastAPI**, **PyPDF + ChromaDB (RAG)**, **Gemini Function Calling**, and **SQLite**.

## Why Asha Setu?
- **Zero Eligibility Hallucinations:** Numeric income caps, age limits, and residency checks are evaluated by deterministic Python tools (`app/tools.py`) called by the agent.
- **Citizen-First Design:** Core Telangana & Central welfare circulars are pre-indexed on startup so citizens simply enter their profile without carrying government PDFs, while NGOs/admins can index new G.O. circulars anytime.
- **Grounded Citations & Audit Trail:** Every response includes circular page citations (`app/rag.py`) and logs checks to SQLite (`app/database.py`).

## Quick Start
```bash
python -m venv venv
source venv/Scripts/activate  # Windows Git Bash (or .\venv\Scripts\Activate.ps1 in PowerShell)
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run Tests
```bash
python -m pytest -v
```

## Design Iteration & Responsible AI Use

### From PDF Upload to Citizen-First Design
In the initial prototype, citizens were asked to upload government scheme PDFs before checking eligibility. Stepping back from a real citizen's perspective, everyday users rarely carry official Government Order (G.O.) PDFs—if they already possessed the circular, they would not need a discovery tool. To solve this:
- **Pre-Seeded Knowledge Base:** Core Telangana and Central welfare circulars are automatically indexed into ChromaDB on server startup (`seed_default_circulars()`), giving citizens instant, citation-backed answers on their first visit.
- **Role-Separated PDF Ingestion:** PDF uploading was moved into a collapsible **Admin / NGO Volunteer** panel so community workers can index newly released G.O. circulars without cluttering the citizen experience.

### How AI Is Used (And Guardrailed)
- **Deterministic Tool Calling:** Eligibility rules (age cutoffs, income ceilings, residency, and occupation criteria) are executed strictly in typed Python functions (`app/tools.py`), preventing the LLM from guessing or miscalculating thresholds.
- **Grounded RAG Citations:** Gemini (`gemini-2.5-flash`) synthesizes plain-language guidance strictly from retrieved circular chunks and attaches exact source and page citations (`app/rag.py`), with an automatic deterministic fallback when no API key is configured.
- **Development Workflow:** AI coding assistance was used during prototyping and refactoring to accelerate boilerplate setup and test scaffolding, while all architecture decisions, UX iterations, deterministic rules, and `pytest` validations were authored, verified, and tested locally.
