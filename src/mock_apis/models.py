"""
Pydantic models for the Mock Insurance API.

Defines request/response schemas for eligibility checks,
pre-authorization, and claim calculation endpoints.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# --- Enums ---

class MemberRole(str, Enum):
    """Role of a member on an insurance policy."""
    PRIMARY = "primary"
    DEPENDENT = "dependent"


class ClaimStatus(str, Enum):
    """Status of an insurance claim."""
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    PARTIALLY_APPROVED = "partially_approved"


class PreAuthStatus(str, Enum):
    """Status of a pre-authorization request."""
    APPROVED = "approved"
    DENIED = "denied"
    PENDING_REVIEW = "pending_review"
    INFO_REQUIRED = "info_required"


# --- Core Models ---

class MemberInfo(BaseModel):
    """Information about an insured member."""
    member_id: str = Field(..., description="Unique member identifier")
    name: str = Field(..., description="Full name of the member")
    date_of_birth: date = Field(..., description="Date of birth")
    gender: str = Field(..., description="Gender (M/F)")
    role: MemberRole = Field(..., description="Primary or Dependent")
    policy_number: str = Field(..., description="Policy number")
    relationship: str = Field(default="self", description="Relationship to primary holder")


class CoverageDetails(BaseModel):
    """Insurance coverage details for a plan."""
    sum_insured: float = Field(..., description="Total sum insured in INR")
    annual_deductible: float = Field(..., description="Annual deductible per member in INR")
    coinsurance_insurer_pct: float = Field(..., description="Insurer's coinsurance percentage (e.g., 80)")
    coinsurance_patient_pct: float = Field(..., description="Patient's coinsurance percentage (e.g., 20)")
    oop_maximum: float = Field(..., description="Out-of-pocket maximum per member per year in INR")
    room_rent_limit: Optional[float] = Field(None, description="Daily room rent sub-limit in INR")
    preauth_required_threshold: float = Field(
        default=50000,
        description="Pre-auth required for procedures above this amount in INR"
    )
    network_hospitals: list[str] = Field(default_factory=list, description="List of in-network hospital names")
    covered_cpt_codes: list[str] = Field(
        default_factory=list,
        description="CPT codes covered under this plan (empty = all standard codes covered)"
    )
    excluded_cpt_codes: list[str] = Field(
        default_factory=list,
        description="CPT codes explicitly excluded"
    )


class PolicyDetails(BaseModel):
    """Full policy details including members and coverage."""
    policy_number: str
    insurer_name: str
    plan_name: str
    effective_date: date
    expiry_date: date
    primary_holder: MemberInfo
    dependents: list[MemberInfo] = Field(default_factory=list)
    coverage: CoverageDetails


class DeductibleStatus(BaseModel):
    """Current deductible accumulation status for a member."""
    member_id: str
    policy_number: str
    annual_deductible: float
    amount_used: float = Field(default=0.0, description="Amount already applied to deductible this year")
    amount_remaining: float = Field(description="Remaining deductible for the year")
    year: int


# --- Request Models ---

class EligibilityRequest(BaseModel):
    """Request to check member eligibility."""
    member_id: str
    policy_number: str
    cpt_codes: list[str] = Field(default_factory=list, description="CPT codes to verify coverage for")
    date_of_service: date = Field(default_factory=date.today)


class PreAuthRequest(BaseModel):
    """Request for pre-authorization."""
    member_id: str
    policy_number: str
    patient_name: str
    patient_dob: date
    diagnosis_codes: list[str] = Field(..., description="ICD-10 diagnosis codes")
    procedure_codes: list[str] = Field(..., description="CPT procedure codes")
    procedure_descriptions: list[str] = Field(..., description="Human-readable procedure descriptions")
    estimated_cost: float = Field(..., description="Total estimated cost in INR")
    provider_name: str = Field(..., description="Name of the treating physician/hospital")
    clinical_justification: str = Field(..., description="Clinical rationale for the procedure")
    supporting_documents: list[str] = Field(
        default_factory=list,
        description="List of attached document references (e.g., MRI report)"
    )
    is_emergency: bool = Field(default=False)


class ClaimCalculationRequest(BaseModel):
    """Request to calculate claim payout."""
    member_id: str
    policy_number: str
    cpt_codes: list[str] = Field(..., description="CPT procedure codes")
    icd10_codes: list[str] = Field(..., description="ICD-10 diagnosis codes")
    billed_amounts: dict[str, float] = Field(
        ...,
        description="Mapping of CPT code to billed amount in INR"
    )
    total_billed: float = Field(..., description="Total billed amount in INR")
    date_of_service: date = Field(default_factory=date.today)
    is_primary_claim: bool = Field(
        default=True,
        description="True if this insurer is processing as primary"
    )
    prior_insurer_payment: float = Field(
        default=0.0,
        description="Amount already paid by primary insurer (used when this is secondary)"
    )
    prior_patient_responsibility: float = Field(
        default=0.0,
        description="Patient's remaining balance after primary insurer"
    )


# --- Response Models ---

class EligibilityResponse(BaseModel):
    """Response for eligibility check."""
    eligible: bool
    member_id: str
    policy_number: str
    insurer_name: str
    plan_name: str
    member_role: MemberRole
    coverage: CoverageDetails
    deductible_status: DeductibleStatus
    cpt_coverage: dict[str, bool] = Field(
        default_factory=dict,
        description="Mapping of CPT code to coverage status"
    )
    preauth_required: dict[str, bool] = Field(
        default_factory=dict,
        description="Mapping of CPT code to pre-auth requirement"
    )
    message: str = ""


class PreAuthResponse(BaseModel):
    """Response for pre-authorization request."""
    preauth_id: str
    status: PreAuthStatus
    member_id: str
    policy_number: str
    approved_amount: Optional[float] = None
    approved_procedures: list[str] = Field(default_factory=list)
    denied_procedures: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(
        default_factory=list,
        description="Conditions or requirements for approval"
    )
    valid_from: Optional[date] = None
    valid_until: Optional[date] = None
    message: str = ""


class ClaimCalculationResponse(BaseModel):
    """Response for claim calculation."""
    claim_id: str
    status: ClaimStatus
    member_id: str
    policy_number: str
    insurer_name: str
    is_primary: bool
    total_billed: float
    eligible_amount: float = Field(description="Amount eligible after exclusions")
    deductible_applied: float = Field(description="Deductible amount applied")
    coinsurance_base: float = Field(description="Amount subject to coinsurance after deductible")
    insurer_payment: float = Field(description="Amount the insurer will pay")
    patient_coinsurance: float = Field(description="Patient's coinsurance share")
    patient_responsibility: float = Field(description="Total patient responsibility")
    oop_applied: float = Field(
        default=0.0,
        description="Amount applied to OOP maximum"
    )
    oop_cap_reached: bool = Field(default=False)
    per_code_breakdown: dict[str, dict] = Field(
        default_factory=dict,
        description="Per-CPT-code breakdown of payments"
    )
    message: str = ""
    timestamp: datetime = Field(default_factory=datetime.now)
