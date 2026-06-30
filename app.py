"""
DuCO-Agent Streamlit UI.

Main entry point for the DuCO-Agent application.
Provides a chat-style interface for running the multi-agent COB pipeline
with HITL approval gates.
"""

import os
import json
import uuid
import streamlit as st

# Page config must be first Streamlit call
st.set_page_config(
    page_title="DuCO-Agent — Insurance COB System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_session_state():
    """Initialize all session state variables."""
    if "initialized" not in st.session_state:
        st.session_state.initialized = True
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.pipeline_state = None
        st.session_state.pipeline_running = False
        st.session_state.pipeline_complete = False
        st.session_state.current_phase = "ready"
        st.session_state.agent_messages = []
        st.session_state.hitl_pending = None
        st.session_state.graph = None
        st.session_state.config = None
        st.session_state.financial_breakdown = None
        st.session_state.preauth_letters = {}
        st.session_state.cost_flow_visual = ""
        st.session_state.audio_path = ""


def render_sidebar():
    """Render the sidebar with configuration and file info."""
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/health-insurance.png", width=80)
        st.title("DuCO-Agent")
        st.caption("Agentic Multi-Modal Insurance COB System")

        st.divider()

        # API Key configuration
        st.subheader("⚙️ Configuration")
        api_key = st.text_input(
            "Google API Key",
            value=os.environ.get("GOOGLE_API_KEY", ""),
            type="password",
            help="Your Google Gemini API key",
        )
        if api_key:
            os.environ["GOOGLE_API_KEY"] = api_key

        st.divider()

        # Input files status
        st.subheader("📁 Input Files")
        from src.config import DATA_DIR

        files = {
            "priya_pt_invoice.png": "Priya's PT Invoice",
            "aarav_mri_report.pdf": "Aarav's MRI Report",
            "surgeon_estimate.jpg": "Surgeon's Estimate",
            "user_query.txt": "User Query (Aarav)",
        }

        for filename, label in files.items():
            path = os.path.join(DATA_DIR, filename)
            exists = os.path.exists(path)
            icon = "✅" if exists else "❌"
            st.text(f"{icon} {label}")

        st.divider()

        # Pipeline status
        st.subheader("📊 Pipeline Status")
        phases = {
            "ready": "⬜ Ready",
            "intake": "🔄 Intake Agent",
            "coding": "🔄 Clinical Coding",
            "cob": "🔄 COB Adjudication",
            "hitl_financial": "⏸️ Financial Review",
            "communications": "🔄 Communications",
            "hitl_letters": "⏸️ Letter Review",
            "validation": "🔄 Validation",
            "complete": "✅ Complete",
        }

        current = st.session_state.current_phase
        for phase_key, phase_label in phases.items():
            if phase_key == current:
                st.markdown(f"**→ {phase_label}**")
            elif list(phases.keys()).index(phase_key) < list(phases.keys()).index(current):
                st.markdown(f"~~{phase_label}~~  ✓")
            else:
                st.text(f"  {phase_label}")

        st.divider()

        # Langfuse link
        st.subheader("🔍 Observability")
        langfuse_host = os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com")
        st.markdown(f"[Open Langfuse Dashboard]({langfuse_host})")


def run_pipeline_step(graph, config, state):
    """Run the next step of the pipeline until an interrupt or completion."""
    try:
        result = None
        for event in graph.stream(state, config, stream_mode="values"):
            result = event

        return result
    except Exception as e:
        st.error(f"Pipeline error: {str(e)}")
        return state


def render_agent_messages(messages):
    """Render agent messages in the chat area."""
    for msg in messages:
        content = msg.content if hasattr(msg, "content") else str(msg)

        # Determine icon based on content
        if "Intake Agent" in content:
            icon = "📋"
        elif "Clinical Coding" in content:
            icon = "🏥"
        elif "COB Adjudicator" in content:
            icon = "💰"
        elif "Communications Agent" in content:
            icon = "📝"
        elif "Validator Agent" in content:
            icon = "✅"
        else:
            icon = "🤖"

        with st.chat_message("assistant", avatar=icon):
            st.markdown(content)


def render_results_dashboard():
    """Render the results dashboard with all outputs."""
    st.header("📊 Results Dashboard")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "💰 Financial Breakdown",
        "📊 Cost Flow Diagram",
        "📝 Pre-Auth Letters",
        "🔊 Audio Briefing",
        "✅ Validation",
    ])

    with tab1:
        financial = st.session_state.financial_breakdown
        if financial:
            from src.outputs.financial_report import format_financial_report
            report = format_financial_report(financial)
            st.markdown(report)
        else:
            st.info("Financial breakdown will appear here after COB calculation.")

    with tab2:
        mermaid = st.session_state.cost_flow_visual
        if mermaid and mermaid != "Error generating diagram":
            st.subheader("Money Flow Diagram")
            st.code(mermaid, language="mermaid")

            chart_path = st.session_state.get("cost_flow_chart_path", "")
            if chart_path and os.path.exists(chart_path):
                st.subheader("Interactive Cost Breakdown")
                with open(chart_path, "r") as f:
                    st.components.v1.html(f.read(), height=550, scrolling=True)
        else:
            st.info("Cost flow diagram will appear here after COB calculation.")

    with tab3:
        letters = st.session_state.preauth_letters
        if letters:
            for name, text in letters.items():
                with st.expander(f"📄 {name.replace('_', ' ').title()}", expanded=False):
                    st.text(text[:3000])

                    # Download button for PDF
                    paths = st.session_state.get("preauth_letter_paths", {})
                    pdf_path = paths.get(name, "")
                    if pdf_path and os.path.exists(pdf_path):
                        with open(pdf_path, "rb") as f:
                            st.download_button(
                                f"⬇️ Download PDF",
                                data=f.read(),
                                file_name=os.path.basename(pdf_path),
                                mime="application/pdf",
                                key=f"dl_{name}",
                            )
        else:
            st.info("Pre-authorization letters will appear here after generation.")

    with tab4:
        audio_path = st.session_state.audio_path
        if audio_path and os.path.exists(audio_path):
            if audio_path.endswith(".wav") or audio_path.endswith(".mp3"):
                st.audio(audio_path)
            elif audio_path.endswith(".txt"):
                st.info("TTS was unavailable. Here's the text version:")
                with open(audio_path, "r") as f:
                    st.text(f.read())
        else:
            st.info("Audio briefing will appear here after generation.")

    with tab5:
        validation = st.session_state.get("validation_results", {})
        if validation:
            for check_name, check_data in validation.items():
                if check_name == "overall_passed":
                    continue
                passed = check_data.get("passed", True)
                icon = "✅" if passed else "❌"
                st.markdown(f"{icon} **{check_name.replace('_', ' ').title()}**: {check_data.get('details', '')}")
        else:
            st.info("Validation results will appear here after the validation step.")


def main():
    """Main Streamlit application."""
    init_session_state()
    render_sidebar()

    # Main content
    st.title("🏥 DuCO-Agent")
    st.markdown("**Dual Coverage Coordination of Benefits — Agentic AI System**")
    st.markdown("_Processing insurance claims for Aarav & Priya Sen_")

    st.divider()

    # Start button
    if not st.session_state.pipeline_running and not st.session_state.pipeline_complete:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown("""
            **Scenario**: Aarav needs ACL surgery (₹4,50,000) and Priya has PT bills (₹30,000).
            Both have dual insurance coverage. DuCO-Agent will:
            1. 📋 Ingest multi-modal documents (images, PDFs, text)
            2. 🏥 Map procedures to CPT/ICD-10 codes
            3. 💰 Calculate optimal COB payouts
            4. 📝 Generate pre-authorization letters
            5. 📊 Create cost flow visualizations
            6. 🔊 Generate patient audio briefing
            """)
        with col2:
            if st.button("🚀 Start DuCO-Agent", type="primary", use_container_width=True):
                # Check for API key
                if not os.environ.get("GOOGLE_API_KEY"):
                    st.error("Please enter your Google API Key in the sidebar first!")
                    return

                st.session_state.pipeline_running = True
                st.session_state.current_phase = "intake"

                # Build graph
                from src.agents.graph import build_graph, get_initial_state
                from src.utils.langfuse_setup import get_langfuse_config

                graph = build_graph()
                initial_state = get_initial_state()
                langfuse_config = get_langfuse_config()

                config = {
                    "configurable": {"thread_id": st.session_state.thread_id},
                    **langfuse_config,
                }

                st.session_state.graph = graph
                st.session_state.config = config
                st.session_state.pipeline_state = initial_state
                st.rerun()

    # Pipeline execution
    if st.session_state.pipeline_running:
        graph = st.session_state.graph
        config = st.session_state.config
        state = st.session_state.pipeline_state

        if graph and config:
            # Check if we're at an HITL gate
            hitl = st.session_state.hitl_pending

            if hitl == "financial_review":
                # Show messages so far
                if state and "messages" in state:
                    render_agent_messages(state["messages"])

                st.divider()
                st.subheader("⏸️ Human-in-the-Loop: Financial Review")
                st.markdown("Please review the financial breakdown above and approve or request changes.")

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✅ Approve Financial Breakdown", type="primary", use_container_width=True):
                        state["hitl_approved"] = True
                        state["hitl_pending"] = ""
                        st.session_state.hitl_pending = None
                        st.session_state.current_phase = "communications"

                        # Save financial data
                        st.session_state.financial_breakdown = state.get("financial_breakdown", {})

                        # Continue pipeline
                        result = run_pipeline_step(graph, config, state)
                        if result:
                            st.session_state.pipeline_state = result
                            new_hitl = result.get("hitl_pending", "")
                            if new_hitl:
                                st.session_state.hitl_pending = new_hitl
                                st.session_state.current_phase = result.get("current_phase", "")
                        st.rerun()

                with col2:
                    feedback = st.text_area("Feedback (optional)")
                    if st.button("🔄 Request Changes", use_container_width=True):
                        state["hitl_approved"] = False
                        state["hitl_feedback"] = feedback
                        st.info("Feedback noted. Re-running COB calculation...")

            elif hitl == "letter_review":
                if state and "messages" in state:
                    render_agent_messages(state["messages"])

                st.divider()
                st.subheader("⏸️ Human-in-the-Loop: Letter Review")
                st.markdown("Please review the pre-authorization letters and approve or request edits.")

                # Show letters
                letters = state.get("preauth_letters", {})
                for name, text in letters.items():
                    with st.expander(f"📄 {name.replace('_', ' ').title()}", expanded=False):
                        st.text(text[:2000])

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✅ Approve Letters", type="primary", use_container_width=True):
                        state["hitl_approved"] = True
                        state["hitl_pending"] = ""
                        st.session_state.hitl_pending = None
                        st.session_state.current_phase = "validation"

                        # Save outputs
                        st.session_state.preauth_letters = state.get("preauth_letters", {})
                        st.session_state.preauth_letter_paths = state.get("preauth_letter_paths", {})
                        st.session_state.cost_flow_visual = state.get("cost_flow_visual", "")
                        st.session_state.cost_flow_chart_path = state.get("cost_flow_chart_path", "")
                        st.session_state.audio_path = state.get("audio_briefing_path", "")

                        # Continue pipeline
                        result = run_pipeline_step(graph, config, state)
                        if result:
                            st.session_state.pipeline_state = result
                            st.session_state.validation_results = result.get("validation_results", {})
                            phase = result.get("current_phase", "complete")
                            st.session_state.current_phase = phase
                            if phase == "complete":
                                st.session_state.pipeline_complete = True
                                st.session_state.pipeline_running = False
                        st.rerun()

                with col2:
                    feedback = st.text_area("Letter feedback (optional)")
                    if st.button("🔄 Request Letter Edits", use_container_width=True):
                        state["hitl_approved"] = False
                        state["hitl_feedback"] = feedback
                        st.info("Feedback noted. Regenerating letters...")

            else:
                # No HITL gate — run pipeline
                with st.spinner("🤖 DuCO-Agent is processing..."):
                    result = run_pipeline_step(graph, config, state)

                if result:
                    st.session_state.pipeline_state = result
                    new_hitl = result.get("hitl_pending", "")
                    phase = result.get("current_phase", "")

                    if new_hitl:
                        st.session_state.hitl_pending = new_hitl
                        st.session_state.current_phase = phase

                        # Save intermediate financial data
                        if "financial_breakdown" in result:
                            st.session_state.financial_breakdown = result["financial_breakdown"]
                    elif phase == "complete":
                        st.session_state.pipeline_complete = True
                        st.session_state.pipeline_running = False
                        st.session_state.current_phase = "complete"
                        st.session_state.validation_results = result.get("validation_results", {})

                    st.rerun()

    # Show results when complete
    if st.session_state.pipeline_complete:
        state = st.session_state.pipeline_state
        if state and "messages" in state:
            with st.expander("📜 Agent Conversation Log", expanded=False):
                render_agent_messages(state["messages"])

        st.divider()
        render_results_dashboard()

        st.divider()
        st.success("🎉 DuCO-Agent processing complete! All outputs are ready.")


if __name__ == "__main__":
    main()
