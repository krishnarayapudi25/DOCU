"""
Clinical Coding Agent for DuCO-Agent.

LangGraph node that maps extracted procedure descriptions to CPT codes
and diagnoses to ICD-10 codes, then validates medical necessity.
"""

import json

from langchain_core.messages import AIMessage

from src.agents.state import AgentState
from src.config import get_llm
from src.tools.medical_code_tools import (
    lookup_cpt_code,
    lookup_icd10_code,
    validate_medical_necessity,
)


def clinical_coding_agent(state: AgentState) -> dict:
    """
    Clinical Coding Agent Node — Maps procedures to CPT and diagnoses to ICD-10.

    Uses the medical code database tools to:
    1. Map Priya's PT procedures to CPT codes
    2. Map Aarav's surgical procedures to CPT codes (verify from estimate)
    3. Map diagnoses to ICD-10 codes
    4. Validate CPT-ICD10 medical necessity pairs
    5. Identify pre-authorization requirements

    Returns:
        State update with medical_codes and messages.
    """
    messages = []
    errors = []
    extracted = state.get("extracted_data", {})

    messages.append(AIMessage(content="🏥 **Clinical Coding Agent**: Starting CPT/ICD-10 code mapping..."))

    medical_codes = {
        "priya_claims": [],
        "aarav_claims": [],
        "preauth_required": {"aarav": [], "priya": []},
    }

    # --- Priya's PT Claims ---
    messages.append(AIMessage(content="📋 Mapping Priya's Physical Therapy procedures to CPT codes..."))

    pt_invoice = extracted.get("pt_invoice", {})
    pt_line_items = pt_invoice.get("line_items", [])
    priya_diagnosis = pt_invoice.get("diagnosis", "Chronic Lower Back Pain")

    # Look up ICD-10 for Priya's diagnosis
    priya_icd10_result = lookup_icd10_code.invoke({"diagnosis": priya_diagnosis})
    try:
        priya_icd10_data = json.loads(priya_icd10_result)
        priya_icd10 = priya_icd10_data.get("icd10_code", "M54.5")
    except (json.JSONDecodeError, KeyError):
        priya_icd10 = "M54.5"

    for item in pt_line_items:
        desc = item.get("description", "")
        amount = float(str(item.get("amount_inr", "0")).replace(",", ""))

        # Look up CPT code
        cpt_result = lookup_cpt_code.invoke({"description": desc})
        try:
            cpt_data = json.loads(cpt_result)
            cpt_code = cpt_data.get("cpt_code", "unknown")
        except (json.JSONDecodeError, KeyError):
            cpt_code = "unknown"

        # Validate medical necessity
        if cpt_code != "unknown":
            necessity_result = validate_medical_necessity.invoke({
                "cpt_code": cpt_code,
                "icd10_code": priya_icd10,
            })
            try:
                necessity_data = json.loads(necessity_result)
                is_valid = necessity_data.get("valid", True)
            except json.JSONDecodeError:
                is_valid = True
        else:
            is_valid = True

        medical_codes["priya_claims"].append({
            "description": desc,
            "cpt_code": cpt_code,
            "icd10_code": priya_icd10,
            "amount": amount,
            "medical_necessity_valid": is_valid,
        })

    messages.append(AIMessage(content=f"✅ Priya: {len(medical_codes['priya_claims'])} procedures coded (ICD-10: {priya_icd10})"))

    # --- Aarav's Surgical Claims ---
    messages.append(AIMessage(content="📋 Mapping Aarav's surgical procedures to CPT codes..."))

    surgeon_est = extracted.get("surgeon_estimate", {})
    procedures = surgeon_est.get("procedures", [])
    mri_report = extracted.get("mri_report", {})

    # Get ICD-10 codes from MRI report
    mri_icd_codes = mri_report.get("icd10_codes", [])
    aarav_icd10_codes = []

    if mri_icd_codes:
        for icd_entry in mri_icd_codes:
            if isinstance(icd_entry, dict):
                aarav_icd10_codes.append(icd_entry.get("code", ""))
            elif isinstance(icd_entry, str):
                aarav_icd10_codes.append(icd_entry)
    else:
        # Fallback: look up from MRI findings
        findings = mri_report.get("key_findings", mri_report.get("impression", []))
        for finding in findings:
            icd_result = lookup_icd10_code.invoke({"diagnosis": finding})
            try:
                icd_data = json.loads(icd_result)
                code = icd_data.get("icd10_code")
                if code:
                    aarav_icd10_codes.append(code)
            except json.JSONDecodeError:
                pass

    if not aarav_icd10_codes:
        aarav_icd10_codes = ["S83.512A", "S83.212A"]

    for proc in procedures:
        cpt_code = proc.get("cpt_code", "")
        desc = proc.get("description", "")
        amount = float(str(proc.get("amount_inr", "0")).replace(",", ""))

        # If CPT code not directly provided, look it up
        if not cpt_code:
            cpt_result = lookup_cpt_code.invoke({"description": desc})
            try:
                cpt_data = json.loads(cpt_result)
                cpt_code = cpt_data.get("cpt_code", "unknown")
            except json.JSONDecodeError:
                cpt_code = "unknown"

        # Determine best matching ICD-10
        best_icd10 = aarav_icd10_codes[0] if aarav_icd10_codes else "S83.512A"

        # Map specific CPT to best ICD-10
        if cpt_code == "29888":
            best_icd10 = "S83.512A"  # ACL tear for ACL reconstruction
        elif cpt_code == "29881":
            best_icd10 = "S83.212A"  # Meniscus tear for meniscectomy

        # Validate medical necessity
        if cpt_code != "unknown":
            necessity_result = validate_medical_necessity.invoke({
                "cpt_code": cpt_code,
                "icd10_code": best_icd10,
            })
            try:
                necessity_data = json.loads(necessity_result)
                is_valid = necessity_data.get("valid", True)
            except json.JSONDecodeError:
                is_valid = True

            # Check if pre-auth is needed
            from src.tools.medical_code_tools import CPT_DATABASE
            cpt_info = CPT_DATABASE.get(cpt_code, {})
            if cpt_info.get("requires_preauth", False):
                medical_codes["preauth_required"]["aarav"].append(cpt_code)
        else:
            is_valid = True

        medical_codes["aarav_claims"].append({
            "description": desc,
            "cpt_code": cpt_code,
            "icd10_code": best_icd10,
            "all_icd10_codes": aarav_icd10_codes,
            "amount": amount,
            "medical_necessity_valid": is_valid,
        })

    messages.append(AIMessage(content=f"✅ Aarav: {len(medical_codes['aarav_claims'])} procedures coded"))

    # Check if Priya's procedures need pre-auth (they're PT so generally no)
    for claim in medical_codes["priya_claims"]:
        from src.tools.medical_code_tools import CPT_DATABASE
        cpt_info = CPT_DATABASE.get(claim["cpt_code"], {})
        if cpt_info.get("requires_preauth", False):
            medical_codes["preauth_required"]["priya"].append(claim["cpt_code"])

    # Summary
    aarav_preauth = medical_codes["preauth_required"]["aarav"]
    priya_preauth = medical_codes["preauth_required"]["priya"]

    summary = f"""🏥 **Clinical Coding Summary**:

**Priya Sen — Physical Therapy (₹30,000)**:
| Procedure | CPT | ICD-10 | Amount | Med. Necessity |
|-----------|-----|--------|--------|---------------|"""

    for claim in medical_codes["priya_claims"]:
        summary += f"\n| {claim['description'][:30]} | {claim['cpt_code']} | {claim['icd10_code']} | ₹{claim['amount']:,.0f} | {'✅' if claim['medical_necessity_valid'] else '❌'} |"

    summary += f"""

**Aarav Sen — ACL Surgery (₹4,50,000)**:
| Procedure | CPT | ICD-10 | Amount | Med. Necessity |
|-----------|-----|--------|--------|---------------|"""

    for claim in medical_codes["aarav_claims"]:
        summary += f"\n| {claim['description'][:30]} | {claim['cpt_code']} | {claim['icd10_code']} | ₹{claim['amount']:,.0f} | {'✅' if claim['medical_necessity_valid'] else '❌'} |"

    summary += f"""

**Pre-Authorization Required**:
- Aarav: {', '.join(aarav_preauth) if aarav_preauth else 'None'}
- Priya: {', '.join(priya_preauth) if priya_preauth else 'None'}"""

    messages.append(AIMessage(content=summary))

    return {
        "messages": messages,
        "medical_codes": medical_codes,
        "current_phase": "cob",
        "errors": errors,
    }
