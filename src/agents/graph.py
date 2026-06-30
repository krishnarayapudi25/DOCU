"""
Main LangGraph Graph Builder for DuCO-Agent.

Assembles the full agent pipeline as a LangGraph state machine:

INTAKE → CLINICAL_CODING → COB_ADJUDICATION → [HITL: Financial Review]
→ COMMUNICATIONS → [HITL: Letter Review] → VALIDATION → END
                                                            ↑
                                                            └── (Retry if validation fails)
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.agents.state import AgentState
from src.agents.intake_agent import intake_agent
from src.agents.clinical_coding_agent import clinical_coding_agent
from src.agents.cob_adjudicator import cob_adjudicator_agent
from src.agents.communications_agent import communications_agent
from src.agents.validator_agent import validator_agent


def _should_continue_after_cob(state: AgentState) -> str:
    """Route after COB adjudicator — pause for HITL financial review."""
    return "hitl_financial_gate"


def _hitl_financial_gate(state: AgentState) -> dict:
    """HITL gate for financial review — waits for user approval."""
    if state.get("hitl_approved"):
        return {
            "hitl_pending": "",
            "current_phase": "communications",
        }
    return {
        "hitl_pending": "financial_review",
        "current_phase": "hitl_financial",
    }


def _should_continue_after_financial_hitl(state: AgentState) -> str:
    """Route after financial HITL gate."""
    if state.get("hitl_approved"):
        return "communications"
    return "hitl_financial_gate"


def _hitl_letter_gate(state: AgentState) -> dict:
    """HITL gate for letter review — waits for user approval."""
    if state.get("hitl_approved"):
        return {
            "hitl_pending": "",
            "current_phase": "validation",
        }
    return {
        "hitl_pending": "letter_review",
        "current_phase": "hitl_letters",
    }


def _should_continue_after_letter_hitl(state: AgentState) -> str:
    """Route after letter HITL gate."""
    if state.get("hitl_approved"):
        return "validation"
    return "hitl_letter_gate"


def _should_continue_after_validation(state: AgentState) -> str:
    """Route after validation — either complete or retry."""
    validation = state.get("validation_results", {})
    if validation.get("overall_passed", False):
        return END
    # Retry: go back to COB adjudicator
    retry_count = state.get("retry_count", 0)
    if retry_count >= 2:
        return END  # Max retries exhausted
    return "cob_adjudicator"


def build_graph() -> StateGraph:
    """
    Build and compile the main DuCO-Agent LangGraph.

    Returns:
        Compiled LangGraph with HITL interrupt points.
    """
    # Create the graph
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("intake", intake_agent)
    graph.add_node("clinical_coding", clinical_coding_agent)
    graph.add_node("cob_adjudicator", cob_adjudicator_agent)
    graph.add_node("hitl_financial_gate", _hitl_financial_gate)
    graph.add_node("communications", communications_agent)
    graph.add_node("hitl_letter_gate", _hitl_letter_gate)
    graph.add_node("validation", validator_agent)

    # Set entry point
    graph.set_entry_point("intake")

    # Add edges
    graph.add_edge("intake", "clinical_coding")
    graph.add_edge("clinical_coding", "cob_adjudicator")
    graph.add_edge("cob_adjudicator", "hitl_financial_gate")

    # Conditional: After financial HITL gate
    graph.add_conditional_edges(
        "hitl_financial_gate",
        _should_continue_after_financial_hitl,
        {
            "communications": "communications",
            "hitl_financial_gate": "hitl_financial_gate",
        }
    )

    graph.add_edge("communications", "hitl_letter_gate")

    # Conditional: After letter HITL gate
    graph.add_conditional_edges(
        "hitl_letter_gate",
        _should_continue_after_letter_hitl,
        {
            "validation": "validation",
            "hitl_letter_gate": "hitl_letter_gate",
        }
    )

    # Conditional: After validation (retry loop or end)
    graph.add_conditional_edges(
        "validation",
        _should_continue_after_validation,
        {
            END: END,
            "cob_adjudicator": "cob_adjudicator",
        }
    )

    # Compile with memory checkpointer for HITL interrupts
    checkpointer = MemorySaver()
    compiled = graph.compile(
        checkpointer=checkpointer,
        interrupt_before=["hitl_financial_gate", "hitl_letter_gate"],
    )

    return compiled


def get_initial_state(data_dir: str = None) -> dict:
    """
    Create the initial state for the DuCO-Agent pipeline.

    Args:
        data_dir: Path to the data directory with input files.

    Returns:
        Initial AgentState dict.
    """
    import os
    from src.config import DATA_DIR

    if data_dir is None:
        data_dir = DATA_DIR

    return {
        "messages": [],
        "raw_documents": {
            "pt_invoice": os.path.join(data_dir, "priya_pt_invoice.png"),
            "mri_report": os.path.join(data_dir, "aarav_mri_report.pdf"),
            "surgeon_estimate": os.path.join(data_dir, "surgeon_estimate.jpg"),
            "user_query": os.path.join(data_dir, "user_query.txt"),
        },
        "extracted_data": {},
        "medical_codes": {},
        "cob_determination": {},
        "financial_breakdown": {},
        "preauth_letters": {},
        "preauth_letter_paths": {},
        "cost_flow_visual": "",
        "cost_flow_chart_path": "",
        "audio_briefing_path": "",
        "validation_results": {},
        "current_phase": "intake",
        "hitl_pending": "",
        "hitl_approved": False,
        "hitl_feedback": "",
        "errors": [],
        "retry_count": 0,
    }
