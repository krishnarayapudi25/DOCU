"""
Agent State for DuCO-Agent.

The AgentState TypedDict is the single source of truth passed between
all nodes in the LangGraph. Every agent reads from and writes to this
shared state, enabling:

- Tool results to flow between agents
- The router to make dynamic decisions based on accumulated data
- The validator to identify failures and set retry targets
- State-driven conditional routing (not hardcoded sequences)
"""

from typing import Annotated, Any, Sequence
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    Shared state for the DuCO-Agent pipeline.

    Every field serves a specific agentic purpose:
    - messages: Conversation log (append-only via add_messages reducer)
    - current_phase: What phase just completed (intake, coding, cob, etc.)
    - next_step: Where the router should dispatch next (dynamic routing)
    - retry_target: Specific component to retry on validation failure
    - retry_count: How many retries have occurred (prevents infinite loops)
    - validation_results: Per-check pass/fail with details for reflection
    """

    # ── Conversation History ──
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # ── Input Documents ──
    raw_documents: dict[str, str]       # {name: filepath}

    # ── Extracted Data (from Intake Agent's tool use) ──
    extracted_data: dict[str, Any]       # Vision/PDF extraction results

    # ── Medical Codes (from Clinical Coding Agent's tool use) ──
    medical_codes: dict[str, Any]        # CPT/ICD-10 mappings

    # ── COB Results (from COB Adjudicator) ──
    cob_determination: dict[str, Any]    # Primary/secondary determination
    financial_breakdown: dict[str, Any]  # Full payout calculations

    # ── Generated Outputs ──
    preauth_letters: dict[str, str]      # {name: letter_text}
    preauth_letter_paths: dict[str, str] # {name: pdf_path}
    cost_flow_visual: str                # Mermaid diagram
    cost_flow_chart_path: str            # Plotly HTML path
    audio_briefing_path: str             # TTS audio path

    # ── Validation & Reflection ──
    validation_results: dict[str, Any]   # Per-check results from validator

    # ── Agentic Control Flow ──
    current_phase: str                   # Phase that just completed
    next_step: str                       # Router's dispatch decision
    retry_target: str                    # Specific component to retry
    retry_count: int                     # Retry counter (max 3)

    # ── HITL (auto-approved in CLI mode) ──
    hitl_pending: str
    hitl_approved: bool
    hitl_feedback: str

    # ── Error Tracking ──
    errors: list[str]
