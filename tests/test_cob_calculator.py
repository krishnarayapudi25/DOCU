"""
Tests for COB Calculator.

Validates mathematical accuracy of:
- Deductible application
- Coinsurance calculations
- OOP maximum enforcement
- Primary → Secondary claim flow
- Indemnity principle
"""

import pytest
from src.cob.calculator import (
    calculate_primary_claim,
    calculate_secondary_claim,
    calculate_cob,
    calculate_aarav_surgery,
    calculate_priya_pt,
)


class TestPrimaryClaim:
    """Tests for primary claim calculation."""

    def test_basic_primary_claim(self):
        """Test basic primary claim with deductible and coinsurance."""
        result = calculate_primary_claim(
            total_billed=100000,
            deductible=10000,
            coinsurance_insurer_pct=80.0,
            oop_maximum=50000,
        )
        assert result.deductible_applied == 10000
        assert result.eligible_after_deductible == 90000
        assert result.insurer_payment == 72000  # 90000 * 0.8
        assert result.patient_coinsurance == 18000  # 90000 * 0.2
        assert result.patient_responsibility == 28000  # 10000 + 18000

    def test_deductible_exceeds_billed(self):
        """Test when deductible is larger than billed amount."""
        result = calculate_primary_claim(
            total_billed=5000,
            deductible=10000,
            coinsurance_insurer_pct=80.0,
            oop_maximum=50000,
        )
        assert result.deductible_applied == 5000  # Capped at billed amount
        assert result.eligible_after_deductible == 0
        assert result.insurer_payment == 0
        assert result.patient_responsibility == 5000

    def test_oop_maximum_cap(self):
        """Test OOP maximum enforcement."""
        result = calculate_primary_claim(
            total_billed=1000000,
            deductible=15000,
            coinsurance_insurer_pct=70.0,
            oop_maximum=75000,
        )
        # Patient responsibility should be capped at OOP max
        assert result.patient_responsibility == 75000
        assert result.oop_cap_reached is True
        assert result.insurer_payment == 1000000 - 75000

    def test_zero_deductible(self):
        """Test with zero deductible."""
        result = calculate_primary_claim(
            total_billed=50000,
            deductible=0,
            coinsurance_insurer_pct=80.0,
            oop_maximum=100000,
        )
        assert result.deductible_applied == 0
        assert result.eligible_after_deductible == 50000
        assert result.insurer_payment == 40000
        assert result.patient_responsibility == 10000


class TestSecondaryClaim:
    """Tests for secondary claim calculation."""

    def test_basic_secondary_claim(self):
        """Test secondary claim processes primary's patient responsibility."""
        result = calculate_secondary_claim(
            total_billed=100000,
            primary_patient_responsibility=28000,
            deductible=15000,
            coinsurance_insurer_pct=80.0,
            oop_maximum=100000,
        )
        assert result.amount_to_process == 28000
        assert result.deductible_applied == 15000
        assert result.eligible_after_deductible == 13000
        assert result.insurer_payment == 10400  # 13000 * 0.8
        assert result.patient_responsibility == 17600  # 15000 + 2600

    def test_secondary_with_no_remaining_deductible(self):
        """Test secondary when deductible already met."""
        result = calculate_secondary_claim(
            total_billed=100000,
            primary_patient_responsibility=28000,
            deductible=0,
            coinsurance_insurer_pct=80.0,
            oop_maximum=100000,
        )
        assert result.deductible_applied == 0
        assert result.insurer_payment == 22400  # 28000 * 0.8


class TestCOBCalculation:
    """Tests for full COB calculation."""

    def test_aarav_surgery_calculation(self):
        """Test Aarav's ACL surgery COB calculation."""
        result = calculate_aarav_surgery()

        assert result.patient_name == "Aarav Sen"
        assert result.total_billed == 450000

        # Primary: Plan B (70/30, ₹10k deductible)
        assert result.primary_claim.payer == "Plan B"
        assert result.primary_claim.deductible_applied == 10000
        assert result.primary_claim.eligible_after_deductible == 440000
        assert result.primary_claim.coinsurance_rate == 70.0

        # Primary insurer payment
        # OOP cap (₹75,000) kicks in because raw patient resp (₹1,42,000) > OOP max
        # So insurer pays: total_billed - oop_max = 450000 - 75000 = 375000
        raw_patient = 10000 + (440000 * 0.30)  # ₹1,42,000
        oop_max_plan_b = 75000
        assert raw_patient > oop_max_plan_b  # Confirms OOP cap triggers
        expected_primary_payment = 450000 - oop_max_plan_b  # ₹3,75,000
        assert result.primary_claim.insurer_payment == expected_primary_payment

        # Primary patient responsibility (check OOP cap)
        primary_patient = 10000 + (440000 * 0.30)  # ₹10,000 + ₹1,32,000 = ₹1,42,000
        # But Plan B OOP max is ₹75,000
        if primary_patient > 75000:
            assert result.primary_claim.patient_responsibility == 75000
            assert result.primary_claim.oop_cap_reached is True
        else:
            assert result.primary_claim.patient_responsibility == primary_patient

        # Final OOP should be positive and less than total billed
        assert result.final_patient_oop > 0
        assert result.final_patient_oop < result.total_billed

        # Indemnity: total insurer payments + patient OOP ≈ total billed
        total_accounted = result.total_insurer_payment + result.final_patient_oop
        assert abs(total_accounted - result.total_billed) <= 1.0

    def test_priya_pt_calculation(self):
        """Test Priya's PT COB calculation."""
        result = calculate_priya_pt()

        assert result.patient_name == "Priya Sen"
        assert result.total_billed == 30000

        # Primary: Plan A (80/20, ₹15k deductible)
        assert result.primary_claim.payer == "Plan A"
        assert result.primary_claim.deductible_applied == 15000
        assert result.primary_claim.eligible_after_deductible == 15000

        # Primary payment: 15000 * 0.80 = 12000
        assert result.primary_claim.insurer_payment == 12000.0

        # Primary patient responsibility: 15000 + 3000 = 18000
        assert result.primary_claim.patient_responsibility == 18000.0

        # Secondary: Plan B (70/30, ₹10k deductible)
        assert result.secondary_claim.payer == "Plan B"
        assert result.secondary_claim.amount_to_process == 18000.0
        assert result.secondary_claim.deductible_applied == 10000.0

        # Secondary eligible: 18000 - 10000 = 8000
        assert result.secondary_claim.eligible_after_deductible == 8000.0

        # Secondary payment: 8000 * 0.70 = 5600
        assert result.secondary_claim.insurer_payment == 5600.0

        # Final patient OOP: 10000 + 2400 = 12400
        assert result.final_patient_oop == 12400.0

    def test_family_total_oop(self):
        """Test combined family out-of-pocket."""
        aarav = calculate_aarav_surgery()
        priya = calculate_priya_pt()

        family_oop = aarav.final_patient_oop + priya.final_patient_oop
        assert family_oop > 0
        assert family_oop < 480000  # Less than total billed (4.5L + 30K)

    def test_indemnity_principle(self):
        """Test that total payments never exceed total billed."""
        for calc_fn in [calculate_aarav_surgery, calculate_priya_pt]:
            result = calc_fn()
            total = result.total_insurer_payment + result.final_patient_oop
            assert total <= result.total_billed + 1.0  # Allow ₹1 tolerance

    def test_cob_savings_positive(self):
        """Test that COB always saves money vs. single plan."""
        for calc_fn in [calculate_aarav_surgery, calculate_priya_pt]:
            result = calc_fn()
            assert result.savings_from_cob >= 0
