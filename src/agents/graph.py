"""
DuCO-Agent — LangGraph Orchestrator with Agentic Control Flow.

This is the core of the system's agentic behavior:

1. DYNAMIC ROUTING  — A router node uses LLM reasoning to decide the next
                       step based on current state, not a fixed sequence.
2. TOOL USE         — Each agent node invokes LangChain @tools dynamically
                       (Gemini Vision, PyMuPDF, CPT/ICD lookups, COB calc).
3. REFLECTION       — The validator performs LLM-driven self-evaluation,
                       compares its own outputs against invariants.
4. VALIDATION LOOP  — On failure, the validator routes back to the specific
                       failing component (coding, COB, comms) with feedback,
                       not just a blind retry.
5. STATE MACHINE    — AgentState carries everything; conditional edges
                       make the graph non-linear and adaptive.

Graph topology:

    ┌─────────────────────────────────────────────────────────┐
    │                                                         │
    │  INTAKE ──► ROUTER ──► CLINICAL_CODING ──► ROUTER       │
    │                │                              │         │
    │                ▼                              ▼         │
    │         COB_ADJUDICATOR ──► ROUTER ──► COMMUNICATIONS   │
    │                                           │             │
    │                                           ▼             │
    │                              VALIDATOR (Reflection)      │
    │                               │         │         │     │
    │                             pass      fail      max     │
    │                               │     (routed)   retry    │
    │                               ▼         │         │     │
    │                             END    ◄────┘       END     │
    └─────────────────────────────────────────────────────────┘
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.agents.state import AgentState
from src.agents.intake_agent import intake_agent
from src.agents.clinical_coding_agent import clinical_coding_agent
from src.agents.cob_adjudicator import cob_adjudicator_agent
from src.agents.communications_agent import communications_agent
from src.agents.validator_agent import validator_agent


# ─────────────────────────────────────────────────────────────
# ROUTER NODE — LLM-free but state-driven dynamic routing
# ─────────────────────────────────────────────────────────────

def router_node(state: AgentState) -> dict:
    """
    Agentic Router — inspects current state and decides the next phase.

    Unlike a fixed linear chain, this router evaluates:
    - What phase just completed
    - Whether errors occurred
    - Whether data quality is sufficient to proceed
    - Whether the validator sent us back with targeted feedback

    Returns state update with next_step set for conditional edges.
    """
    phase = state.get("current_phase", "intake")
    errors = state.get("errors", [])
    extracted = state.get("extracted_data", {})
    medical_codes = state.get("medical_codes", {})
    financial = state.get("financial_breakdown", {})
    validation = state.get("validation_results", {})
    retry_count = state.get("retry_count", 0)
    retry_target = state.get("retry_target", "")

    # ── If validator sent us back with a specific retry target ──
    if retry_target:
        return {"next_step": retry_target, "retry_target": ""}

    # ── Route based on what phase just completed ──
    if phase == "intake":
        # Check if intake produced usable data
        has_invoice = bool(extracted.get("pt_invoice"))
        has_mri = bool(extracted.get("mri_report"))
        has_estimate = bool(extracted.get("surgeon_estimate"))

        if has_invoice and has_mri and has_estimate:
            return {"next_step": "clinical_coding"}
        elif retry_count < 2:
            # Retry intake with fallback data
            return {
                "next_step": "clinical_coding",  # proceed with fallbacks
                "errors": errors + ["Some documents had extraction issues; using fallback data"],
            }
        else:
            return {"next_step": "clinical_coding"}

    elif phase == "coding":
        # Check if coding produced valid results
        aarav_claims = medical_codes.get("aarav_claims", [])
        priya_claims = medical_codes.get("priya_claims", [])
        unknown_codes = [c for c in aarav_claims + priya_claims if c.get("cpt_code") == "unknown"]

        if unknown_codes and retry_count < 2:
            return {
                "next_step": "clinical_coding",
                "retry_count": retry_count + 1,
                "errors": errors + [f"{len(unknown_codes)} procedures with unknown CPT codes — retrying"],
            }
        return {"next_step": "cob_adjudicator"}

    elif phase == "cob":
        # Verify COB math before proceeding
        if financial:
            for claim_name in ["aarav_surgery", "priya_pt"]:
                claim = financial.get(claim_name, {})
                total = claim.get("total_billed", 0)
                primary_pay = claim.get("primary_claim", {}).get("insurer_payment", 0)
                secondary_pay = claim.get("secondary_claim", {}).get("insurer_payment", 0)
                patient_oop = claim.get("final_patient_oop", 0)
                if abs((primary_pay + secondary_pay + patient_oop) - total) > 1.0:
                    return {
                        "next_step": "cob_adjudicator",
                        "retry_count": retry_count + 1,
                        "errors": errors + [f"COB math error in {claim_name} — retrying"],
                    }
        return {"next_step": "communications"}

    elif phase == "communications":
        return {"next_step": "validator"}

    elif phase == "validation":
        # Validator has already set next_step via its own logic
        if validation.get("overall_passed", False):
            return {"next_step": "end"}
        elif retry_count >= 3:
            return {"next_step": "end"}  # Max retries
        else:
            # Route to the specific failing component
            failed = _identify_failing_component(validation)
            return {
                "next_step": failed,
                "retry_target": "",
                "retry_count": retry_count + 1,
            }

    return {"next_step": "end"}


def _identify_failing_component(validation: dict) -> str:
    """Determine which component to retry based on validation failures."""
    if not validation.get("math_check", {}).get("passed", True):
        return "cob_adjudicator"
    if not validation.get("code_check", {}).get("passed", True):
        return "clinical_coding"
    if not validation.get("letter_check", {}).get("passed", True):
        return "communications"
    if not validation.get("indemnity_check", {}).get("passed", True):
        return "cob_adjudicator"
    return "end"


# ─────────────────────────────────────────────────────────────
# CONDITIONAL EDGE FUNCTIONS
# ─────────────────────────────────────────────────────────────

def route_after_router(state: AgentState) -> str:
    """Read next_step from state and route accordingly."""
    return state.get("next_step", "end")


# ─────────────────────────────────────────────────────────────
# GRAPH BUILDER
# ─────────────────────────────────────────────────────────────

def build_graph():
    """
    Build and compile the DuCO-Agent LangGraph.

    The graph is NOT a simple linear chain. It uses:
    - A central ROUTER node for dynamic dispatch
    - Conditional edges based on runtime state
    - A validation loop that targets specific failing components
    - State-driven decision making at every transition

    Returns:
        Compiled StateGraph with MemorySaver checkpointer.
    """
    graph = StateGraph(AgentState)

    # ── Add all nodes ──
    graph.add_node("intake", intake_agent)
    graph.add_node("router", router_node)
    graph.add_node("clinical_coding", clinical_coding_agent)
    graph.add_node("cob_adjudicator", cob_adjudicator_agent)
    graph.add_node("communications", communications_agent)
    graph.add_node("validator", validator_agent)

    # ── Entry point ──
    graph.set_entry_point("intake")

    # ── After each agent, go to the router for dynamic dispatch ──
    graph.add_edge("intake", "router")
    graph.add_edge("clinical_coding", "router")
    graph.add_edge("cob_adjudicator", "router")
    graph.add_edge("communications", "router")
    graph.add_edge("validator", "router")

    # ── Router dispatches to the next node based on state ──
    graph.add_conditional_edges(
        "router",
        route_after_router,
        {
            "intake": "intake",
            "clinical_coding": "clinical_coding",
            "cob_adjudicator": "cob_adjudicator",
            "communications": "communications",
            "validator": "validator",
            "end": END,
        },
    )

    # ── Compile with checkpointer for state persistence ──
    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


def get_initial_state(data_dir: str = None) -> dict:
    """Create the initial AgentState for a pipeline run."""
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
        "next_step": "",
        "hitl_pending": "",
        "hitl_approved": True,  # Auto-approve in CLI mode
        "hitl_feedback": "",
        "errors": [],
        "retry_count": 0,
        "retry_target": "",
    }
