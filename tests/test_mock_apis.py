"""
Tests for Mock Insurance APIs.

Validates API endpoint responses and policy data correctness.
"""

import pytest
from fastapi.testclient import TestClient
from src.mock_apis.server import app


client = TestClient(app)


class TestHealthCheck:
    """Tests for health check endpoint."""

    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestEligibility:
    """Tests for eligibility endpoint."""

    def test_priya_eligibility_insurer1(self):
        """Priya should be eligible as primary on Plan A."""
        response = client.get(
            "/api/v1/insurer1/eligibility",
            params={
                "member_id": "INS1-PRI-001",
                "policy_number": "INS1-POL-2025-7890",
                "cpt_codes": "97161,97110",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["eligible"] is True
        assert data["member_role"] == "primary"
        assert data["insurer_name"] == "Insurer1"

    def test_aarav_eligibility_insurer2(self):
        """Aarav should be eligible as primary on Plan B."""
        response = client.get(
            "/api/v1/insurer2/eligibility",
            params={
                "member_id": "INS2-PRI-001",
                "policy_number": "INS2-POL-2025-4567",
                "cpt_codes": "29888,29881",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["eligible"] is True
        assert data["member_role"] == "primary"

    def test_preauth_required_for_surgical_codes(self):
        """Surgical CPT codes should require pre-authorization."""
        response = client.get(
            "/api/v1/insurer2/eligibility",
            params={
                "member_id": "INS2-PRI-001",
                "policy_number": "INS2-POL-2025-4567",
                "cpt_codes": "29888,29881",
            },
        )
        data = response.json()
        assert data["preauth_required"]["29888"] is True
        assert data["preauth_required"]["29881"] is True

    def test_invalid_insurer(self):
        """Invalid insurer should return 404."""
        response = client.get(
            "/api/v1/insurer99/eligibility",
            params={
                "member_id": "INS1-PRI-001",
                "policy_number": "INS1-POL-2025-7890",
            },
        )
        assert response.status_code == 404

    def test_invalid_member(self):
        """Invalid member ID should return 404."""
        response = client.get(
            "/api/v1/insurer1/eligibility",
            params={
                "member_id": "INVALID-ID",
                "policy_number": "INS1-POL-2025-7890",
            },
        )
        assert response.status_code == 404


class TestPreAuth:
    """Tests for pre-authorization endpoint."""

    def test_submit_preauth_approval(self):
        """Valid pre-auth request should be approved."""
        response = client.post(
            "/api/v1/insurer2/pre-auth",
            json={
                "member_id": "INS2-PRI-001",
                "policy_number": "INS2-POL-2025-4567",
                "patient_name": "Aarav Sen",
                "patient_dob": "1993-08-22",
                "diagnosis_codes": ["S83.512A", "S83.212A"],
                "procedure_codes": ["29888", "29881"],
                "procedure_descriptions": ["ACL Reconstruction", "Meniscectomy"],
                "estimated_cost": 450000,
                "provider_name": "Dr. Rajesh Malhotra",
                "clinical_justification": "Complete ACL tear confirmed by MRI. Patient has knee instability and requires surgical reconstruction for return to normal function.",
                "supporting_documents": ["MRI Report"],
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "approved"
        assert "29888" in data["approved_procedures"]
        assert "29881" in data["approved_procedures"]
        assert data["approved_amount"] == 450000


class TestClaimCalculation:
    """Tests for claim calculation endpoint."""

    def test_primary_claim_calculation(self):
        """Test primary claim calculation for Aarav's surgery."""
        response = client.post(
            "/api/v1/insurer2/claims/calculate",
            json={
                "member_id": "INS2-PRI-001",
                "policy_number": "INS2-POL-2025-4567",
                "cpt_codes": ["29888", "29881"],
                "icd10_codes": ["S83.512A", "S83.212A"],
                "billed_amounts": {"29888": 350000, "29881": 100000},
                "total_billed": 450000,
                "is_primary_claim": True,
                "prior_insurer_payment": 0,
                "prior_patient_responsibility": 0,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "approved"
        assert data["is_primary"] is True
        assert data["total_billed"] == 450000
        assert data["deductible_applied"] == 10000  # Plan B deductible
        assert data["insurer_payment"] > 0
        assert data["patient_responsibility"] > 0


class TestPolicyDetails:
    """Tests for policy details endpoint."""

    def test_get_plan_a_policy(self):
        """Test retrieving Plan A policy details."""
        response = client.get("/api/v1/insurer1/policy/INS1-PRI-001")
        assert response.status_code == 200
        data = response.json()
        assert data["policy"]["insurer_name"] == "Insurer1"
        assert data["coverage"]["sum_insured"] == 1000000

    def test_get_plan_b_policy(self):
        """Test retrieving Plan B policy details."""
        response = client.get("/api/v1/insurer2/policy/INS2-PRI-001")
        assert response.status_code == 200
        data = response.json()
        assert data["policy"]["insurer_name"] == "Insurer2"
        assert data["coverage"]["sum_insured"] == 500000


class TestDeductibleStatus:
    """Tests for deductible status endpoint."""

    def test_priya_deductible_insurer1(self):
        """Priya's deductible should be ₹15,000 on Plan A."""
        response = client.get("/api/v1/insurer1/deductible-status/INS1-PRI-001")
        assert response.status_code == 200
        data = response.json()
        assert data["annual_deductible"] == 15000
        assert data["amount_remaining"] == 15000
        assert data["amount_used"] == 0

    def test_aarav_deductible_insurer2(self):
        """Aarav's deductible should be ₹10,000 on Plan B."""
        response = client.get("/api/v1/insurer2/deductible-status/INS2-PRI-001")
        assert response.status_code == 200
        data = response.json()
        assert data["annual_deductible"] == 10000
        assert data["amount_remaining"] == 10000
