"""
FastAPI Mock Insurance API Server.

Provides mock endpoints for two insurers (Insurer1/Plan A and Insurer2/Plan B).
Endpoints:
- GET  /api/v1/{insurer}/eligibility         — Check member eligibility & coverage
- POST /api/v1/{insurer}/pre-auth            — Submit pre-authorization request
- POST /api/v1/{insurer}/claims/calculate     — Calculate claim payout
- GET  /api/v1/{insurer}/policy/{member_id}   — Get policy details
- GET  /api/v1/{insurer}/deductible-status/{member_id} — Check deductible accumulation
"""

import uuid
from datetime import date, timedelta

from fastapi import FastAPI, HTTPException, Query

from src.mock_apis.models import (
    ClaimCalculationRequest,
    ClaimCalculationResponse,
    ClaimStatus,
    DeductibleStatus,
    EligibilityRequest,
    EligibilityResponse,
    MemberRole,
    PreAuthRequest,
    PreAuthResponse,
    PreAuthStatus,
)
from src.mock_apis.insurer1_data import (
    PLAN_A_COVERAGE,
    PLAN_A_DEDUCTIBLES,
    PLAN_A_MEMBERS,
    PLAN_A_POLICY,
)
from src.mock_apis.insurer2_data import (
    PLAN_B_COVERAGE,
    PLAN_B_DEDUCTIBLES,
    PLAN_B_MEMBERS,
    PLAN_B_POLICY,
)

app = FastAPI(
    title="DuCO-Agent Mock Insurance API",
    description="Mock insurance API server for Insurer1 (Plan A) and Insurer2 (Plan B)",
    version="1.0.0",
)

# --- Data Registry ---
INSURER_REGISTRY = {
    "insurer1": {
        "policy": PLAN_A_POLICY,
        "coverage": PLAN_A_COVERAGE,
        "members": PLAN_A_MEMBERS,
        "deductibles": PLAN_A_DEDUCTIBLES,
    },
    "insurer2": {
        "policy": PLAN_B_POLICY,
        "coverage": PLAN_B_COVERAGE,
        "members": PLAN_B_MEMBERS,
        "deductibles": PLAN_B_DEDUCTIBLES,
    },
}

# Surgical CPT codes that require pre-authorization
SURGICAL_CPT_CODES = {
    "29888", "29881", "29880", "29882", "29883",  # Knee arthroscopy
    "27447", "27446",  # Knee replacement
    "29827", "29826",  # Shoulder arthroscopy
}


def _get_insurer_data(insurer: str):
    """Retrieve insurer data or raise 404."""
    insurer_lower = insurer.lower()
    if insurer_lower not in INSURER_REGISTRY:
        raise HTTPException(
            status_code=404,
            detail=f"Insurer '{insurer}' not found. Valid: insurer1, insurer2"
        )
    return INSURER_REGISTRY[insurer_lower]


def _get_member(insurer_data: dict, member_id: str):
    """Retrieve member from insurer data or raise 404."""
    member = insurer_data["members"].get(member_id)
    if not member:
        raise HTTPException(
            status_code=404,
            detail=f"Member '{member_id}' not found in policy"
        )
    return member


# --- Health Check ---

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "DuCO Mock Insurance API"}


# --- Eligibility ---

@app.get("/api/v1/{insurer}/eligibility", response_model=EligibilityResponse)
async def check_eligibility(
    insurer: str,
    member_id: str = Query(..., description="Member ID to check"),
    policy_number: str = Query(..., description="Policy number"),
    cpt_codes: str = Query(default="", description="Comma-separated CPT codes to verify"),
):
    """Check member eligibility and coverage for specific procedures."""
    data = _get_insurer_data(insurer)
    member = _get_member(data, member_id)
    policy = data["policy"]
    coverage = data["coverage"]
    deductible = data["deductibles"].get(member_id)

    # Validate policy number
    if policy_number != policy.policy_number:
        raise HTTPException(status_code=400, detail="Policy number mismatch")

    # Check if policy is active
    today = date.today()
    is_active = policy.effective_date <= today <= policy.expiry_date

    # Check CPT code coverage
    codes = [c.strip() for c in cpt_codes.split(",") if c.strip()] if cpt_codes else []
    cpt_coverage = {}
    preauth_required = {}

    for code in codes:
        # Check if code is excluded
        if code in coverage.excluded_cpt_codes:
            cpt_coverage[code] = False
            preauth_required[code] = False
        else:
            cpt_coverage[code] = True
            # Check if pre-auth is needed (surgical codes or amount threshold)
            if code in SURGICAL_CPT_CODES:
                preauth_required[code] = True
            else:
                preauth_required[code] = False

    return EligibilityResponse(
        eligible=is_active,
        member_id=member_id,
        policy_number=policy_number,
        insurer_name=policy.insurer_name,
        plan_name=policy.plan_name,
        member_role=member.role,
        coverage=coverage,
        deductible_status=deductible,
        cpt_coverage=cpt_coverage,
        preauth_required=preauth_required,
        message="Member is eligible and policy is active" if is_active else "Policy is not active",
    )


# --- Pre-Authorization ---

@app.post("/api/v1/{insurer}/pre-auth", response_model=PreAuthResponse)
async def submit_preauth(insurer: str, request: PreAuthRequest):
    """Submit a pre-authorization request."""
    data = _get_insurer_data(insurer)
    member = _get_member(data, request.member_id)
    coverage = data["coverage"]

    # Generate a unique pre-auth ID
    preauth_id = f"PA-{insurer.upper()}-{uuid.uuid4().hex[:8].upper()}"

    # Validate: check if all procedure codes are covered
    approved_procedures = []
    denied_procedures = []

    for code in request.procedure_codes:
        if code in coverage.excluded_cpt_codes:
            denied_procedures.append(code)
        else:
            approved_procedures.append(code)

    # Check clinical justification
    conditions = []
    if not request.clinical_justification or len(request.clinical_justification) < 20:
        conditions.append("Detailed clinical justification required")

    if not request.diagnosis_codes:
        conditions.append("At least one ICD-10 diagnosis code required")

    if not request.supporting_documents:
        conditions.append("Supporting medical documents (e.g., MRI report) recommended")

    # Determine status
    if denied_procedures and not approved_procedures:
        status = PreAuthStatus.DENIED
        approved_amount = 0
    elif conditions and not request.is_emergency:
        status = PreAuthStatus.APPROVED  # Approve with conditions
        approved_amount = request.estimated_cost
    else:
        status = PreAuthStatus.APPROVED
        approved_amount = request.estimated_cost

    # Validity period
    valid_from = date.today()
    valid_until = valid_from + timedelta(days=30)

    return PreAuthResponse(
        preauth_id=preauth_id,
        status=status,
        member_id=request.member_id,
        policy_number=request.policy_number,
        approved_amount=approved_amount,
        approved_procedures=approved_procedures,
        denied_procedures=denied_procedures,
        conditions=conditions,
        valid_from=valid_from,
        valid_until=valid_until,
        message=f"Pre-authorization {status.value} for {len(approved_procedures)} procedure(s)",
    )


# --- Claim Calculation ---

@app.post("/api/v1/{insurer}/claims/calculate", response_model=ClaimCalculationResponse)
async def calculate_claim(insurer: str, request: ClaimCalculationRequest):
    """
    Calculate claim payout based on policy terms.

    Handles both primary and secondary claim calculations.
    For secondary claims, takes into account prior insurer payment.
    """
    data = _get_insurer_data(insurer)
    member = _get_member(data, request.member_id)
    policy = data["policy"]
    coverage = data["coverage"]
    deductible_status = data["deductibles"].get(request.member_id)

    claim_id = f"CLM-{insurer.upper()}-{uuid.uuid4().hex[:8].upper()}"

    # Determine the amount to process
    if request.is_primary_claim:
        amount_to_process = request.total_billed
    else:
        # Secondary: process the remaining patient responsibility from primary
        amount_to_process = request.prior_patient_responsibility

    # Step 1: Check eligible amount (exclude non-covered codes)
    eligible_amount = 0.0
    per_code_breakdown = {}

    for code in request.cpt_codes:
        billed = request.billed_amounts.get(code, 0.0)
        if code in coverage.excluded_cpt_codes:
            per_code_breakdown[code] = {
                "billed": billed,
                "eligible": 0.0,
                "status": "excluded",
                "insurer_pays": 0.0,
                "patient_pays": billed,
            }
        else:
            if request.is_primary_claim:
                code_eligible = billed
            else:
                # For secondary, prorate based on proportion of total bill
                proportion = billed / request.total_billed if request.total_billed > 0 else 0
                code_eligible = amount_to_process * proportion
            eligible_amount += code_eligible
            per_code_breakdown[code] = {
                "billed": billed,
                "eligible": code_eligible,
                "status": "covered",
            }

    if not request.is_primary_claim:
        eligible_amount = amount_to_process

    # Step 2: Apply deductible
    deductible_remaining = deductible_status.amount_remaining if deductible_status else coverage.annual_deductible
    deductible_applied = min(deductible_remaining, eligible_amount)
    after_deductible = eligible_amount - deductible_applied

    # Step 3: Apply coinsurance
    insurer_pct = coverage.coinsurance_insurer_pct / 100.0
    patient_pct = coverage.coinsurance_patient_pct / 100.0

    insurer_payment = after_deductible * insurer_pct
    patient_coinsurance = after_deductible * patient_pct

    # Step 4: Apply OOP maximum
    total_patient_responsibility = deductible_applied + patient_coinsurance
    oop_cap_reached = False

    if total_patient_responsibility > coverage.oop_maximum:
        # Cap patient responsibility at OOP max
        total_patient_responsibility = coverage.oop_maximum
        patient_coinsurance = coverage.oop_maximum - deductible_applied
        insurer_payment = eligible_amount - total_patient_responsibility
        oop_cap_reached = True

    # Step 5: Cap insurer payment at sum insured
    if insurer_payment > coverage.sum_insured:
        excess = insurer_payment - coverage.sum_insured
        insurer_payment = coverage.sum_insured
        total_patient_responsibility += excess

    # Update per-code breakdown with final amounts
    for code in request.cpt_codes:
        if per_code_breakdown.get(code, {}).get("status") == "covered":
            billed = request.billed_amounts.get(code, 0.0)
            proportion = billed / request.total_billed if request.total_billed > 0 else 0
            per_code_breakdown[code]["insurer_pays"] = round(insurer_payment * proportion, 2)
            per_code_breakdown[code]["patient_pays"] = round(total_patient_responsibility * proportion, 2)

    return ClaimCalculationResponse(
        claim_id=claim_id,
        status=ClaimStatus.APPROVED,
        member_id=request.member_id,
        policy_number=request.policy_number,
        insurer_name=policy.insurer_name,
        is_primary=request.is_primary_claim,
        total_billed=request.total_billed,
        eligible_amount=round(eligible_amount, 2),
        deductible_applied=round(deductible_applied, 2),
        coinsurance_base=round(after_deductible, 2),
        insurer_payment=round(insurer_payment, 2),
        patient_coinsurance=round(patient_coinsurance, 2),
        patient_responsibility=round(total_patient_responsibility, 2),
        oop_applied=round(total_patient_responsibility, 2),
        oop_cap_reached=oop_cap_reached,
        per_code_breakdown=per_code_breakdown,
        message=f"Claim calculated as {'primary' if request.is_primary_claim else 'secondary'} payer",
    )


# --- Policy Details ---

@app.get("/api/v1/{insurer}/policy/{member_id}")
async def get_policy_details(insurer: str, member_id: str):
    """Get full policy details for a member."""
    data = _get_insurer_data(insurer)
    member = _get_member(data, member_id)
    policy = data["policy"]

    return {
        "policy": policy.model_dump(),
        "member": member.model_dump(),
        "coverage": data["coverage"].model_dump(),
    }


# --- Deductible Status ---

@app.get("/api/v1/{insurer}/deductible-status/{member_id}", response_model=DeductibleStatus)
async def get_deductible_status(insurer: str, member_id: str):
    """Get current deductible accumulation status for a member."""
    data = _get_insurer_data(insurer)
    _get_member(data, member_id)  # Validate member exists
    deductible = data["deductibles"].get(member_id)

    if not deductible:
        raise HTTPException(status_code=404, detail="Deductible status not found")

    return deductible


# --- Run Server ---

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
