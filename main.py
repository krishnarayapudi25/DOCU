"""
DuCO-Agent — CLI Entry Point.

Reads input files from the data/ folder and runs the full agentic pipeline.
No UI — just the LangGraph state machine with agentic control flow.

Usage:
    python main.py                      # Use default data/ folder
    python main.py --data-dir ./data    # Specify custom folder
    python main.py --verbose            # Show full agent messages

The pipeline demonstrates:
    1. Dynamic routing (router node inspects state, decides next step)
    2. Tool use (Gemini Vision, PyMuPDF, CPT/ICD lookups)
    3. Reflection (LLM-based validation of own outputs)
    4. Validation loops (targeted retry on specific failing component)
    5. State transitions (non-linear graph with conditional edges)
"""

import argparse
import os
import sys
import uuid

from dotenv import load_dotenv

load_dotenv()


def print_header():
    print("=" * 64)
    print("  DuCO-Agent — Agentic Multi-Modal Insurance COB System")
    print("  Dual Coverage Coordination of Benefits")
    print("=" * 64)


def check_prerequisites(data_dir: str) -> bool:
    """Verify all required input files exist in the data directory."""
    required = {
        "priya_pt_invoice.png": "Priya's PT Invoice (image)",
        "aarav_mri_report.pdf": "Aarav's MRI Report (PDF)",
        "surgeon_estimate.jpg": "Surgeon's Estimate (image)",
        "user_query.txt": "User Query (text)",
    }
    print(f"\n📁 Input files from: {os.path.abspath(data_dir)}")
    all_ok = True
    for filename, label in required.items():
        path = os.path.join(data_dir, filename)
        exists = os.path.exists(path)
        size = os.path.getsize(path) if exists else 0
        icon = "✅" if exists else "❌"
        print(f"   {icon} {label}: {filename} ({size:,} bytes)" if exists else f"   {icon} {label}: MISSING")
        if not exists:
            all_ok = False
    return all_ok


def print_state_transition(event: dict, verbose: bool):
    """Print the current state transition for observability."""
    phase = event.get("current_phase", "?")
    next_step = event.get("next_step", "")
    retry = event.get("retry_count", 0)

    # Print agent messages
    messages = event.get("messages", [])
    for msg in messages:
        content = msg.content if hasattr(msg, "content") else str(msg)
        if verbose:
            print(content)
        else:
            # Print only summary lines (lines starting with emoji or bold markers)
            for line in content.split("\n"):
                line = line.strip()
                if line and (
                    line[0] in "📋🔍📄🏥💰📝✅⚠️🔄🎉⚡📊🔊⏸️❌"
                    or line.startswith("**")
                    or line.startswith("|")
                    or line.startswith("---")
                ):
                    print(f"  {line}")

    # Show routing decisions
    if next_step:
        route_icon = "🔄" if retry > 0 else "➡️"
        print(f"\n  {route_icon} Router: phase={phase} → next={next_step} (retry={retry})")


def print_final_results(state: dict):
    """Print the final results summary."""
    financial = state.get("financial_breakdown", {})
    validation = state.get("validation_results", {})
    cob_det = state.get("cob_determination", {})

    print("\n" + "=" * 64)
    print("  RESULTS")
    print("=" * 64)

    # COB Determination
    print("\n📋 COB Determination:")
    aarav = cob_det.get("aarav_surgery", {})
    priya = cob_det.get("priya_pt", {})
    print(f"   Aarav: Primary = {aarav.get('primary', '?')}, Secondary = {aarav.get('secondary', '?')}")
    print(f"   Priya: Primary = {priya.get('primary', '?')}, Secondary = {priya.get('secondary', '?')}")

    # Financial Breakdown
    print("\n💰 Financial Breakdown:")
    for name, label in [("aarav_surgery", "Aarav's Surgery"), ("priya_pt", "Priya's PT")]:
        claim = financial.get(name, {})
        total = claim.get("total_billed", 0)
        primary = claim.get("primary_claim", {})
        secondary = claim.get("secondary_claim", {})
        oop = claim.get("final_patient_oop", 0)
        print(f"\n   {label} (₹{total:,.0f}):")
        print(f"     Primary ({primary.get('payer', '?')}): "
              f"Deductible ₹{primary.get('deductible_applied', 0):,.0f} → "
              f"Insurer pays ₹{primary.get('insurer_payment', 0):,.0f}")
        print(f"     Secondary ({secondary.get('payer', '?')}): "
              f"Deductible ₹{secondary.get('deductible_applied', 0):,.0f} → "
              f"Insurer pays ₹{secondary.get('insurer_payment', 0):,.0f}")
        print(f"     Patient OOP: ₹{oop:,.0f}")

    family_oop = financial.get("family_total_oop", 0)
    aarav_ins = financial.get("aarav_surgery", {}).get("total_insurer_payment", 0)
    priya_ins = financial.get("priya_pt", {}).get("total_insurer_payment", 0)
    total_ins = aarav_ins + priya_ins
    print(f"\n   Family Total: OOP = ₹{family_oop:,.0f} | Insurance = ₹{total_ins:,.0f} | Coverage = {total_ins / 480000 * 100:.1f}%")

    # Generated Outputs
    print("\n📂 Generated Outputs:")
    for name, path in state.get("preauth_letter_paths", {}).items():
        exists = os.path.exists(path) if path else False
        print(f"   {'✅' if exists else '❌'} {name}: {path}")

    chart = state.get("cost_flow_chart_path", "")
    if chart and os.path.exists(chart):
        print(f"   ✅ Cost flow chart: {chart}")

    audio = state.get("audio_briefing_path", "")
    if audio and os.path.exists(audio):
        print(f"   ✅ Audio briefing: {audio}")

    # Validation Results
    print("\n🔍 Validation (Reflection):")
    for check_name, check_data in validation.items():
        if check_name == "overall_passed":
            continue
        passed = check_data.get("passed", True)
        detail = check_data.get("details", "")[:120]
        print(f"   {'✅' if passed else '❌'} {check_name}: {detail}")

    overall = validation.get("overall_passed", False)
    retries = state.get("retry_count", 0)
    print(f"\n   Overall: {'✅ PASSED' if overall else '❌ FAILED'} (retries used: {retries})")

    # Errors
    errs = state.get("errors", [])
    if errs:
        print(f"\n⚠️  Errors encountered ({len(errs)}):")
        for e in errs[:5]:
            print(f"   - {e}")


def main():
    parser = argparse.ArgumentParser(description="DuCO-Agent CLI — Agentic Insurance COB System")
    parser.add_argument("--data-dir", default="data", help="Path to input files folder (default: data/)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show all agent messages")
    args = parser.parse_args()

    print_header()

    # Check API key
    if not os.environ.get("GOOGLE_API_KEY"):
        print("\n❌ GOOGLE_API_KEY not set. Add it to .env or export it.")
        sys.exit(1)

    # Check input files
    if not check_prerequisites(args.data_dir):
        print("\n❌ Missing input files. Run: python -m src.generate_mock_data")
        sys.exit(1)

    # Build graph
    print("\n🔧 Building LangGraph state machine...")
    from src.agents.graph import build_graph, get_initial_state

    graph = build_graph()
    initial_state = get_initial_state(data_dir=args.data_dir)

    config = {
        "configurable": {"thread_id": str(uuid.uuid4())},
    }

    # Optionally attach Langfuse
    try:
        from src.utils.langfuse_setup import get_langfuse_config
        langfuse_config = get_langfuse_config()
        config.update(langfuse_config)
        if langfuse_config.get("callbacks"):
            print("   📊 Langfuse observability attached")
    except Exception:
        pass

    # Run pipeline
    print("\n🚀 Starting agentic pipeline...\n")
    print("-" * 64)

    final_state = None
    step_count = 0

    for event in graph.stream(initial_state, config, stream_mode="values"):
        step_count += 1
        print(f"\n{'─'*40} Step {step_count} {'─'*40}")
        print_state_transition(event, verbose=args.verbose)
        final_state = event

    print("\n" + "-" * 64)
    print(f"Pipeline completed in {step_count} steps.")

    if final_state:
        print_final_results(final_state)

    print("\n" + "=" * 64)
    print("  DuCO-Agent run complete.")
    print("=" * 64)


if __name__ == "__main__":
    main()
