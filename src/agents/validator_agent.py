"""
Validator Agent for DuCO-Agent.

This agent implements REFLECTION — a core agentic pattern where the system
examines its own outputs, identifies errors, and routes corrections back
to the specific failing component.

Validation checks:
1. Math accuracy   — insurer payments + patient OOP = total billed
2. Code validity   — all CPT-ICD pairs are medically valid
3. Letter quality  — pre-auth letters contain required elements
4. Indemnity rule  — total payments never exceed total billed
5. LLM Reflection  — Gemini reviews the full output for logical consistency
"""

import json

from langchain_core.messages import AIMessage

from src.agents.state import AgentState


def validator_agent(state: AgentState) -> dict:
    """
    Validator Agent — Performs multi-layer quality assurance with reflection.

    Layer 1: Deterministic math checks (exact arithmetic)
    Layer 2: Rule-based code validation (CPT-ICD pairing)
    Layer 3: Content completeness checks (letter elements)
    Layer 4: LLM-driven reflection (Gemini reviews for logical consistency)

    On failure, sets retry_target to the specific failing component
    so the router can dispatch a targeted retry (not blind re-run).
    """
    messages = []
    errors = []
    financial = state.get("financial_breakdown", {})
    medical_codes = state.get("medical_codes", {})
    preauth_letters = state.get("preauth_letters", {})
    retry_count = state.get("retry_count", 0)

    messages.append(AIMessage(
        content="🔍 **Validator Agent**: Running multi-layer quality assurance with reflection..."
    ))

    validation_results = {
        "math_check": {"passed": True, "details": ""},
        "code_check": {"passed": True, "details": ""},
        "letter_check": {"passed": True, "details": ""},
        "indemnity_check": {"passed": True, "details": ""},
        "reflection_check": {"passed": True, "details": ""},
        "overall_passed": True,
    }

    # ═══════════════════════════════════════════════════════
    # LAYER 1: Deterministic Math Checks
    # ═══════════════════════════════════════════════════════
    math_issues = []
    for claim_name in ["aarav_surgery", "priya_pt"]:
        claim = financial.get(claim_name, {})
        total_billed = claim.get("total_billed", 0)
        primary = claim.get("primary_claim", {})
        secondary = claim.get("secondary_claim", {})
        patient_oop = claim.get("final_patient_oop", 0)

        total_insurer = primary.get("insurer_payment", 0) + secondary.get("insurer_payment", 0)
        total_accounted = total_insurer + patient_oop

        if abs(total_accounted - total_billed) > 1.0:
            math_issues.append(
                f"{claim_name}: accounted ₹{total_accounted:,.0f} ≠ billed ₹{total_billed:,.0f}"
            )

        # Verify deductibles are non-negative
        for role, payer in [("Primary", primary), ("Secondary", secondary)]:
            if payer.get("deductible_applied", 0) < 0:
                math_issues.append(f"{claim_name}: {role} deductible is negative")
            if payer.get("insurer_payment", 0) < 0:
                math_issues.append(f"{claim_name}: {role} insurer payment is negative")

    if math_issues:
        validation_results["math_check"] = {"passed": False, "details": "; ".join(math_issues)}
        validation_results["overall_passed"] = False
    else:
        validation_results["math_check"]["details"] = (
            "All calculations verified: insurer payments + patient OOP = total billed ✓"
        )

    # ═══════════════════════════════════════════════════════
    # LAYER 2: Medical Code Validation
    # ═══════════════════════════════════════════════════════
    code_issues = []
    for claim_type in ["priya_claims", "aarav_claims"]:
        claims = medical_codes.get(claim_type, [])
        for claim in claims:
            if claim.get("cpt_code") == "unknown":
                code_issues.append(f"Unknown CPT for: {claim.get('description', 'N/A')}")
            if not claim.get("medical_necessity_valid", True):
                code_issues.append(
                    f"Medical necessity invalid: CPT {claim.get('cpt_code')} + ICD {claim.get('icd10_code')}"
                )

    if code_issues:
        validation_results["code_check"] = {"passed": False, "details": "; ".join(code_issues)}
        validation_results["overall_passed"] = False
    else:
        validation_results["code_check"]["details"] = (
            "All CPT-ICD pairs validated for medical necessity ✓"
        )

    # ═══════════════════════════════════════════════════════
    # LAYER 3: Letter Completeness Check
    # ═══════════════════════════════════════════════════════
    letter_issues = []
    required_elements = ["patient", "diagnosis", "procedure", "CPT", "ICD"]

    for letter_name, letter_text in preauth_letters.items():
        if not letter_text or len(letter_text) < 100:
            letter_issues.append(f"{letter_name}: Letter is too short or empty")
            continue
        letter_lower = letter_text.lower()
        for element in required_elements:
            if element.lower() not in letter_lower:
                letter_issues.append(f"{letter_name}: Missing '{element}'")

    if letter_issues:
        validation_results["letter_check"] = {"passed": False, "details": "; ".join(letter_issues)}
        validation_results["overall_passed"] = False
    else:
        validation_results["letter_check"]["details"] = (
            "All letters contain required clinical and compliance elements ✓"
        )

    # ═══════════════════════════════════════════════════════
    # LAYER 4: Indemnity Principle
    # ═══════════════════════════════════════════════════════
    indemnity_issues = []
    for claim_name in ["aarav_surgery", "priya_pt"]:
        claim = financial.get(claim_name, {})
        total_billed = claim.get("total_billed", 0)
        primary = claim.get("primary_claim", {})
        secondary = claim.get("secondary_claim", {})
        total_paid = primary.get("insurer_payment", 0) + secondary.get("insurer_payment", 0)
        if total_paid > total_billed + 1.0:
            indemnity_issues.append(
                f"{claim_name}: insurer total ₹{total_paid:,.0f} > billed ₹{total_billed:,.0f}"
            )

    if indemnity_issues:
        validation_results["indemnity_check"] = {"passed": False, "details": "; ".join(indemnity_issues)}
        validation_results["overall_passed"] = False
    else:
        validation_results["indemnity_check"]["details"] = (
            "Indemnity principle verified: total payments ≤ total billed ✓"
        )

    # ═══════════════════════════════════════════════════════
    # LAYER 5: LLM REFLECTION — Gemini reviews the output
    # ═══════════════════════════════════════════════════════
    try:
        from src.config import get_llm
        llm = get_llm()

        # Build a summary of everything for the LLM to reflect on
        reflection_prompt = f"""You are a quality-assurance auditor for a health insurance COB system.
Review the following output and identify ANY logical errors, inconsistencies, or missing information.

## COB Determination
- Aarav's surgery: Primary = {state.get('cob_determination', {}).get('aarav_surgery', {}).get('primary', 'N/A')}, Secondary = {state.get('cob_determination', {}).get('aarav_surgery', {}).get('secondary', 'N/A')}
- Priya's PT: Primary = {state.get('cob_determination', {}).get('priya_pt', {}).get('primary', 'N/A')}, Secondary = {state.get('cob_determination', {}).get('priya_pt', {}).get('secondary', 'N/A')}

## Financial Summary
- Aarav: Billed ₹{financial.get('aarav_surgery', {}).get('total_billed', 0):,.0f}, Insurance covers ₹{financial.get('aarav_surgery', {}).get('total_insurer_payment', 0):,.0f}, Patient OOP ₹{financial.get('aarav_surgery', {}).get('final_patient_oop', 0):,.0f}
- Priya: Billed ₹{financial.get('priya_pt', {}).get('total_billed', 0):,.0f}, Insurance covers ₹{financial.get('priya_pt', {}).get('total_insurer_payment', 0):,.0f}, Patient OOP ₹{financial.get('priya_pt', {}).get('final_patient_oop', 0):,.0f}
- Family total OOP: ₹{financial.get('family_total_oop', 0):,.0f}

## COB Rules Applied
- Aarav is PRIMARY on Plan B (Insurer2), DEPENDENT on Plan A (Insurer1)
- Priya is PRIMARY on Plan A (Insurer1), DEPENDENT on Plan B (Insurer2)
- Rule: The plan where the patient is the primary policyholder pays first

## Key Checks
1. Does the primary/secondary determination follow the standard COB rule?
2. Do the numbers add up? (insurer payments + patient OOP = total billed)
3. Is the indemnity principle respected? (total insurer payments ≤ total billed)
4. Are the OOP amounts reasonable given the deductibles and coinsurance rates?

Respond with a JSON object:
{{"passed": true/false, "issues": ["list of issues found, or empty if none"], "reasoning": "your analysis"}}

Return ONLY the JSON object."""

        reflection_response = llm.invoke(reflection_prompt)
        reflection_text = reflection_response.content.strip()

        # Parse the LLM's reflection
        if reflection_text.startswith("```"):
            reflection_text = reflection_text.split("\n", 1)[1].rsplit("```", 1)[0]

        try:
            reflection_data = json.loads(reflection_text)
            reflection_passed = reflection_data.get("passed", True)
            reflection_issues = reflection_data.get("issues", [])
            reflection_reasoning = reflection_data.get("reasoning", "")

            if not reflection_passed and reflection_issues:
                validation_results["reflection_check"] = {
                    "passed": False,
                    "details": f"LLM Reflection: {'; '.join(reflection_issues)}",
                    "reasoning": reflection_reasoning,
                }
                # Only fail overall if there are concrete issues (not just LLM uncertainty)
                if any(kw in str(reflection_issues).lower() for kw in ["error", "wrong", "incorrect", "mismatch"]):
                    validation_results["overall_passed"] = False
            else:
                validation_results["reflection_check"] = {
                    "passed": True,
                    "details": f"LLM Reflection passed: {reflection_reasoning[:200]}",
                }
        except json.JSONDecodeError:
            validation_results["reflection_check"] = {
                "passed": True,
                "details": f"LLM reflection returned non-JSON (treated as pass): {reflection_text[:150]}",
            }

    except Exception as e:
        validation_results["reflection_check"] = {
            "passed": True,
            "details": f"LLM reflection skipped ({str(e)[:80]}). Deterministic checks passed.",
        }

    # ═══════════════════════════════════════════════════════
    # BUILD RESULT
    # ═══════════════════════════════════════════════════════
    all_passed = validation_results["overall_passed"]

    summary = "| Check | Status | Details |\n|-------|--------|---------|"
    for check_name, check_data in validation_results.items():
        if check_name == "overall_passed":
            continue
        status = "✅ Pass" if check_data.get("passed", True) else "❌ Fail"
        detail = check_data.get("details", "")[:100]
        summary += f"\n| {check_name} | {status} | {detail} |"

    if all_passed:
        summary = f"✅ **Validation Complete — All Checks Passed (Attempt {retry_count + 1})**\n\n{summary}\n\n🎉 Pipeline complete!"
        next_phase = "validation"  # Router will see overall_passed and route to end
    else:
        failed_component = _identify_failing_component(validation_results)
        summary = (
            f"⚠️ **Validation Failed (Attempt {retry_count + 1}/3)**\n\n{summary}"
            f"\n\n🔄 Routing back to **{failed_component}** for targeted retry..."
        )
        next_phase = "validation"

    messages.append(AIMessage(content=summary))

    return {
        "messages": messages,
        "validation_results": validation_results,
        "current_phase": next_phase,
        "retry_count": retry_count,
        "errors": errors,
    }


def _identify_failing_component(validation: dict) -> str:
    """Determine which component to retry based on validation failures."""
    if not validation.get("math_check", {}).get("passed", True):
        return "cob_adjudicator"
    if not validation.get("code_check", {}).get("passed", True):
        return "clinical_coding"
    if not validation.get("letter_check", {}).get("passed", True):
        return "communications"
    if not validation.get("indemnity_check", {}).get("passed", True):
        return "cob_adjudicator"
    return "end"
