"""Agentic RAG orchestrator combining deterministic Python tools, ChromaDB citations, and Gemini."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.models import CitizenProfile, EligibilityResponse, SchemeMatch
from app.rag import retrieve_policy_context
from app.tools import evaluate_citizen_schemes

load_dotenv()


def _fallback_summary(profile: CitizenProfile, matches: list[SchemeMatch], citations: list[str]) -> str:
    """Build a clear, deterministic summary when GEMINI_API_KEY is not configured."""
    eligible = [m.scheme_name for m in matches if m.eligible]
    if eligible:
        schemes_str = ", ".join(eligible)
        base = (
            f"Based on your profile ({profile.state}, age {profile.age}, "
            f"income INR {profile.annual_income_inr:,}, {profile.occupation}), "
            f"you qualify for: {schemes_str}."
        )
    else:
        base = (
            f"Based on your profile ({profile.state}, age {profile.age}, "
            f"income INR {profile.annual_income_inr:,}, {profile.occupation}), "
            "no listed schemes matched all criteria."
        )
    if citations:
        return f"{base} Grounded circular references: {', '.join(citations)}."
    return base


def run_eligibility_agent(profile: CitizenProfile) -> EligibilityResponse:
    """Evaluate schemes via deterministic Python tools + grounded PDF context + Gemini."""
    raw_matches = evaluate_citizen_schemes(
        age=profile.age,
        annual_income_inr=profile.annual_income_inr,
        occupation=profile.occupation,
        state=profile.state,
    )
    matches = [SchemeMatch(**item) for item in raw_matches]
    policy_context, citations = retrieve_policy_context(
        f"{profile.state} {profile.occupation} welfare scheme {profile.question}"
    )

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return EligibilityResponse(
            matched_schemes=matches,
            answer=_fallback_summary(profile, matches, citations),
            citations=citations,
        )

    client = genai.Client(api_key=api_key)
    prompt = (
        "You are Asha Setu, a helpful civic welfare scheme navigator for citizens in India.\n"
        "1. Always call `evaluate_citizen_schemes` first to verify exact eligibility rules.\n"
        "2. Ground policy details strictly in the retrieved circular context below and cite page numbers.\n"
        "3. Never invent income limits, benefit amounts, or required documents.\n\n"
        f"Citizen Profile: age={profile.age}, annual_income_inr={profile.annual_income_inr}, "
        f"occupation={profile.occupation}, state={profile.state}\n"
        f"Citizen Question: {profile.question}\n\n"
        f"Retrieved Official Circular Context:\n{policy_context}\n"
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[evaluate_citizen_schemes],
                temperature=0.2,
            ),
        )
        answer_text = (response.text or "").strip() or _fallback_summary(profile, matches, citations)
    except Exception:
        answer_text = _fallback_summary(profile, matches, citations)

    return EligibilityResponse(
        matched_schemes=matches,
        answer=answer_text,
        citations=citations,
    )
