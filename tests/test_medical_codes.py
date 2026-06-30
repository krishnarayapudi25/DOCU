"""
Tests for Medical Code Lookup Tools.

Validates CPT/ICD-10 lookups and medical necessity validation.
"""

import json
import pytest
from src.tools.medical_code_tools import (
    lookup_cpt_code,
    lookup_icd10_code,
    validate_medical_necessity,
    get_procedure_details,
    CPT_DATABASE,
    ICD10_DATABASE,
)


class TestCPTLookup:
    """Tests for CPT code lookup."""

    def test_lookup_acl_reconstruction(self):
        """Test looking up ACL reconstruction by description."""
        result = json.loads(lookup_cpt_code.invoke({"description": "ACL Reconstruction"}))
        assert result.get("cpt_code") == "29888"

    def test_lookup_meniscectomy(self):
        """Test looking up meniscectomy."""
        result = json.loads(lookup_cpt_code.invoke({"description": "Meniscectomy"}))
        assert result.get("cpt_code") == "29881"

    def test_lookup_pt_evaluation(self):
        """Test looking up physical therapy evaluation."""
        result = json.loads(lookup_cpt_code.invoke({"description": "Physical Therapy Evaluation"}))
        assert result.get("cpt_code") == "97161"

    def test_lookup_therapeutic_exercise(self):
        """Test looking up therapeutic exercise."""
        result = json.loads(lookup_cpt_code.invoke({"description": "Therapeutic Exercise"}))
        assert result.get("cpt_code") == "97110"

    def test_lookup_ultrasound_therapy(self):
        """Test looking up ultrasound therapy."""
        result = json.loads(lookup_cpt_code.invoke({"description": "Ultrasound Therapy"}))
        assert result.get("cpt_code") == "97035"

    def test_lookup_unknown_procedure(self):
        """Test looking up a non-existent procedure."""
        result = json.loads(lookup_cpt_code.invoke({"description": "Quantum Brain Surgery"}))
        assert "error" in result


class TestICD10Lookup:
    """Tests for ICD-10 code lookup."""

    def test_lookup_acl_tear(self):
        """Test looking up ACL tear."""
        result = json.loads(lookup_icd10_code.invoke({"diagnosis": "ACL tear"}))
        assert result.get("icd10_code") == "S83.512A"

    def test_lookup_meniscus_tear(self):
        """Test looking up meniscus tear."""
        result = json.loads(lookup_icd10_code.invoke({"diagnosis": "medial meniscus tear"}))
        assert result.get("icd10_code") == "S83.212A"

    def test_lookup_chronic_back_pain(self):
        """Test looking up chronic back pain."""
        result = json.loads(lookup_icd10_code.invoke({"diagnosis": "chronic lower back pain"}))
        assert result.get("icd10_code") == "M54.5"

    def test_lookup_unknown_diagnosis(self):
        """Test looking up a non-existent diagnosis."""
        result = json.loads(lookup_icd10_code.invoke({"diagnosis": "alien abduction syndrome"}))
        assert "error" in result


class TestMedicalNecessity:
    """Tests for medical necessity validation."""

    def test_acl_recon_with_acl_tear_valid(self):
        """ACL reconstruction is valid for ACL tear."""
        result = json.loads(validate_medical_necessity.invoke({
            "cpt_code": "29888",
            "icd10_code": "S83.512A",
        }))
        assert result["valid"] is True

    def test_meniscectomy_with_meniscus_tear_valid(self):
        """Meniscectomy is valid for meniscus tear."""
        result = json.loads(validate_medical_necessity.invoke({
            "cpt_code": "29881",
            "icd10_code": "S83.212A",
        }))
        assert result["valid"] is True

    def test_pt_with_back_pain_valid(self):
        """PT evaluation is valid for back pain."""
        result = json.loads(validate_medical_necessity.invoke({
            "cpt_code": "97161",
            "icd10_code": "M54.5",
        }))
        assert result["valid"] is True

    def test_invalid_pairing(self):
        """ACL reconstruction is not valid for back pain."""
        result = json.loads(validate_medical_necessity.invoke({
            "cpt_code": "29888",
            "icd10_code": "M54.5",
        }))
        assert result["valid"] is False

    def test_surgical_codes_require_preauth(self):
        """Verify surgical CPT codes are marked as requiring pre-auth."""
        for code in ["29888", "29881"]:
            assert CPT_DATABASE[code]["requires_preauth"] is True

    def test_pt_codes_no_preauth(self):
        """Verify PT CPT codes don't require pre-auth."""
        for code in ["97161", "97110", "97035"]:
            assert CPT_DATABASE[code]["requires_preauth"] is False
