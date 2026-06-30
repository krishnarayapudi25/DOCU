"""
Insurance API Client Tools for DuCO-Agent.

LangChain tools that call the mock insurance API endpoints
for eligibility checks, pre-authorization, and claim calculation.
"""

import json

import httpx
from langchain_core.tools import tool

from src.config import MOCK_API_BASE_URL


@tool
def check_eligibility(
    insurer: str,
    member_id: str,
    policy_number: str,
    cpt_codes: str = "",
) -> str:
    """
    Check member eligibility and coverage with an insurer.

    Args:
        insurer: Insurer identifier ('insurer1' or 'insurer2')
        member_id: Member ID (e.g., 'INS1-PRI-001')
        policy_number: Policy number (e.g., 'INS1-POL-2025-7890')
        cpt_codes: Comma-separated CPT codes to verify coverage for

    Returns:
        JSON string with eligibility details including coverage, deductible status, and pre-auth requirements.
    """
    try:
        response = httpx.get(
            f"{MOCK_API_BASE_URL}/api/v1/{insurer}/eligibility",
            params={
                "member_id": member_id,
                "policy_number": policy_number,
                "cpt_codes": cpt_codes,
            },
            timeout=10,
        )
        response.raise_for_status()
        return json.dumps(response.json(), indent=2, default=str)
    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}: {e.response.text}"})
    except Exception as e:
        return json.dumps({"error": f"Failed to check eligibility: {str(e)}"})


@tool
def submit_preauth(
    insurer: str,
    member_id: str,
    policy_number: str,
    patient_name: str,
    patient_dob: str,
    diagnosis_codes: str,
    procedure_codes: str,
    procedure_descriptions: str,
    estimated_cost: float,
    provider_name: str,
    clinical_justification: str,
    supporting_documents: str = "",
) -> str:
    """
    Submit a pre-authorization request to an insurer.

    Args:
        insurer: Insurer identifier ('insurer1' or 'insurer2')
        member_id: Member ID
        policy_number: Policy number
        patient_name: Full patient name
        patient_dob: Patient date of birth (YYYY-MM-DD)
        diagnosis_codes: Comma-separated ICD-10 codes
        procedure_codes: Comma-separated CPT codes
        procedure_descriptions: Comma-separated procedure descriptions
        estimated_cost: Total estimated cost in INR
        provider_name: Treating physician/hospital name
        clinical_justification: Clinical rationale for the procedures
        supporting_documents: Comma-separated document references

    Returns:
        JSON string with pre-authorization response.
    """
    try:
        payload = {
            "member_id": member_id,
            "policy_number": policy_number,
            "patient_name": patient_name,
            "patient_dob": patient_dob,
            "diagnosis_codes": [c.strip() for c in diagnosis_codes.split(",") if c.strip()],
            "procedure_codes": [c.strip() for c in procedure_codes.split(",") if c.strip()],
            "procedure_descriptions": [d.strip() for d in procedure_descriptions.split(",") if d.strip()],
            "estimated_cost": estimated_cost,
            "provider_name": provider_name,
            "clinical_justification": clinical_justification,
            "supporting_documents": [d.strip() for d in supporting_documents.split(",") if d.strip()] if supporting_documents else [],
            "is_emergency": False,
        }

        response = httpx.post(
            f"{MOCK_API_BASE_URL}/api/v1/{insurer}/pre-auth",
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        return json.dumps(response.json(), indent=2, default=str)
    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}: {e.response.text}"})
    except Exception as e:
        return json.dumps({"error": f"Failed to submit pre-auth: {str(e)}"})


@tool
def calculate_claim(
    insurer: str,
    member_id: str,
    policy_number: str,
    cpt_codes: str,
    icd10_codes: str,
    billed_amounts_json: str,
    total_billed: float,
    is_primary_claim: bool = True,
    prior_insurer_payment: float = 0.0,
    prior_patient_responsibility: float = 0.0,
) -> str:
    """
    Calculate claim payout from an insurer.

    Args:
        insurer: Insurer identifier ('insurer1' or 'insurer2')
        member_id: Member ID
        policy_number: Policy number
        cpt_codes: Comma-separated CPT codes
        icd10_codes: Comma-separated ICD-10 codes
        billed_amounts_json: JSON string mapping CPT codes to amounts, e.g. '{"29888": 350000, "29881": 100000}'
        total_billed: Total billed amount in INR
        is_primary_claim: True if this insurer is the primary payer
        prior_insurer_payment: Amount already paid by primary insurer (for secondary claims)
        prior_patient_responsibility: Patient's remaining balance after primary (for secondary claims)

    Returns:
        JSON string with detailed claim calculation breakdown.
    """
    try:
        cpt_list = [c.strip() for c in cpt_codes.split(",") if c.strip()]
        icd10_list = [c.strip() for c in icd10_codes.split(",") if c.strip()]
        billed_amounts = json.loads(billed_amounts_json)

        payload = {
            "member_id": member_id,
            "policy_number": policy_number,
            "cpt_codes": cpt_list,
            "icd10_codes": icd10_list,
            "billed_amounts": billed_amounts,
            "total_billed": total_billed,
            "is_primary_claim": is_primary_claim,
            "prior_insurer_payment": prior_insurer_payment,
            "prior_patient_responsibility": prior_patient_responsibility,
        }

        response = httpx.post(
            f"{MOCK_API_BASE_URL}/api/v1/{insurer}/claims/calculate",
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        return json.dumps(response.json(), indent=2, default=str)
    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}: {e.response.text}"})
    except Exception as e:
        return json.dumps({"error": f"Failed to calculate claim: {str(e)}"})


@tool
def get_policy_info(insurer: str, member_id: str) -> str:
    """
    Get full policy details for a member from an insurer.

    Args:
        insurer: Insurer identifier ('insurer1' or 'insurer2')
        member_id: Member ID

    Returns:
        JSON string with policy details, member info, and coverage.
    """
    try:
        response = httpx.get(
            f"{MOCK_API_BASE_URL}/api/v1/{insurer}/policy/{member_id}",
            timeout=10,
        )
        response.raise_for_status()
        return json.dumps(response.json(), indent=2, default=str)
    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}: {e.response.text}"})
    except Exception as e:
        return json.dumps({"error": f"Failed to get policy info: {str(e)}"})


@tool
def get_deductible_status(insurer: str, member_id: str) -> str:
    """
    Check deductible accumulation status for a member.

    Args:
        insurer: Insurer identifier ('insurer1' or 'insurer2')
        member_id: Member ID

    Returns:
        JSON string with current deductible used/remaining.
    """
    try:
        response = httpx.get(
            f"{MOCK_API_BASE_URL}/api/v1/{insurer}/deductible-status/{member_id}",
            timeout=10,
        )
        response.raise_for_status()
        return json.dumps(response.json(), indent=2, default=str)
    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}: {e.response.text}"})
    except Exception as e:
        return json.dumps({"error": f"Failed to get deductible status: {str(e)}"})
