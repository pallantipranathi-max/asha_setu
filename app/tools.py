"""Deterministic Python welfare scheme rule tools for Gemini function calling."""

from __future__ import annotations

from app.models import SchemeMatch


def evaluate_citizen_schemes(
    age: int,
    annual_income_inr: int,
    occupation: str,
    state: str = "Telangana",
) -> list[dict]:
    """Evaluate real Telangana & Central welfare scheme eligibility deterministically.

    Args:
        age: Citizen's age in years.
        annual_income_inr: Annual household income in INR.
        occupation: Citizen's occupation (student, farmer, worker, senior_citizen, other).
        state: State of residence (defaults to Telangana).

    Returns:
        List of scheme evaluation dicts with eligibility, exact reason, and required documents.
    """
    occ = occupation.strip().lower()
    st = state.strip().lower()
    results: list[SchemeMatch] = []

    # 1. Telangana ePASS Post-Matric Scholarship
    epass_eligible = st == "telangana" and occ == "student" and 16 <= age <= 35 and annual_income_inr <= 200000
    results.append(
        SchemeMatch(
            scheme_name="Telangana ePASS Post-Matric Scholarship",
            eligible=epass_eligible,
            reason=(
                "Eligible: Telangana student aged 16-35 with annual family income <= INR 2,00,000."
                if epass_eligible
                else "Not eligible: Requires Telangana residence, student status, age 16-35, and income <= INR 2,00,000."
            ),
            required_documents=[
                "Aadhaar Card",
                "Telangana Income Certificate (< INR 2,00,000)",
                "Caste / Study / Bonafide Certificate",
                "SSC Memo & Bank Passbook",
            ],
        )
    )

    # 2. Rythu Bharosa (Telangana Farmer Investment Support)
    rythu_eligible = st == "telangana" and occ == "farmer" and age >= 18
    results.append(
        SchemeMatch(
            scheme_name="Telangana Rythu Bharosa",
            eligible=rythu_eligible,
            reason=(
                "Eligible: Registered Telangana farmer aged 18 or older."
                if rythu_eligible
                else "Not eligible: Restricted to Telangana farmers aged 18+."
            ),
            required_documents=[
                "Pattadar Passbook / Land Ownership Record",
                "Aadhaar Card",
                "Active Bank Account linked with Aadhaar",
            ],
        )
    )

    # 3. Rajiv Aarogyasri Health Insurance (Telangana BPL Families)
    aarogyasri_eligible = st == "telangana" and annual_income_inr <= 500000
    results.append(
        SchemeMatch(
            scheme_name="Rajiv Aarogyasri Health Coverage",
            eligible=aarogyasri_eligible,
            reason=(
                "Eligible: Telangana household with annual income <= INR 5,00,000."
                if aarogyasri_eligible
                else "Not eligible: Requires Telangana residence and annual household income <= INR 5,00,000."
            ),
            required_documents=[
                "White Ration Card / Food Security Card",
                "Aadhaar Card",
                "Income Certificate (<= INR 5,00,000)",
            ],
        )
    )

    # 4. PM-KISAN Samman Nidhi (Central Scheme)
    pm_kisan_eligible = occ == "farmer" and age >= 18 and annual_income_inr <= 600000
    results.append(
        SchemeMatch(
            scheme_name="PM-KISAN Samman Nidhi",
            eligible=pm_kisan_eligible,
            reason=(
                "Eligible: Farmer aged 18+ meeting small/marginal income criteria."
                if pm_kisan_eligible
                else "Not eligible: Requires farmer occupation, age 18+, and income <= INR 6,00,000."
            ),
            required_documents=[
                "Landholding / RoR Documents",
                "Aadhaar Card",
                "Bank Account Details",
            ],
        )
    )

    return [item.model_dump() for item in results]
