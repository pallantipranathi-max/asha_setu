"""Offline unit and API tests for Asha Setu."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.tools import evaluate_citizen_schemes


def test_evaluate_student_eligible_for_epass_and_aarogyasri() -> None:
    results = evaluate_citizen_schemes(
        age=20,
        annual_income_inr=150000,
        occupation="student",
        state="Telangana",
    )
    eligible_names = {r["scheme_name"] for r in results if r["eligible"]}
    assert "Telangana ePASS Post-Matric Scholarship" in eligible_names
    assert "Rajiv Aarogyasri Health Coverage" in eligible_names
    assert "Telangana Rythu Bharosa" not in eligible_names


def test_evaluate_farmer_eligible_for_rythu_bharosa_and_pm_kisan() -> None:
    results = evaluate_citizen_schemes(
        age=42,
        annual_income_inr=180000,
        occupation="farmer",
        state="Telangana",
    )
    eligible_names = {r["scheme_name"] for r in results if r["eligible"]}
    assert "Telangana Rythu Bharosa" in eligible_names
    assert "PM-KISAN Samman Nidhi" in eligible_names


def test_check_eligibility_endpoint_and_history(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with TestClient(app) as client:
        resp = client.post(
            "/check-eligibility",
            json={
                "age": 21,
                "annual_income_inr": 120000,
                "occupation": "student",
                "state": "Telangana",
                "question": "Which scholarships do I qualify for?",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["matched_schemes"]) == 4
        assert len(body["citations"]) >= 1

        hist = client.get("/history")
        assert hist.status_code == 200
        assert len(hist.json()) >= 1
