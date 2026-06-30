"""
COB Calculator for DuCO-Agent.

Performs the actual financial calculations for Coordination of Benefits:
- Deductible application
- Coinsurance splits
- OOP maximum enforcement
- Primary → Secondary claim flow
- Cross-plan optimization
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ClaimBreakdown:
    """Breakdown of a single claim calculation."""
    payer: str                    # 'Plan A' or 'Plan B'
    insurer: str                  # 'insurer1' or 'insurer2'
    role: str                     # 'primary' or 'secondary'
    total_billed: float
    amount_to_process: float      # Amount this payer is processing
    deductible_applied: float
    eligible_after_deductible: float
    coinsurance_rate: float       # Insurer's percentage (e.g., 80.0)
    insurer_payment: float
    patient_coinsurance: float
    patient_responsibility: float  # deductible + coinsurance
    oop_cap_reached: bool = False


@dataclass
class COBCalculationResult:
    """Full COB calculation result for a claim."""
    patient_name: str
    claim_description: str
    total_billed: float
    primary_claim: ClaimBreakdown
    secondary_claim: ClaimBreakdown
    total_insurer_payment: float
    final_patient_oop: float
    savings_from_cob: float       # How much COB saved vs. single-plan


def calculate_primary_claim(
    total_billed: float,
    deductible: float,
    coinsurance_insurer_pct: float,
    oop_maximum: float,
    payer_name: str = "Plan A",
    insurer_name: str = "insurer1",
) -> ClaimBreakdown:
    """
    Calculate claim payment for the primary insurer.

    Args:
        total_billed: Total billed amount in INR
        deductible: Remaining deductible for the member
        coinsurance_insurer_pct: Insurer's coinsurance percentage (e.g., 80.0)
        oop_maximum: Out-of-pocket maximum for the member
        payer_name: Display name of the plan
        insurer_name: Insurer identifier

    Returns:
        ClaimBreakdown with all calculated amounts.
    """
    # Step 1: Apply deductible
    deductible_applied = min(deductible, total_billed)
    eligible_after_deductible = total_billed - deductible_applied

    # Step 2: Apply coinsurance
    insurer_pct = coinsurance_insurer_pct / 100.0
    patient_pct = 1.0 - insurer_pct

    insurer_payment = eligible_after_deductible * insurer_pct
    patient_coinsurance = eligible_after_deductible * patient_pct

    # Step 3: Calculate total patient responsibility
    patient_responsibility = deductible_applied + patient_coinsurance

    # Step 4: Apply OOP maximum
    oop_cap_reached = False
    if patient_responsibility > oop_maximum:
        patient_responsibility = oop_maximum
        patient_coinsurance = oop_maximum - deductible_applied
        insurer_payment = total_billed - patient_responsibility
        oop_cap_reached = True

    return ClaimBreakdown(
        payer=payer_name,
        insurer=insurer_name,
        role="primary",
        total_billed=total_billed,
        amount_to_process=total_billed,
        deductible_applied=round(deductible_applied, 2),
        eligible_after_deductible=round(eligible_after_deductible, 2),
        coinsurance_rate=coinsurance_insurer_pct,
        insurer_payment=round(insurer_payment, 2),
        patient_coinsurance=round(patient_coinsurance, 2),
        patient_responsibility=round(patient_responsibility, 2),
        oop_cap_reached=oop_cap_reached,
    )


def calculate_secondary_claim(
    total_billed: float,
    primary_patient_responsibility: float,
    deductible: float,
    coinsurance_insurer_pct: float,
    oop_maximum: float,
    payer_name: str = "Plan B",
    insurer_name: str = "insurer2",
) -> ClaimBreakdown:
    """
    Calculate claim payment for the secondary insurer.

    The secondary insurer processes the remaining patient responsibility
    from the primary insurer's calculation.

    Args:
        total_billed: Original total billed amount
        primary_patient_responsibility: Patient's remaining balance after primary
        deductible: Remaining deductible for the member on secondary plan
        coinsurance_insurer_pct: Secondary insurer's coinsurance percentage
        oop_maximum: OOP maximum on secondary plan
        payer_name: Display name of the plan
        insurer_name: Insurer identifier

    Returns:
        ClaimBreakdown with all calculated amounts.
    """
    amount_to_process = primary_patient_responsibility

    # Step 1: Apply secondary deductible
    deductible_applied = min(deductible, amount_to_process)
    eligible_after_deductible = amount_to_process - deductible_applied

    # Step 2: Apply secondary coinsurance
    insurer_pct = coinsurance_insurer_pct / 100.0
    patient_pct = 1.0 - insurer_pct

    insurer_payment = eligible_after_deductible * insurer_pct
    patient_coinsurance = eligible_after_deductible * patient_pct

    # Step 3: Calculate patient responsibility
    patient_responsibility = deductible_applied + patient_coinsurance

    # Step 4: Apply OOP maximum
    oop_cap_reached = False
    if patient_responsibility > oop_maximum:
        patient_responsibility = oop_maximum
        patient_coinsurance = oop_maximum - deductible_applied
        insurer_payment = amount_to_process - patient_responsibility
        oop_cap_reached = True

    # Step 5: Ensure total payments don't exceed total billed (indemnity principle)
    # This is enforced at the COB level, not individual claim level

    return ClaimBreakdown(
        payer=payer_name,
        insurer=insurer_name,
        role="secondary",
        total_billed=total_billed,
        amount_to_process=round(amount_to_process, 2),
        deductible_applied=round(deductible_applied, 2),
        eligible_after_deductible=round(eligible_after_deductible, 2),
        coinsurance_rate=coinsurance_insurer_pct,
        insurer_payment=round(insurer_payment, 2),
        patient_coinsurance=round(patient_coinsurance, 2),
        patient_responsibility=round(patient_responsibility, 2),
        oop_cap_reached=oop_cap_reached,
    )


def calculate_cob(
    patient_name: str,
    claim_description: str,
    total_billed: float,
    primary_deductible: float,
    primary_coinsurance_pct: float,
    primary_oop_max: float,
    primary_plan_name: str,
    primary_insurer: str,
    secondary_deductible: float,
    secondary_coinsurance_pct: float,
    secondary_oop_max: float,
    secondary_plan_name: str,
    secondary_insurer: str,
) -> COBCalculationResult:
    """
    Perform full COB calculation for a claim.

    Calculates primary claim, then passes remaining patient responsibility
    to secondary insurer.

    Returns:
        COBCalculationResult with complete breakdown.
    """
    # Calculate primary claim
    primary = calculate_primary_claim(
        total_billed=total_billed,
        deductible=primary_deductible,
        coinsurance_insurer_pct=primary_coinsurance_pct,
        oop_maximum=primary_oop_max,
        payer_name=primary_plan_name,
        insurer_name=primary_insurer,
    )

    # Calculate secondary claim (processes primary's patient responsibility)
    secondary = calculate_secondary_claim(
        total_billed=total_billed,
        primary_patient_responsibility=primary.patient_responsibility,
        deductible=secondary_deductible,
        coinsurance_insurer_pct=secondary_coinsurance_pct,
        oop_maximum=secondary_oop_max,
        payer_name=secondary_plan_name,
        insurer_name=secondary_insurer,
    )

    # Total insurer payments
    total_insurer_payment = primary.insurer_payment + secondary.insurer_payment

    # Final patient OOP
    final_patient_oop = secondary.patient_responsibility

    # Enforce indemnity principle: total payments can't exceed total billed
    if total_insurer_payment + final_patient_oop > total_billed:
        excess = (total_insurer_payment + final_patient_oop) - total_billed
        final_patient_oop = max(0, final_patient_oop - excess)

    # Calculate savings vs. single plan (using primary only)
    savings = primary.patient_responsibility - final_patient_oop

    return COBCalculationResult(
        patient_name=patient_name,
        claim_description=claim_description,
        total_billed=total_billed,
        primary_claim=primary,
        secondary_claim=secondary,
        total_insurer_payment=round(total_insurer_payment, 2),
        final_patient_oop=round(final_patient_oop, 2),
        savings_from_cob=round(savings, 2),
    )


def calculate_aarav_surgery() -> COBCalculationResult:
    """
    Calculate COB for Aarav's ACL surgery.

    Primary: Plan B (Insurer2) — Aarav is primary policyholder
    Secondary: Plan A (Insurer1) — Aarav is dependent
    """
    return calculate_cob(
        patient_name="Aarav Sen",
        claim_description="ACL Reconstruction + Meniscectomy",
        total_billed=450000.0,
        # Primary: Plan B
        primary_deductible=10000.0,
        primary_coinsurance_pct=70.0,
        primary_oop_max=75000.0,
        primary_plan_name="Plan B",
        primary_insurer="insurer2",
        # Secondary: Plan A
        secondary_deductible=15000.0,
        secondary_coinsurance_pct=80.0,
        secondary_oop_max=100000.0,
        secondary_plan_name="Plan A",
        secondary_insurer="insurer1",
    )


def calculate_priya_pt() -> COBCalculationResult:
    """
    Calculate COB for Priya's Physical Therapy.

    Primary: Plan A (Insurer1) — Priya is primary policyholder
    Secondary: Plan B (Insurer2) — Priya is dependent
    """
    return calculate_cob(
        patient_name="Priya Sen",
        claim_description="Physical Therapy Sessions",
        total_billed=30000.0,
        # Primary: Plan A
        primary_deductible=15000.0,
        primary_coinsurance_pct=80.0,
        primary_oop_max=100000.0,
        primary_plan_name="Plan A",
        primary_insurer="insurer1",
        # Secondary: Plan B
        secondary_deductible=10000.0,
        secondary_coinsurance_pct=70.0,
        secondary_oop_max=75000.0,
        secondary_plan_name="Plan B",
        secondary_insurer="insurer2",
    )
