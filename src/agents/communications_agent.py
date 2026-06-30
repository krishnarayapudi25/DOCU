"""
Communications Agent for DuCO-Agent.

LangGraph node that generates all output artifacts:
1. Pre-authorization letters (PDF)
2. Cost flow visualizations (Mermaid + Plotly)
3. Audio briefing (TTS)
"""

import json
import os

from langchain_core.messages import AIMessage

from src.agents.state import AgentState
from src.config import get_llm, PREAUTH_LETTERS_DIR, COST_FLOW_DIR, AUDIO_BRIEFINGS_DIR
from src.outputs.preauth_letter import generate_preauth_letter_text, save_letter_as_pdf
from src.outputs.cost_flow_visual import generate_mermaid_diagram, generate_plotly_chart
from src.outputs.audio_briefing import generate_briefing_text
from src.tools.tts_tools import generate_audio_briefing


def communications_agent(state: AgentState) -> dict:
    """
    Communications Agent Node — Generates pre-auth letters, visuals, and audio.

    Returns:
        State update with letters, visuals, and audio path, plus HITL gate for letter review.
    """
    messages = []
    errors = []
    financial = state.get("financial_breakdown", {})
    medical_codes = state.get("medical_codes", {})
    cob_det = state.get("cob_determination", {})
    extracted = state.get("extracted_data", {})

    messages.append(AIMessage(content="📝 **Communications Agent**: Generating outputs..."))

    # --- 1. Generate Pre-Authorization Letters ---
    messages.append(AIMessage(content="📝 Generating pre-authorization letters..."))

    llm = get_llm()
    preauth_letters = {}
    preauth_letter_paths = {}

    # Aarav's letters (needs pre-auth for surgery)
    aarav_claims = medical_codes.get("aarav_claims", [])
    mri_report = extracted.get("mri_report", {})

    # Letter for Aarav's Primary Insurer (Plan B / Insurer2)
    aarav_primary_letter = generate_preauth_letter_text(
        llm=llm,
        patient_name="Aarav Sen",
        patient_dob="22-Aug-1993",
        patient_id="INS2-PRI-001",
        policy_number="INS2-POL-2025-4567",
        insurer_name="Insurer2 (Plan B - Corporate MediCare Essential)",
        provider_name="Dr. Rajesh Malhotra, MS (Orthopaedics)",
        hospital_name="Kokilaben Dhirubhai Ambani Hospital, Mumbai",
        procedures=aarav_claims,
        diagnosis_summary="Complete ACL tear and bucket-handle medial meniscus tear of the left knee, sustained during a sports injury (football). MRI confirmed complete discontinuity of ACL fibers and displaced meniscal fragment.",
        mri_findings=str(mri_report.get("key_findings", mri_report.get("impression", []))),
        estimated_cost=450000.0,
        is_primary=True,
    )
    preauth_letters["aarav_plan_b_primary"] = aarav_primary_letter
    pdf_path = save_letter_as_pdf(aarav_primary_letter, "aarav_preauth_plan_b_primary.pdf")
    preauth_letter_paths["aarav_plan_b_primary"] = pdf_path

    # Letter for Aarav's Secondary Insurer (Plan A / Insurer1)
    aarav_secondary_letter = generate_preauth_letter_text(
        llm=llm,
        patient_name="Aarav Sen",
        patient_dob="22-Aug-1993",
        patient_id="INS1-DEP-002",
        policy_number="INS1-POL-2025-7890",
        insurer_name="Insurer1 (Plan A - Corporate Health Shield Plus)",
        provider_name="Dr. Rajesh Malhotra, MS (Orthopaedics)",
        hospital_name="Kokilaben Dhirubhai Ambani Hospital, Mumbai",
        procedures=aarav_claims,
        diagnosis_summary="Complete ACL tear and bucket-handle medial meniscus tear of the left knee. This is a secondary claim under COB — primary claim filed with Insurer2 (Plan B).",
        mri_findings=str(mri_report.get("key_findings", mri_report.get("impression", []))),
        estimated_cost=450000.0,
        is_primary=False,
    )
    preauth_letters["aarav_plan_a_secondary"] = aarav_secondary_letter
    pdf_path = save_letter_as_pdf(aarav_secondary_letter, "aarav_preauth_plan_a_secondary.pdf")
    preauth_letter_paths["aarav_plan_a_secondary"] = pdf_path

    messages.append(AIMessage(content="✅ Aarav's pre-authorization letters generated (Primary + Secondary)"))

    # Priya's PT generally doesn't need pre-auth but generate for completeness
    priya_claims = medical_codes.get("priya_claims", [])

    priya_letter = generate_preauth_letter_text(
        llm=llm,
        patient_name="Priya Sen",
        patient_dob="15-Mar-1991",
        patient_id="INS1-PRI-001",
        policy_number="INS1-POL-2025-7890",
        insurer_name="Insurer1 (Plan A - Corporate Health Shield Plus)",
        provider_name="Dr. Anil Sharma (Orthopaedics), Mumbai Physiotherapy & Wellness Centre",
        hospital_name="Mumbai Physiotherapy & Wellness Centre",
        procedures=priya_claims,
        diagnosis_summary="Chronic lower back pain treated with physical therapy evaluation, therapeutic exercises, and ultrasound therapy.",
        mri_findings="N/A - Clinical examination by referring physician",
        estimated_cost=30000.0,
        is_primary=True,
    )
    preauth_letters["priya_plan_a_primary"] = priya_letter
    pdf_path = save_letter_as_pdf(priya_letter, "priya_claim_plan_a_primary.pdf")
    preauth_letter_paths["priya_plan_a_primary"] = pdf_path

    messages.append(AIMessage(content="✅ Priya's claim letter generated"))

    # --- 2. Generate Cost Flow Visualizations ---
    messages.append(AIMessage(content="📊 Generating cost flow visualizations..."))

    try:
        mermaid_diagram = generate_mermaid_diagram(financial)
        chart_path = generate_plotly_chart(financial)
        messages.append(AIMessage(content="✅ Cost flow diagrams generated"))
    except Exception as e:
        mermaid_diagram = "Error generating diagram"
        chart_path = ""
        errors.append(f"Visualization error: {e}")

    # --- 3. Generate Audio Briefing ---
    messages.append(AIMessage(content="🔊 Generating patient audio briefing..."))

    try:
        briefing_text = generate_briefing_text(financial, cob_det)
        audio_path = generate_audio_briefing.invoke({
            "text": briefing_text,
            "filename": "patient_briefing",
        })
        messages.append(AIMessage(content=f"✅ Audio briefing generated: {audio_path}"))
    except Exception as e:
        audio_path = ""
        errors.append(f"Audio generation error: {e}")
        # Save text fallback
        text_path = os.path.join(AUDIO_BRIEFINGS_DIR, "patient_briefing.txt")
        briefing_text = generate_briefing_text(financial, cob_det)
        with open(text_path, "w") as f:
            f.write(briefing_text)
        audio_path = text_path

    # --- Letter Preview for HITL ---
    letter_preview = f"""📝 **Pre-Authorization Letter Preview**

**Aarav Sen — Primary Insurer (Plan B):**
{aarav_primary_letter[:500]}...

**Aarav Sen — Secondary Insurer (Plan A):**
{aarav_secondary_letter[:500]}...

**Priya Sen — Primary Insurer (Plan A):**
{priya_letter[:500]}...

**⏸️ Please review the letters above. Approve to proceed, or provide feedback for modifications.**"""

    messages.append(AIMessage(content=letter_preview))

    return {
        "messages": messages,
        "preauth_letters": preauth_letters,
        "preauth_letter_paths": preauth_letter_paths,
        "cost_flow_visual": mermaid_diagram,
        "cost_flow_chart_path": chart_path,
        "audio_briefing_path": audio_path,
        "current_phase": "hitl_letters",
        "hitl_pending": "letter_review",
        "hitl_approved": False,
        "errors": errors,
    }
