"""
Plan B (Insurer2) - Policy Data Configuration.

Aarav Sen is the Primary Policyholder.
Priya Sen is the Dependent.

Plan Details:
- Sum Insured: ₹5,00,000
- Annual Deductible: ₹10,000 per member
- Coinsurance: 70/30 (Insurer 70%, Patient 30%)
- OOP Maximum: ₹75,000 per member per year
- No room rent sub-limit
- Pre-auth required for ALL surgical procedures
"""

from datetime import date

from src.mock_apis.models import (
    CoverageDetails,
    DeductibleStatus,
    MemberInfo,
    MemberRole,
    PolicyDetails,
)

# --- Plan B Coverage Configuration ---
PLAN_B_COVERAGE = CoverageDetails(
    sum_insured=500000.0,            # ₹5,00,000
    annual_deductible=10000.0,        # ₹10,000 per member
    coinsurance_insurer_pct=70.0,     # Insurer pays 70%
    coinsurance_patient_pct=30.0,     # Patient pays 30%
    oop_maximum=75000.0,              # ₹75,000 per member per year
    room_rent_limit=None,             # No room rent sub-limit
    preauth_required_threshold=0.0,   # Pre-auth required for ALL surgical procedures
    network_hospitals=[
        "Kokilaben Dhirubhai Ambani Hospital",
        "Lilavati Hospital & Research Centre",
        "Fortis Hospital",
        "Apollo Hospital",
        "Nanavati Max Super Speciality Hospital",
    ],
    covered_cpt_codes=[],  # Empty = all standard codes covered
    excluded_cpt_codes=[],
)

# --- Primary Policyholder: Aarav Sen ---
AARAV_MEMBER_INFO = MemberInfo(
    member_id="INS2-PRI-001",
    name="Aarav Sen",
    date_of_birth=date(1993, 8, 22),
    gender="M",
    role=MemberRole.PRIMARY,
    policy_number="INS2-POL-2025-4567",
    relationship="self",
)

# --- Dependent: Priya Sen ---
PRIYA_MEMBER_INFO_PLAN_B = MemberInfo(
    member_id="INS2-DEP-002",
    name="Priya Sen",
    date_of_birth=date(1991, 3, 15),
    gender="F",
    role=MemberRole.DEPENDENT,
    policy_number="INS2-POL-2025-4567",
    relationship="spouse",
)

# --- Full Policy Details ---
PLAN_B_POLICY = PolicyDetails(
    policy_number="INS2-POL-2025-4567",
    insurer_name="Insurer2",
    plan_name="Plan B - Corporate MediCare Essential",
    effective_date=date(2025, 1, 1),
    expiry_date=date(2026, 12, 31),
    primary_holder=AARAV_MEMBER_INFO,
    dependents=[PRIYA_MEMBER_INFO_PLAN_B],
    coverage=PLAN_B_COVERAGE,
)

# --- Deductible Status (current year accumulation) ---
AARAV_DEDUCTIBLE_STATUS = DeductibleStatus(
    member_id="INS2-PRI-001",
    policy_number="INS2-POL-2025-4567",
    annual_deductible=10000.0,
    amount_used=0.0,
    amount_remaining=10000.0,
    year=2026,
)

PRIYA_DEDUCTIBLE_STATUS_PLAN_B = DeductibleStatus(
    member_id="INS2-DEP-002",
    policy_number="INS2-POL-2025-4567",
    annual_deductible=10000.0,
    amount_used=0.0,
    amount_remaining=10000.0,
    year=2026,
)

# --- Helper: Get member by ID ---
PLAN_B_MEMBERS = {
    "INS2-PRI-001": AARAV_MEMBER_INFO,
    "INS2-DEP-002": PRIYA_MEMBER_INFO_PLAN_B,
}

PLAN_B_DEDUCTIBLES = {
    "INS2-PRI-001": AARAV_DEDUCTIBLE_STATUS,
    "INS2-DEP-002": PRIYA_DEDUCTIBLE_STATUS_PLAN_B,
}
