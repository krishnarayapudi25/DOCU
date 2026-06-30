"""
Agent State Definition for DuCO-Agent.

Defines the central TypedDict that flows through the LangGraph state machine.
All agents read from and write to this shared state.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    Central state shared across all LangGraph nodes.

    Each agent reads relevant fields and returns updates.
    The `messages` field uses add_messages reducer to append (not overwrite).
    """

    # --- Conversation History ---
    messages: Annotated[list[BaseMessage], add_messages]

    # --- Input Data ---
    raw_documents: dict[str, str]
    """
    Raw file paths for input documents.
    Keys: 'pt_invoice', 'mri_report', 'surgeon_estimate', 'user_query'
    Values: Absolute file paths
    """

    # --- Intake Agent Output ---
    extracted_data: dict[str, Any]
    """
    Structured data extracted from multi-modal inputs.
    {
        'user_intent': str,
        'pt_invoice': {
            'patient_name': str, 'clinic_name': str,
            'line_items': [...], 'total': float, 'diagnosis': str
        },
        'mri_report': {
            'patient_name': str, 'findings': str,
            'impression': [...], 'icd10_codes': [...]
        },
        'surgeon_estimate': {
            'patient_name': str, 'procedures': [...],
            'total': float
        }
    }
    """

    # --- Clinical Coding Agent Output ---
    medical_codes: dict[str, Any]
    """
    Mapped CPT and ICD-10 codes.
    {
        'priya_claims': [
            {'description': str, 'cpt_code': str, 'icd10_code': str, 'amount': float}
        ],
        'aarav_claims': [
            {'description': str, 'cpt_code': str, 'icd10_code': str, 'amount': float}
        ],
        'preauth_required': {'aarav': [...], 'priya': [...]}
    }
    """

    # --- COB Adjudicator Output ---
    cob_determination: dict[str, Any]
    """
    Primary/secondary determination results.
    {
        'aarav_surgery': {'primary': 'Plan B', 'secondary': 'Plan A', 'reason': str},
        'priya_pt': {'primary': 'Plan A', 'secondary': 'Plan B', 'reason': str}
    }
    """

    financial_breakdown: dict[str, Any]
    """
    Calculated financial breakdown.
    {
        'aarav_surgery': {
            'total_billed': float,
            'primary_claim': {...},
            'secondary_claim': {...},
            'final_patient_oop': float
        },
        'priya_pt': {
            'total_billed': float,
            'primary_claim': {...},
            'secondary_claim': {...},
            'final_patient_oop': float
        },
        'family_total_oop': float,
        'optimization_notes': str
    }
    """

    # --- Communications Agent Output ---
    preauth_letters: dict[str, str]
    """
    Generated pre-authorization letters.
    Keys: 'aarav_plan_b', 'aarav_plan_a', 'priya_plan_a', 'priya_plan_b'
    Values: Letter text content
    """

    preauth_letter_paths: dict[str, str]
    """PDF file paths for generated pre-auth letters."""

    cost_flow_visual: str
    """Mermaid diagram string for cost flow visualization."""

    cost_flow_chart_path: str
    """Path to the Plotly chart HTML file."""

    audio_briefing_path: str
    """Path to the generated audio briefing MP3 file."""

    # --- Validator Agent Output ---
    validation_results: dict[str, Any]
    """
    Validation check results.
    {
        'math_check': {'passed': bool, 'details': str},
        'code_check': {'passed': bool, 'details': str},
        'letter_check': {'passed': bool, 'details': str},
        'overall_passed': bool
    }
    """

    # --- Control Flow ---
    current_phase: str
    """Current pipeline phase: 'intake', 'coding', 'cob', 'communications', 'validation', 'complete'"""

    hitl_pending: str
    """Name of the HITL gate waiting for approval: 'financial_review', 'letter_review', or ''"""

    hitl_approved: bool
    """Whether the current HITL gate has been approved."""

    hitl_feedback: str
    """User feedback from HITL interaction."""

    errors: Annotated[list[str], operator.add]
    """Error accumulator — appends errors from any agent."""

    retry_count: int
    """Number of validation retry attempts."""
