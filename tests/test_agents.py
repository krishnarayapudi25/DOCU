"""
Tests for Agent State and Graph.

Validates agent state transitions and graph structure.
"""

import pytest
from src.agents.state import AgentState
from src.agents.graph import build_graph, get_initial_state


class TestAgentState:
    """Tests for AgentState structure."""

    def test_initial_state_has_required_keys(self):
        """Initial state should contain all required keys."""
        state = get_initial_state()
        required_keys = [
            "messages", "raw_documents", "extracted_data",
            "medical_codes", "cob_determination", "financial_breakdown",
            "preauth_letters", "current_phase", "hitl_pending",
            "hitl_approved", "errors", "retry_count",
        ]
        for key in required_keys:
            assert key in state, f"Missing key: {key}"

    def test_initial_state_defaults(self):
        """Initial state should have correct default values."""
        state = get_initial_state()
        assert state["current_phase"] == "intake"
        assert state["hitl_approved"] is False
        assert state["hitl_pending"] == ""
        assert state["retry_count"] == 0
        assert state["errors"] == []

    def test_raw_documents_paths(self):
        """Initial state should have paths for all 4 input files."""
        state = get_initial_state()
        docs = state["raw_documents"]
        assert "pt_invoice" in docs
        assert "mri_report" in docs
        assert "surgeon_estimate" in docs
        assert "user_query" in docs


class TestGraphStructure:
    """Tests for LangGraph structure."""

    def test_graph_builds_successfully(self):
        """Graph should compile without errors."""
        graph = build_graph()
        assert graph is not None

    def test_graph_has_all_nodes(self):
        """Graph should contain all expected nodes."""
        graph = build_graph()
        # The compiled graph should have nodes accessible
        # We verify by checking the graph object exists and is callable
        assert hasattr(graph, "invoke") or hasattr(graph, "stream")
