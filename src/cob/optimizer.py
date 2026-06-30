"""
COB Optimizer for DuCO-Agent.

Evaluates alternative claim routing strategies to minimize
total family out-of-pocket expenses.
"""

from dataclasses import dataclass

from src.cob.calculator import calculate_cob, COBCalculationResult


@dataclass
class OptimizationResult:
    """Result of COB optimization analysis."""
    recommended_strategy: str
    standard_oop: float
    alternative_oop: float
    is_standard_optimal: bool
    savings_vs_alternative: float
    explanation: str


def optimize_claim_routing(
    patient_name: str,
    claim_description: str,
    total_billed: float,
    plan_a_deductible: float,
    plan_a_coinsurance: float,
    plan_a_oop_max: float,
    plan_b_deductible: float,
    plan_b_coinsurance: float,
    plan_b_oop_max: float,
    standard_primary: str = "Plan A",
) -> OptimizationResult:
    """
    Compare standard vs. alternative claim routing to find optimal path.

    Evaluates two scenarios:
    1. Standard: Primary as determined by COB rules
    2. Alternative: Swap primary and secondary

    Args:
        patient_name: Patient name
        claim_description: Claim description
        total_billed: Total billed amount
        plan_a_*: Plan A coverage parameters
        plan_b_*: Plan B coverage parameters
        standard_primary: Which plan is normally primary per COB rules

    Returns:
        OptimizationResult with comparison and recommendation.
    """
    # Scenario 1: Standard routing (per COB rules)
    if standard_primary == "Plan A":
        standard_result = calculate_cob(
            patient_name=patient_name,
            claim_description=claim_description,
            total_billed=total_billed,
            primary_deductible=plan_a_deductible,
            primary_coinsurance_pct=plan_a_coinsurance,
            primary_oop_max=plan_a_oop_max,
            primary_plan_name="Plan A",
            primary_insurer="insurer1",
            secondary_deductible=plan_b_deductible,
            secondary_coinsurance_pct=plan_b_coinsurance,
            secondary_oop_max=plan_b_oop_max,
            secondary_plan_name="Plan B",
            secondary_insurer="insurer2",
        )
        alternative_result = calculate_cob(
            patient_name=patient_name,
            claim_description=claim_description,
            total_billed=total_billed,
            primary_deductible=plan_b_deductible,
            primary_coinsurance_pct=plan_b_coinsurance,
            primary_oop_max=plan_b_oop_max,
            primary_plan_name="Plan B",
            primary_insurer="insurer2",
            secondary_deductible=plan_a_deductible,
            secondary_coinsurance_pct=plan_a_coinsurance,
            secondary_oop_max=plan_a_oop_max,
            secondary_plan_name="Plan A",
            secondary_insurer="insurer1",
        )
    else:
        standard_result = calculate_cob(
            patient_name=patient_name,
            claim_description=claim_description,
            total_billed=total_billed,
            primary_deductible=plan_b_deductible,
            primary_coinsurance_pct=plan_b_coinsurance,
            primary_oop_max=plan_b_oop_max,
            primary_plan_name="Plan B",
            primary_insurer="insurer2",
            secondary_deductible=plan_a_deductible,
            secondary_coinsurance_pct=plan_a_coinsurance,
            secondary_oop_max=plan_a_oop_max,
            secondary_plan_name="Plan A",
            secondary_insurer="insurer1",
        )
        alternative_result = calculate_cob(
            patient_name=patient_name,
            claim_description=claim_description,
            total_billed=total_billed,
            primary_deductible=plan_a_deductible,
            primary_coinsurance_pct=plan_a_coinsurance,
            primary_oop_max=plan_a_oop_max,
            primary_plan_name="Plan A",
            primary_insurer="insurer1",
            secondary_deductible=plan_b_deductible,
            secondary_coinsurance_pct=plan_b_coinsurance,
            secondary_oop_max=plan_b_oop_max,
            secondary_plan_name="Plan B",
            secondary_insurer="insurer2",
        )

    standard_oop = standard_result.final_patient_oop
    alternative_oop = alternative_result.final_patient_oop
    is_standard_optimal = standard_oop <= alternative_oop

    if is_standard_optimal:
        savings = alternative_oop - standard_oop
        explanation = (
            f"The standard COB routing ({standard_primary} as primary) is optimal. "
            f"Patient OOP: ₹{standard_oop:,.0f}. "
            f"Alternative routing would cost ₹{savings:,.0f} more."
        )
        recommended = f"Standard: {standard_primary} as primary"
    else:
        savings = standard_oop - alternative_oop
        alt_primary = "Plan B" if standard_primary == "Plan A" else "Plan A"
        explanation = (
            f"ALERT: Alternative routing ({alt_primary} as primary) would save ₹{savings:,.0f}. "
            f"However, standard COB rules mandate {standard_primary} as primary. "
            f"The patient may request an exception from the insurer."
        )
        recommended = f"Standard: {standard_primary} as primary (mandated by COB rules)"

    return OptimizationResult(
        recommended_strategy=recommended,
        standard_oop=standard_oop,
        alternative_oop=alternative_oop,
        is_standard_optimal=is_standard_optimal,
        savings_vs_alternative=round(abs(standard_oop - alternative_oop), 2),
        explanation=explanation,
    )
