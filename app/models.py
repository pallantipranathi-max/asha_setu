"""Pydantic schemas and SQLModel persistence models for Asha Setu."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field
from sqlmodel import Field as SQLField
from sqlmodel import SQLModel


class CitizenProfile(BaseModel):
    """Structured citizen inputs for deterministic scheme eligibility checks."""

    age: int = Field(..., ge=0, le=120, description="Citizen age in years")
    annual_income_inr: int = Field(..., ge=0, description="Annual household income in INR")
    occupation: str = Field(
        ...,
        description="Citizen occupation (e.g., student, farmer, worker, senior_citizen, other)",
    )
    state: str = Field(default="Telangana", description="State of residence")
    question: str = Field(..., min_length=3, description="Citizen's question about welfare schemes")


class SchemeMatch(BaseModel):
    """Deterministic eligibility result returned by Python rule tools."""

    scheme_name: str
    eligible: bool
    reason: str
    required_documents: list[str]


class EligibilityResponse(BaseModel):
    """Final structured API response combining deterministic tool checks and PDF citations."""

    matched_schemes: list[SchemeMatch]
    answer: str
    citations: list[str]


class EligibilityRecord(SQLModel, table=True):
    """SQLite audit log of citizen eligibility queries."""

    id: Optional[int] = SQLField(default=None, primary_key=True)
    age: int
    annual_income_inr: int
    occupation: str
    state: str
    question: str
    matched_count: int
    created_at: datetime = SQLField(default_factory=lambda: datetime.now(timezone.utc))
