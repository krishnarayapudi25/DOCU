"""
COB Adjudicator Agent for DuCO-Agent.

LangGraph node that:
1. Determines primary/secondary for each claim
2. Calculates payouts using the COB calculator
3. Runs the optimizer to verify optimal routing
4. Prepares financial breakdown for HITL review
"""

from langchain_core.messages import AIMessage

from src.agents.state import AgentState
from src.cob.rules import determine_aarav_cob, determine_priya_cob
from src.cob.calculator import calculate_aarav_surgery, calculate_priya_pt
from src.cob.optimizer import optimize_claim_routing


def cob_adjudicator_agent(state: AgentState) -> dict:
    """
    COB Adjudicator Agent Node — Determines primary/secondary and calculates payouts.

    Steps:
    1. Determine primary/secondary for Aarav's surgery
    2. Determine primary/secondary for Priya's PT
    3. Calculate COB payouts for both claims
    4. Run optimizer to verify optimal routing
    5. Prepare financial breakdown

    Returns:
        State update with cob_determination, financial_breakdown, and HITL gate.
    """
    messages = []
    errors = []

    messages.append(AIMessage(content="💰 **COB Adjudicator Agent**: Starting Coordination of Benefits analysis..."))

    # --- Step 1: Determine Primary/Secondary ---
    messages.append(AIMessage(content="🔍 Determining primary/secondary insurer for each claim..."))

    aarav_cob = determine_aarav_cob()
    priya_cob = determine_priya_cob()

    cob_determination = {
        "aarav_surgery": {
            "primary": aarav_cob.primary_plan,
            "primary_insurer": aarav_cob.primary_insurer,
            "primary_member_id": aarav_cob.primary_member_id,
            "primary_policy": aarav_cob.primary_policy_number,
            "secondary": aarav_cob.secondary_plan,
            "secondary_insurer": aarav_cob.secondary_insurer,
            "secondary_member_id": aarav_cob.secondary_member_id,
            "secondary_policy": aarav_cob.secondary_policy_number,
            "reason": aarav_cob.reason,
        },
        "priya_pt": {
            "primary": priya_cob.primary_plan,
            "primary_insurer": priya_cob.primary_insurer,
            "primary_member_id": priya_cob.primary_member_id,
            "primary_policy": priya_cob.primary_policy_number,
            "secondary": priya_cob.secondary_plan,
            "secondary_insurer": priya_cob.secondary_insurer,
            "secondary_member_id": priya_cob.secondary_member_id,
            "secondary_policy": priya_cob.secondary_policy_number,
            "reason": priya_cob.reason,
        },
    }

    messages.append(AIMessage(content=f"""✅ **COB Determination**:
- **Aarav's Surgery**: Primary = {aarav_cob.primary_plan} ({aarav_cob.primary_insurer}) → Secondary = {aarav_cob.secondary_plan} ({aarav_cob.secondary_insurer})
  _Reason: {aarav_cob.reason}_
- **Priya's PT**: Primary = {priya_cob.primary_plan} ({priya_cob.primary_insurer}) → Secondary = {priya_cob.secondary_plan} ({priya_cob.secondary_insurer})
  _Reason: {priya_cob.reason}_"""))

    # --- Step 2: Calculate COB Payouts ---
    messages.append(AIMessage(content="🧮 Calculating claim payouts..."))

    aarav_result = calculate_aarav_surgery()
    priya_result = calculate_priya_pt()

    family_total_oop = aarav_result.final_patient_oop + priya_result.final_patient_oop

    # --- Step 3: Run Optimizer ---
    messages.append(AIMessage(content="⚡ Running claim routing optimizer..."))

    aarav_opt = optimize_claim_routing(
        patient_name="Aarav Sen",
        claim_description="ACL Surgery",
        total_billed=450000.0,
        plan_a_deductible=15000.0,
        plan_a_coinsurance=80.0,
        plan_a_oop_max=100000.0,
        plan_b_deductible=10000.0,
        plan_b_coinsurance=70.0,
        plan_b_oop_max=75000.0,
        standard_primary="Plan B",
    )

    priya_opt = optimize_claim_routing(
        patient_name="Priya Sen",
        claim_description="Physical Therapy",
        total_billed=30000.0,
        plan_a_deductible=15000.0,
        plan_a_coinsurance=80.0,
        plan_a_oop_max=100000.0,
        plan_b_deductible=10000.0,
        plan_b_coinsurance=70.0,
        plan_b_oop_max=75000.0,
        standard_primary="Plan A",
    )

    # --- Step 4: Build Financial Breakdown ---
    def _breakdown_to_dict(result):
        return {
            "total_billed": result.total_billed,
            "primary_claim": {
                "payer": result.primary_claim.payer,
                "insurer": result.primary_claim.insurer,
                "deductible_applied": result.primary_claim.deductible_applied,
                "eligible_after_deductible": result.primary_claim.eligible_after_deductible,
                "coinsurance_rate": result.primary_claim.coinsurance_rate,
                "insurer_payment": result.primary_claim.insurer_payment,
                "patient_coinsurance": result.primary_claim.patient_coinsurance,
                "patient_responsibility": result.primary_claim.patient_responsibility,
            },
            "secondary_claim": {
                "payer": result.secondary_claim.payer,
                "insurer": result.secondary_claim.insurer,
                "amount_to_process": result.secondary_claim.amount_to_process,
                "deductible_applied": result.secondary_claim.deductible_applied,
                "eligible_after_deductible": result.secondary_claim.eligible_after_deductible,
                "coinsurance_rate": result.secondary_claim.coinsurance_rate,
                "insurer_payment": result.secondary_claim.insurer_payment,
                "patient_coinsurance": result.secondary_claim.patient_coinsurance,
                "patient_responsibility": result.secondary_claim.patient_responsibility,
            },
            "total_insurer_payment": result.total_insurer_payment,
            "final_patient_oop": result.final_patient_oop,
            "savings_from_cob": result.savings_from_cob,
        }

    financial_breakdown = {
        "aarav_surgery": _breakdown_to_dict(aarav_result),
        "priya_pt": _breakdown_to_dict(priya_result),
        "family_total_oop": family_total_oop,
        "optimization_notes": {
            "aarav": aarav_opt.explanation,
            "priya": priya_opt.explanation,
        },
    }

    # --- Financial Summary Message ---
    summary = f"""💰 **Financial Breakdown — COB Calculation Complete**

---

### Aarav's ACL Surgery (Total: ₹4,50,000)

| Step | Description | Amount |
|------|-------------|--------|
| **Primary: {aarav_result.primary_claim.payer}** | Aarav is primary policyholder | |
| 1 | Total billed | ₹{aarav_result.total_billed:,.0f} |
| 2 | Less: Deductible | -₹{aarav_result.primary_claim.deductible_applied:,.0f} |
| 3 | Eligible amount | ₹{aarav_result.primary_claim.eligible_after_deductible:,.0f} |
| 4 | {aarav_result.primary_claim.payer} pays {aarav_result.primary_claim.coinsurance_rate:.0f}% | ₹{aarav_result.primary_claim.insurer_payment:,.0f} |
| 5 | Patient after primary | ₹{aarav_result.primary_claim.patient_responsibility:,.0f} |
| **Secondary: {aarav_result.secondary_claim.payer}** | Aarav is dependent | |
| 6 | Remaining balance | ₹{aarav_result.secondary_claim.amount_to_process:,.0f} |
| 7 | Less: Deductible | -₹{aarav_result.secondary_claim.deductible_applied:,.0f} |
| 8 | Eligible for secondary | ₹{aarav_result.secondary_claim.eligible_after_deductible:,.0f} |
| 9 | {aarav_result.secondary_claim.payer} pays {aarav_result.secondary_claim.coinsurance_rate:.0f}% | ₹{aarav_result.secondary_claim.insurer_payment:,.0f} |
| 10 | **Final Patient OOP** | **₹{aarav_result.final_patient_oop:,.0f}** |

---

### Priya's PT Sessions (Total: ₹30,000)

| Step | Description | Amount |
|------|-------------|--------|
| **Primary: {priya_result.primary_claim.payer}** | Priya is primary policyholder | |
| 1 | Total billed | ₹{priya_result.total_billed:,.0f} |
| 2 | Less: Deductible | -₹{priya_result.primary_claim.deductible_applied:,.0f} |
| 3 | Eligible amount | ₹{priya_result.primary_claim.eligible_after_deductible:,.0f} |
| 4 | {priya_result.primary_claim.payer} pays {priya_result.primary_claim.coinsurance_rate:.0f}% | ₹{priya_result.primary_claim.insurer_payment:,.0f} |
| 5 | Patient after primary | ₹{priya_result.primary_claim.patient_responsibility:,.0f} |
| **Secondary: {priya_result.secondary_claim.payer}** | Priya is dependent | |
| 6 | Remaining balance | ₹{priya_result.secondary_claim.amount_to_process:,.0f} |
| 7 | Less: Deductible | -₹{priya_result.secondary_claim.deductible_applied:,.0f} |
| 8 | Eligible for secondary | ₹{priya_result.secondary_claim.eligible_after_deductible:,.0f} |
| 9 | {priya_result.secondary_claim.payer} pays {priya_result.secondary_claim.coinsurance_rate:.0f}% | ₹{priya_result.secondary_claim.insurer_payment:,.0f} |
| 10 | **Final Patient OOP** | **₹{priya_result.final_patient_oop:,.0f}** |

---

### 👨‍👩‍👦 Family Summary
| | Aarav | Priya | Total |
|---|---|---|---|
| Total Billed | ₹4,50,000 | ₹30,000 | ₹4,80,000 |
| Insurance Covers | ₹{aarav_result.total_insurer_payment:,.0f} | ₹{priya_result.total_insurer_payment:,.0f} | ₹{aarav_result.total_insurer_payment + priya_result.total_insurer_payment:,.0f} |
| **Patient OOP** | **₹{aarav_result.final_patient_oop:,.0f}** | **₹{priya_result.final_patient_oop:,.0f}** | **₹{family_total_oop:,.0f}** |
| COB Savings | ₹{aarav_result.savings_from_cob:,.0f} | ₹{priya_result.savings_from_cob:,.0f} | ₹{aarav_result.savings_from_cob + priya_result.savings_from_cob:,.0f} |

⚡ **Optimization Notes**:
- {aarav_opt.explanation}
- {priya_opt.explanation}

**⏸️ Awaiting your approval to proceed with pre-authorization letter generation...**"""

    messages.append(AIMessage(content=summary))

    return {
        "messages": messages,
        "cob_determination": cob_determination,
        "financial_breakdown": financial_breakdown,
        "current_phase": "hitl_financial",
        "hitl_pending": "financial_review",
        "hitl_approved": False,
        "errors": errors,
    }
