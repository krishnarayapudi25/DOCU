"""
Validator Agent for DuCO-Agent.

LangGraph node that performs reflection and quality assurance checks:
1. Mathematical accuracy — totals add up
2. CPT/ICD code validation
3. Pre-auth letter completeness
4. Routes back to COB adjudicator if validation fails
"""

from langchain_core.messages import AIMessage

from src.agents.state import AgentState


def validator_agent(state: AgentState) -> dict:
    """
    Validator Agent Node — Cross-checks all outputs for accuracy and completeness.

    Checks:
    1. Math check: insurer payments + patient OOP = total billed
    2. Code check: all CPT-ICD pairs are medically valid
    3. Letter check: letters contain required elements
    4. Indemnity check: total payments don't exceed total billed

    Returns:
        State update with validation_results. Sets current_phase to 'complete' on success,
        or 'cob' for recalculation on failure.
    """
    messages = []
    errors = []
    financial = state.get("financial_breakdown", {})
    medical_codes = state.get("medical_codes", {})
    preauth_letters = state.get("preauth_letters", {})
    retry_count = state.get("retry_count", 0)

    messages.append(AIMessage(content="✅ **Validator Agent**: Running quality assurance checks..."))

    validation_results = {
        "math_check": {"passed": True, "details": ""},
        "code_check": {"passed": True, "details": ""},
        "letter_check": {"passed": True, "details": ""},
        "indemnity_check": {"passed": True, "details": ""},
        "overall_passed": True,
    }

    # --- 1. Math Check ---
    math_issues = []

    for claim_name in ["aarav_surgery", "priya_pt"]:
        claim = financial.get(claim_name, {})
        total_billed = claim.get("total_billed", 0)
        primary = claim.get("primary_claim", {})
        secondary = claim.get("secondary_claim", {})
        patient_oop = claim.get("final_patient_oop", 0)

        total_insurer = primary.get("insurer_payment", 0) + secondary.get("insurer_payment", 0)
        total_accounted = total_insurer + patient_oop

        # Allow small floating-point tolerance
        if abs(total_accounted - total_billed) > 1.0:
            math_issues.append(
                f"{claim_name}: Total accounted (₹{total_accounted:,.0f}) ≠ Total billed (₹{total_billed:,.0f})"
            )

        # Verify deductibles are non-negative
        if primary.get("deductible_applied", 0) < 0:
            math_issues.append(f"{claim_name}: Primary deductible is negative")
        if secondary.get("deductible_applied", 0) < 0:
            math_issues.append(f"{claim_name}: Secondary deductible is negative")

    if math_issues:
        validation_results["math_check"] = {
            "passed": False,
            "details": "; ".join(math_issues),
        }
        validation_results["overall_passed"] = False
    else:
        validation_results["math_check"]["details"] = "All calculations verified: insurer payments + patient OOP = total billed ✓"

    # --- 2. Code Check ---
    code_issues = []

    for claim_type in ["priya_claims", "aarav_claims"]:
        claims = medical_codes.get(claim_type, [])
        for claim in claims:
            if claim.get("cpt_code") == "unknown":
                code_issues.append(f"Unknown CPT code for: {claim.get('description', 'N/A')}")
            if not claim.get("medical_necessity_valid", True):
                code_issues.append(
                    f"Medical necessity invalid: CPT {claim.get('cpt_code')} + ICD {claim.get('icd10_code')}"
                )

    if code_issues:
        validation_results["code_check"] = {
            "passed": False,
            "details": "; ".join(code_issues),
        }
        validation_results["overall_passed"] = False
    else:
        validation_results["code_check"]["details"] = "All CPT-ICD pairs validated for medical necessity ✓"

    # --- 3. Letter Check ---
    letter_issues = []
    required_elements = ["patient", "diagnosis", "procedure", "CPT", "ICD"]

    for letter_name, letter_text in preauth_letters.items():
        if not letter_text or len(letter_text) < 100:
            letter_issues.append(f"{letter_name}: Letter is too short or empty")
            continue

        letter_lower = letter_text.lower()
        for element in required_elements:
            if element.lower() not in letter_lower:
                letter_issues.append(f"{letter_name}: Missing element '{element}'")

    if letter_issues:
        validation_results["letter_check"] = {
            "passed": False,
            "details": "; ".join(letter_issues),
        }
        validation_results["overall_passed"] = False
    else:
        validation_results["letter_check"]["details"] = "All letters contain required clinical and compliance elements ✓"

    # --- 4. Indemnity Check ---
    indemnity_issues = []

    for claim_name in ["aarav_surgery", "priya_pt"]:
        claim = financial.get(claim_name, {})
        total_billed = claim.get("total_billed", 0)
        primary = claim.get("primary_claim", {})
        secondary = claim.get("secondary_claim", {})

        total_paid = primary.get("insurer_payment", 0) + secondary.get("insurer_payment", 0)
        if total_paid > total_billed + 1.0:  # Allow ₹1 tolerance
            indemnity_issues.append(
                f"{claim_name}: Total insurer payments (₹{total_paid:,.0f}) exceed total billed (₹{total_billed:,.0f})"
            )

    if indemnity_issues:
        validation_results["indemnity_check"] = {
            "passed": False,
            "details": "; ".join(indemnity_issues),
        }
        validation_results["overall_passed"] = False
    else:
        validation_results["indemnity_check"]["details"] = "Indemnity principle verified: total payments ≤ total billed ✓"

    # --- Summary ---
    all_passed = validation_results["overall_passed"]

    if all_passed:
        summary = """✅ **Validation Complete — All Checks Passed**

| Check | Status | Details |
|-------|--------|---------|
| Math Accuracy | ✅ Pass | Insurer payments + Patient OOP = Total billed |
| Medical Codes | ✅ Pass | All CPT-ICD pairs medically valid |
| Letter Completeness | ✅ Pass | All required elements present |
| Indemnity Principle | ✅ Pass | No overpayment detected |

🎉 **DuCO-Agent processing complete!** All outputs are ready."""
        next_phase = "complete"
    else:
        failed_checks = [k for k, v in validation_results.items() if k != "overall_passed" and not v.get("passed", True)]
        summary = f"""⚠️ **Validation Issues Found**

| Check | Status | Issue |
|-------|--------|-------|"""
        for check_name, check_data in validation_results.items():
            if check_name == "overall_passed":
                continue
            status = "✅ Pass" if check_data["passed"] else "❌ Fail"
            summary += f"\n| {check_name} | {status} | {check_data['details'][:80]} |"

        if retry_count < 2:
            summary += f"\n\n🔄 Routing back to COB Adjudicator for recalculation (attempt {retry_count + 1}/2)..."
            next_phase = "cob"
        else:
            summary += "\n\n⚠️ Max retries reached. Proceeding with current results despite issues."
            next_phase = "complete"

    messages.append(AIMessage(content=summary))

    return {
        "messages": messages,
        "validation_results": validation_results,
        "current_phase": next_phase,
        "retry_count": retry_count + (0 if all_passed else 1),
        "errors": errors,
    }
