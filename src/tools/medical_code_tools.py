"""
Medical Code Lookup Tools for DuCO-Agent.

Provides a mock medical coding database for CPT and ICD-10 code lookups,
as well as medical necessity validation.
"""

from langchain_core.tools import tool


# --- CPT Code Database ---
CPT_DATABASE = {
    # Physical Therapy codes
    "97161": {
        "description": "Physical Therapy Evaluation - Low Complexity",
        "category": "Physical Medicine",
        "typical_cost_inr": 8000,
        "requires_preauth": False,
    },
    "97162": {
        "description": "Physical Therapy Evaluation - Moderate Complexity",
        "category": "Physical Medicine",
        "typical_cost_inr": 10000,
        "requires_preauth": False,
    },
    "97110": {
        "description": "Therapeutic Exercises - Each 15 minutes",
        "category": "Physical Medicine",
        "typical_cost_inr": 3000,
        "requires_preauth": False,
    },
    "97035": {
        "description": "Ultrasound Therapy - Each 15 minutes",
        "category": "Physical Medicine",
        "typical_cost_inr": 1500,
        "requires_preauth": False,
    },
    "97140": {
        "description": "Manual Therapy Techniques",
        "category": "Physical Medicine",
        "typical_cost_inr": 3500,
        "requires_preauth": False,
    },
    # Surgical codes - Knee
    "29888": {
        "description": "Arthroscopically Aided ACL Repair/Reconstruction",
        "category": "Orthopedic Surgery",
        "typical_cost_inr": 350000,
        "requires_preauth": True,
    },
    "29881": {
        "description": "Arthroscopy, Knee, Surgical; with Meniscectomy",
        "category": "Orthopedic Surgery",
        "typical_cost_inr": 100000,
        "requires_preauth": True,
    },
    "29880": {
        "description": "Arthroscopy, Knee, Surgical; with Meniscus Repair",
        "category": "Orthopedic Surgery",
        "typical_cost_inr": 120000,
        "requires_preauth": True,
    },
    # Diagnostic codes
    "73721": {
        "description": "MRI, Knee, without Contrast",
        "category": "Radiology",
        "typical_cost_inr": 12000,
        "requires_preauth": False,
    },
}

# --- ICD-10 Code Database ---
ICD10_DATABASE = {
    # ACL and knee injuries
    "S83.511A": {
        "description": "Sprain of anterior cruciate ligament of right knee, initial encounter",
        "category": "Injury - Knee Ligament",
    },
    "S83.512A": {
        "description": "Sprain of anterior cruciate ligament of left knee, initial encounter",
        "category": "Injury - Knee Ligament",
    },
    "S83.211A": {
        "description": "Bucket-handle tear of medial meniscus, current injury, right knee, initial encounter",
        "category": "Injury - Knee Meniscus",
    },
    "S83.212A": {
        "description": "Bucket-handle tear of medial meniscus, current injury, left knee, initial encounter",
        "category": "Injury - Knee Meniscus",
    },
    "M23.51": {
        "description": "Chronic instability of knee, right",
        "category": "Musculoskeletal - Knee",
    },
    "M23.52": {
        "description": "Chronic instability of knee, left",
        "category": "Musculoskeletal - Knee",
    },
    # Back pain
    "M54.5": {
        "description": "Low back pain",
        "category": "Musculoskeletal - Spine",
    },
    "M54.50": {
        "description": "Low back pain, unspecified",
        "category": "Musculoskeletal - Spine",
    },
    "M54.51": {
        "description": "Vertebrogenic low back pain",
        "category": "Musculoskeletal - Spine",
    },
    "M54.59": {
        "description": "Other low back pain",
        "category": "Musculoskeletal - Spine",
    },
    # MCL sprain
    "S83.411A": {
        "description": "Sprain of medial collateral ligament of right knee, initial encounter",
        "category": "Injury - Knee Ligament",
    },
    "S83.412A": {
        "description": "Sprain of medial collateral ligament of left knee, initial encounter",
        "category": "Injury - Knee Ligament",
    },
}

# --- Medical Necessity Mapping (CPT → valid ICD-10 codes) ---
MEDICAL_NECESSITY_MAP = {
    "29888": ["S83.511A", "S83.512A", "M23.51", "M23.52", "M23.611", "M23.612"],
    "29881": ["S83.211A", "S83.212A", "S83.201A", "S83.202A", "M23.311", "M23.312"],
    "29880": ["S83.211A", "S83.212A", "S83.201A", "S83.202A"],
    "97161": ["M54.5", "M54.50", "M54.51", "M54.59", "M25.561", "M25.562", "S83.511A", "S83.512A"],
    "97110": ["M54.5", "M54.50", "M54.51", "M54.59", "M25.561", "M25.562", "S83.511A", "S83.512A"],
    "97035": ["M54.5", "M54.50", "M54.51", "M54.59", "M79.1"],
}

# --- Description-to-code mapping for inference ---
PROCEDURE_TO_CPT = {
    "physical therapy evaluation": "97161",
    "pt evaluation": "97161",
    "initial assessment": "97161",
    "therapeutic exercise": "97110",
    "therapeutic exercises": "97110",
    "exercise therapy": "97110",
    "core strengthening": "97110",
    "flexibility training": "97110",
    "postural correction": "97110",
    "ultrasound therapy": "97035",
    "ultrasound": "97035",
    "deep tissue heating": "97035",
    "manual therapy": "97140",
    "acl reconstruction": "29888",
    "acl repair": "29888",
    "anterior cruciate ligament": "29888",
    "meniscectomy": "29881",
    "meniscus removal": "29881",
    "arthroscopic meniscectomy": "29881",
    "meniscal shaving": "29881",
    "meniscus repair": "29880",
    "knee mri": "73721",
}

DIAGNOSIS_TO_ICD10 = {
    "acl tear": "S83.512A",
    "acl tear left": "S83.512A",
    "acl tear right": "S83.511A",
    "anterior cruciate ligament tear": "S83.512A",
    "complete acl tear": "S83.512A",
    "meniscus tear": "S83.212A",
    "medial meniscus tear": "S83.212A",
    "bucket-handle tear": "S83.212A",
    "bucket handle tear": "S83.212A",
    "low back pain": "M54.5",
    "chronic back pain": "M54.5",
    "chronic lower back pain": "M54.5",
    "lower back pain": "M54.5",
    "lumbago": "M54.5",
    "mcl sprain": "S83.412A",
    "knee instability": "M23.52",
}


@tool
def lookup_cpt_code(description: str) -> str:
    """
    Look up a CPT code from a procedure description.

    Searches the medical coding database to find the matching CPT code
    for a given procedure description. Uses fuzzy matching on common terms.

    Args:
        description: Description of the medical procedure (e.g., 'Physical Therapy Evaluation')

    Returns:
        JSON string with CPT code details, or 'not found' message.
    """
    import json

    desc_lower = description.lower().strip()

    # Direct match in description mapping
    for key, code in PROCEDURE_TO_CPT.items():
        if key in desc_lower or desc_lower in key:
            if code in CPT_DATABASE:
                return json.dumps({
                    "cpt_code": code,
                    "matched_on": key,
                    **CPT_DATABASE[code],
                })

    # Search CPT database descriptions
    for code, data in CPT_DATABASE.items():
        if desc_lower in data["description"].lower() or data["description"].lower() in desc_lower:
            return json.dumps({
                "cpt_code": code,
                **data,
            })

    return json.dumps({"error": f"No CPT code found for: {description}"})


@tool
def lookup_icd10_code(diagnosis: str) -> str:
    """
    Look up an ICD-10 code from a diagnosis description.

    Searches the medical coding database to find the matching ICD-10 code
    for a given diagnosis or clinical finding.

    Args:
        diagnosis: Diagnosis description (e.g., 'Complete ACL tear of left knee')

    Returns:
        JSON string with ICD-10 code details, or 'not found' message.
    """
    import json

    diag_lower = diagnosis.lower().strip()

    # Direct match in diagnosis mapping
    for key, code in DIAGNOSIS_TO_ICD10.items():
        if key in diag_lower or diag_lower in key:
            if code in ICD10_DATABASE:
                return json.dumps({
                    "icd10_code": code,
                    "matched_on": key,
                    **ICD10_DATABASE[code],
                })

    # Search ICD-10 database descriptions
    for code, data in ICD10_DATABASE.items():
        if diag_lower in data["description"].lower():
            return json.dumps({
                "icd10_code": code,
                **data,
            })

    return json.dumps({"error": f"No ICD-10 code found for: {diagnosis}"})


@tool
def validate_medical_necessity(cpt_code: str, icd10_code: str) -> str:
    """
    Validate that a CPT-ICD10 code pair is medically necessary.

    Checks if the diagnosis (ICD-10) supports the procedure (CPT)
    according to medical necessity guidelines.

    Args:
        cpt_code: CPT procedure code (e.g., '29888')
        icd10_code: ICD-10 diagnosis code (e.g., 'S83.512A')

    Returns:
        JSON string with validation result.
    """
    import json

    valid_diagnoses = MEDICAL_NECESSITY_MAP.get(cpt_code, [])

    if not valid_diagnoses:
        return json.dumps({
            "valid": True,
            "cpt_code": cpt_code,
            "icd10_code": icd10_code,
            "message": "No specific medical necessity rules found — assumed valid",
        })

    is_valid = icd10_code in valid_diagnoses

    return json.dumps({
        "valid": is_valid,
        "cpt_code": cpt_code,
        "icd10_code": icd10_code,
        "valid_diagnoses_for_procedure": valid_diagnoses,
        "message": "Medical necessity validated" if is_valid else f"ICD-10 {icd10_code} is not a supported diagnosis for CPT {cpt_code}",
    })


@tool
def get_procedure_details(cpt_code: str) -> str:
    """
    Get detailed information about a CPT procedure code.

    Args:
        cpt_code: CPT procedure code (e.g., '29888')

    Returns:
        JSON string with procedure details.
    """
    import json

    if cpt_code in CPT_DATABASE:
        return json.dumps({
            "cpt_code": cpt_code,
            **CPT_DATABASE[cpt_code],
        })

    return json.dumps({"error": f"CPT code {cpt_code} not found in database"})
