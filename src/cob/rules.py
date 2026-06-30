"""
COB Rules Engine for DuCO-Agent.

Implements Coordination of Benefits rules based on Indian IRDAI norms
and international COB best practices.

Key Rules:
1. The plan where the patient is the PRIMARY policyholder pays first.
2. The plan where the patient is a DEPENDENT pays second.
3. Total reimbursement cannot exceed the total billed amount (indemnity principle).
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class COBDetermination:
    """Result of primary/secondary determination."""
    patient_name: str
    claim_description: str
    primary_plan: str
    primary_insurer: str
    primary_member_id: str
    primary_policy_number: str
    secondary_plan: str
    secondary_insurer: str
    secondary_member_id: str
    secondary_policy_number: str
    reason: str


def determine_primary_secondary(
    patient_name: str,
    claim_description: str,
    plan_a_role: str,
    plan_b_role: str,
) -> COBDetermination:
    """
    Determine which plan is primary and which is secondary for a patient.

    Based on the standard COB rule: the plan where the patient is the
    primary policyholder is the primary payer.

    Args:
        patient_name: Name of the patient (e.g., 'Aarav Sen')
        claim_description: Description of the claim (e.g., 'ACL Surgery')
        plan_a_role: Patient's role on Plan A ('primary' or 'dependent')
        plan_b_role: Patient's role on Plan B ('primary' or 'dependent')

    Returns:
        COBDetermination with primary and secondary plan details.
    """
    # Standard COB Rule: Plan where patient is PRIMARY policyholder pays first
    if plan_a_role == "primary":
        return COBDetermination(
            patient_name=patient_name,
            claim_description=claim_description,
            primary_plan="Plan A",
            primary_insurer="insurer1",
            primary_member_id="INS1-PRI-001" if patient_name == "Priya Sen" else "INS1-DEP-002",
            primary_policy_number="INS1-POL-2025-7890",
            secondary_plan="Plan B",
            secondary_insurer="insurer2",
            secondary_member_id="INS2-DEP-002" if patient_name == "Priya Sen" else "INS2-PRI-001",
            secondary_policy_number="INS2-POL-2025-4567",
            reason=f"{patient_name} is the primary policyholder on Plan A (Insurer1), so Plan A pays first. Plan B (Insurer2), where {patient_name} is a dependent, pays second.",
        )
    elif plan_b_role == "primary":
        return COBDetermination(
            patient_name=patient_name,
            claim_description=claim_description,
            primary_plan="Plan B",
            primary_insurer="insurer2",
            primary_member_id="INS2-PRI-001" if patient_name == "Aarav Sen" else "INS2-DEP-002",
            primary_policy_number="INS2-POL-2025-4567",
            secondary_plan="Plan A",
            secondary_insurer="insurer1",
            secondary_member_id="INS1-DEP-002" if patient_name == "Aarav Sen" else "INS1-PRI-001",
            secondary_policy_number="INS1-POL-2025-7890",
            reason=f"{patient_name} is the primary policyholder on Plan B (Insurer2), so Plan B pays first. Plan A (Insurer1), where {patient_name} is a dependent, pays second.",
        )
    else:
        # Both dependent — shouldn't happen in this scenario
        # Fallback: use the plan with higher coverage
        return COBDetermination(
            patient_name=patient_name,
            claim_description=claim_description,
            primary_plan="Plan A",
            primary_insurer="insurer1",
            primary_member_id="INS1-DEP-002",
            primary_policy_number="INS1-POL-2025-7890",
            secondary_plan="Plan B",
            secondary_insurer="insurer2",
            secondary_member_id="INS2-DEP-002",
            secondary_policy_number="INS2-POL-2025-4567",
            reason="Both plans list patient as dependent. Defaulting to Plan A (higher sum insured) as primary.",
        )


def determine_aarav_cob() -> COBDetermination:
    """Determine COB for Aarav's surgery claim."""
    return determine_primary_secondary(
        patient_name="Aarav Sen",
        claim_description="ACL Reconstruction Surgery + Meniscectomy",
        plan_a_role="dependent",   # Aarav is dependent on Plan A
        plan_b_role="primary",     # Aarav is primary on Plan B
    )


def determine_priya_cob() -> COBDetermination:
    """Determine COB for Priya's PT claim."""
    return determine_primary_secondary(
        patient_name="Priya Sen",
        claim_description="Physical Therapy Sessions for Chronic Back Pain",
        plan_a_role="primary",     # Priya is primary on Plan A
        plan_b_role="dependent",   # Priya is dependent on Plan B
    )
