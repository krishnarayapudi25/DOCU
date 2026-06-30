"""
Tests for Agent State, Graph Structure, and Agentic Control Flow.

These tests validate:
1. State schema contains all fields for agentic routing
2. Graph compiles with router + conditional edges
3. Router makes correct dynamic routing decisions
4. Validation loop targets specific failing components
"""

import pytest
from src.agents.state import AgentState
from src.agents.graph import build_graph, get_initial_state, router_node


class TestAgentState:
    """Tests for AgentState structure."""

    def test_initial_state_has_required_keys(self):
        """Initial state should contain all keys for agentic routing."""
        state = get_initial_state()
        required_keys = [
            "messages", "raw_documents", "extracted_data",
            "medical_codes", "cob_determination", "financial_breakdown",
            "preauth_letters", "current_phase", "next_step",
            "retry_target", "retry_count", "errors",
            "hitl_pending", "hitl_approved",
        ]
        for key in required_keys:
            assert key in state, f"Missing key: {key}"

    def test_initial_state_defaults(self):
        """Initial state should start in intake phase with auto-approve."""
        state = get_initial_state()
        assert state["current_phase"] == "intake"
        assert state["hitl_approved"] is True  # Auto-approve in CLI mode
        assert state["retry_count"] == 0
        assert state["next_step"] == ""
        assert state["retry_target"] == ""

    def test_raw_documents_paths(self):
        """Initial state should have paths for all 4 input files."""
        state = get_initial_state()
        docs = state["raw_documents"]
        assert len(docs) == 4
        for key in ["pt_invoice", "mri_report", "surgeon_estimate", "user_query"]:
            assert key in docs


class TestGraphStructure:
    """Tests for LangGraph structure."""

    def test_graph_builds_successfully(self):
        """Graph should compile without errors."""
        graph = build_graph()
        assert graph is not None

    def test_graph_has_stream_api(self):
        """Compiled graph should expose stream and invoke APIs."""
        graph = build_graph()
        assert hasattr(graph, "invoke")
        assert hasattr(graph, "stream")

    def test_graph_has_router_node(self):
        """Graph should contain the router node for dynamic dispatch."""
        # Router is a plain function, verify it's importable and callable
        assert callable(router_node)


class TestRouterDecisions:
    """Tests for the agentic router's dynamic dispatch logic."""

    def test_intake_routes_to_coding(self):
        """After intake with data, router should route to coding."""
        state = {
            "current_phase": "intake",
            "extracted_data": {"pt_invoice": {}, "mri_report": {}, "surgeon_estimate": {}},
            "medical_codes": {},
            "financial_breakdown": {},
            "validation_results": {},
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "clinical_coding"

    def test_coding_routes_to_cob(self):
        """After successful coding, router should route to COB."""
        state = {
            "current_phase": "coding",
            "extracted_data": {},
            "medical_codes": {
                "aarav_claims": [{"cpt_code": "29888", "icd10_code": "S83.512A"}],
                "priya_claims": [{"cpt_code": "97161", "icd10_code": "M54.5"}],
            },
            "financial_breakdown": {},
            "validation_results": {},
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "cob_adjudicator"

    def test_coding_retries_on_unknown_codes(self):
        """Router should retry coding when CPT codes are unknown."""
        state = {
            "current_phase": "coding",
            "extracted_data": {},
            "medical_codes": {
                "aarav_claims": [{"cpt_code": "unknown", "description": "Some procedure"}],
                "priya_claims": [],
            },
            "financial_breakdown": {},
            "validation_results": {},
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "clinical_coding"
        assert result["retry_count"] == 1

    def test_cob_routes_to_comms(self):
        """After valid COB, router should route to communications."""
        state = {
            "current_phase": "cob",
            "extracted_data": {},
            "medical_codes": {},
            "financial_breakdown": {
                "aarav_surgery": {
                    "total_billed": 450000,
                    "primary_claim": {"insurer_payment": 375000},
                    "secondary_claim": {"insurer_payment": 48000},
                    "final_patient_oop": 27000,
                },
                "priya_pt": {
                    "total_billed": 30000,
                    "primary_claim": {"insurer_payment": 12000},
                    "secondary_claim": {"insurer_payment": 5600},
                    "final_patient_oop": 12400,
                },
            },
            "validation_results": {},
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "communications"

    def test_cob_retries_on_math_error(self):
        """Router should retry COB when math doesn't add up."""
        state = {
            "current_phase": "cob",
            "extracted_data": {},
            "medical_codes": {},
            "financial_breakdown": {
                "aarav_surgery": {
                    "total_billed": 450000,
                    "primary_claim": {"insurer_payment": 100000},
                    "secondary_claim": {"insurer_payment": 0},
                    "final_patient_oop": 100000,
                },
            },
            "validation_results": {},
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "cob_adjudicator"
        assert result["retry_count"] == 1

    def test_validation_pass_routes_to_end(self):
        """After validation passes, router should route to end."""
        state = {
            "current_phase": "validation",
            "extracted_data": {},
            "medical_codes": {},
            "financial_breakdown": {},
            "validation_results": {"overall_passed": True},
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "end"

    def test_validation_fail_routes_to_failing_component(self):
        """After validation fails, router routes to specific failing node."""
        state = {
            "current_phase": "validation",
            "extracted_data": {},
            "medical_codes": {},
            "financial_breakdown": {},
            "validation_results": {
                "overall_passed": False,
                "math_check": {"passed": False},
                "code_check": {"passed": True},
            },
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "cob_adjudicator"  # Math failed → re-adjudicate

    def test_validation_fail_code_routes_to_coding(self):
        """Code validation failure routes back to clinical_coding."""
        state = {
            "current_phase": "validation",
            "extracted_data": {},
            "medical_codes": {},
            "financial_breakdown": {},
            "validation_results": {
                "overall_passed": False,
                "math_check": {"passed": True},
                "code_check": {"passed": False},
            },
            "errors": [],
            "retry_count": 0,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "clinical_coding"

    def test_max_retries_routes_to_end(self):
        """After 3 retries, router should stop and route to end."""
        state = {
            "current_phase": "validation",
            "extracted_data": {},
            "medical_codes": {},
            "financial_breakdown": {},
            "validation_results": {"overall_passed": False, "math_check": {"passed": False}},
            "errors": [],
            "retry_count": 3,
            "retry_target": "",
        }
        result = router_node(state)
        assert result["next_step"] == "end"

    def test_retry_target_overrides_routing(self):
        """When retry_target is set, router dispatches directly to that node."""
        state = {
            "current_phase": "cob",
            "extracted_data": {},
            "medical_codes": {},
            "financial_breakdown": {},
            "validation_results": {},
            "errors": [],
            "retry_count": 1,
            "retry_target": "clinical_coding",
        }
        result = router_node(state)
        assert result["next_step"] == "clinical_coding"
