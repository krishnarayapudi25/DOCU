"""
Tests for COB Rules Engine.

Validates primary/secondary determination logic.
"""

import pytest
from src.cob.rules import (
    determine_primary_secondary,
    determine_aarav_cob,
    determine_priya_cob,
)


class TestPrimarySecondaryDetermination:
    """Tests for primary/secondary insurer determination."""

    def test_aarav_surgery_primary_is_plan_b(self):
        """Aarav is primary on Plan B, so Plan B should pay first."""
        result = determine_aarav_cob()
        assert result.primary_plan == "Plan B"
        assert result.primary_insurer == "insurer2"
        assert result.secondary_plan == "Plan A"
        assert result.secondary_insurer == "insurer1"

    def test_priya_pt_primary_is_plan_a(self):
        """Priya is primary on Plan A, so Plan A should pay first."""
        result = determine_priya_cob()
        assert result.primary_plan == "Plan A"
        assert result.primary_insurer == "insurer1"
        assert result.secondary_plan == "Plan B"
        assert result.secondary_insurer == "insurer2"

    def test_patient_name_in_determination(self):
        """Verify patient names are correctly set."""
        aarav = determine_aarav_cob()
        assert aarav.patient_name == "Aarav Sen"

        priya = determine_priya_cob()
        assert priya.patient_name == "Priya Sen"

    def test_reason_is_provided(self):
        """Verify that a reason string is always provided."""
        aarav = determine_aarav_cob()
        assert len(aarav.reason) > 10

        priya = determine_priya_cob()
        assert len(priya.reason) > 10

    def test_primary_policyholder_rule(self):
        """Test the core COB rule: plan where patient is primary pays first."""
        # Test with Plan A as primary
        result = determine_primary_secondary(
            patient_name="Test Patient",
            claim_description="Test Claim",
            plan_a_role="primary",
            plan_b_role="dependent",
        )
        assert result.primary_plan == "Plan A"
        assert result.secondary_plan == "Plan B"

        # Test with Plan B as primary
        result = determine_primary_secondary(
            patient_name="Test Patient",
            claim_description="Test Claim",
            plan_a_role="dependent",
            plan_b_role="primary",
        )
        assert result.primary_plan == "Plan B"
        assert result.secondary_plan == "Plan A"

    def test_both_dependent_fallback(self):
        """Test fallback when patient is dependent on both plans."""
        result = determine_primary_secondary(
            patient_name="Test Patient",
            claim_description="Test Claim",
            plan_a_role="dependent",
            plan_b_role="dependent",
        )
        # Should default to Plan A (higher sum insured)
        assert result.primary_plan == "Plan A"

    def test_member_ids_are_set(self):
        """Verify member IDs are correctly set for each determination."""
        aarav = determine_aarav_cob()
        assert aarav.primary_member_id == "INS2-PRI-001"  # Aarav primary on Plan B
        assert aarav.secondary_member_id == "INS1-DEP-002"  # Aarav dependent on Plan A

        priya = determine_priya_cob()
        assert priya.primary_member_id == "INS1-PRI-001"  # Priya primary on Plan A
        assert priya.secondary_member_id == "INS2-DEP-002"  # Priya dependent on Plan B

    def test_policy_numbers_are_set(self):
        """Verify policy numbers match expected values."""
        aarav = determine_aarav_cob()
        assert aarav.primary_policy_number == "INS2-POL-2025-4567"
        assert aarav.secondary_policy_number == "INS1-POL-2025-7890"
