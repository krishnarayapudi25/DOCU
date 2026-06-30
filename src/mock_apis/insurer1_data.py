"""
Plan A (Insurer1) - Policy Data Configuration.

Priya Sen is the Primary Policyholder.
Aarav Sen is the Dependent.

Plan Details:
- Sum Insured: ₹10,00,000
- Annual Deductible: ₹15,000 per member
- Coinsurance: 80/20 (Insurer 80%, Patient 20%)
- OOP Maximum: ₹1,00,000 per member per year
- Room rent sub-limit: ₹5,000/day
- Pre-auth required for surgical procedures > ₹50,000
"""

from datetime import date

from src.mock_apis.models import (
    CoverageDetails,
    DeductibleStatus,
    MemberInfo,
    MemberRole,
    PolicyDetails,
)

# --- Plan A Coverage Configuration ---
PLAN_A_COVERAGE = CoverageDetails(
    sum_insured=1000000.0,          # ₹10,00,000
    annual_deductible=15000.0,       # ₹15,000 per member
    coinsurance_insurer_pct=80.0,    # Insurer pays 80%
    coinsurance_patient_pct=20.0,    # Patient pays 20%
    oop_maximum=100000.0,            # ₹1,00,000 per member per year
    room_rent_limit=5000.0,          # ₹5,000/day
    preauth_required_threshold=50000.0,  # Pre-auth for procedures > ₹50,000
    network_hospitals=[
        "Kokilaben Dhirubhai Ambani Hospital",
        "Lilavati Hospital & Research Centre",
        "Hinduja Hospital",
        "Breach Candy Hospital",
        "Nanavati Max Super Speciality Hospital",
    ],
    covered_cpt_codes=[],  # Empty = all standard codes covered
    excluded_cpt_codes=["99201", "99202"],  # Minimal exclusions (example: certain E&M)
)

# --- Primary Policyholder: Priya Sen ---
PRIYA_MEMBER_INFO = MemberInfo(
    member_id="INS1-PRI-001",
    name="Priya Sen",
    date_of_birth=date(1991, 3, 15),
    gender="F",
    role=MemberRole.PRIMARY,
    policy_number="INS1-POL-2025-7890",
    relationship="self",
)

# --- Dependent: Aarav Sen ---
AARAV_MEMBER_INFO_PLAN_A = MemberInfo(
    member_id="INS1-DEP-002",
    name="Aarav Sen",
    date_of_birth=date(1993, 8, 22),
    gender="M",
    role=MemberRole.DEPENDENT,
    policy_number="INS1-POL-2025-7890",
    relationship="spouse",
)

# --- Full Policy Details ---
PLAN_A_POLICY = PolicyDetails(
    policy_number="INS1-POL-2025-7890",
    insurer_name="Insurer1",
    plan_name="Plan A - Corporate Health Shield Plus",
    effective_date=date(2025, 1, 1),
    expiry_date=date(2026, 12, 31),
    primary_holder=PRIYA_MEMBER_INFO,
    dependents=[AARAV_MEMBER_INFO_PLAN_A],
    coverage=PLAN_A_COVERAGE,
)

# --- Deductible Status (current year accumulation) ---
# Assumes no claims filed yet this policy year
PRIYA_DEDUCTIBLE_STATUS = DeductibleStatus(
    member_id="INS1-PRI-001",
    policy_number="INS1-POL-2025-7890",
    annual_deductible=15000.0,
    amount_used=0.0,
    amount_remaining=15000.0,
    year=2026,
)

AARAV_DEDUCTIBLE_STATUS_PLAN_A = DeductibleStatus(
    member_id="INS1-DEP-002",
    policy_number="INS1-POL-2025-7890",
    annual_deductible=15000.0,
    amount_used=0.0,
    amount_remaining=15000.0,
    year=2026,
)

# --- Helper: Get member by ID ---
PLAN_A_MEMBERS = {
    "INS1-PRI-001": PRIYA_MEMBER_INFO,
    "INS1-DEP-002": AARAV_MEMBER_INFO_PLAN_A,
}

PLAN_A_DEDUCTIBLES = {
    "INS1-PRI-001": PRIYA_DEDUCTIBLE_STATUS,
    "INS1-DEP-002": AARAV_DEDUCTIBLE_STATUS_PLAN_A,
}
