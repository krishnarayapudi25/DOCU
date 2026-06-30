"""
Cost Flow Visualization for DuCO-Agent.

Generates:
1. Mermaid diagrams showing money flow
2. Plotly interactive charts for cost breakdowns
"""

import os
import json

from src.config import COST_FLOW_DIR


def generate_mermaid_diagram(financial: dict) -> str:
    """
    Generate a Mermaid diagram showing the flow of money through COB.

    Args:
        financial: Financial breakdown dict from COB adjudicator.

    Returns:
        Mermaid diagram string.
    """
    aarav = financial.get("aarav_surgery", {})
    priya = financial.get("priya_pt", {})
    family_oop = financial.get("family_total_oop", 0)

    aarav_primary = aarav.get("primary_claim", {})
    aarav_secondary = aarav.get("secondary_claim", {})
    priya_primary = priya.get("primary_claim", {})
    priya_secondary = priya.get("secondary_claim", {})

    diagram = f"""graph LR
    subgraph "Aarav's ACL Surgery (₹4,50,000)"
        A1["Total Bill<br/>₹4,50,000"] --> A2["{aarav_primary.get('payer', 'Plan B')} (Primary)<br/>Deductible: ₹{aarav_primary.get('deductible_applied', 0):,.0f}"]
        A2 --> A3["Insurer Pays<br/>₹{aarav_primary.get('insurer_payment', 0):,.0f}"]
        A2 --> A4["Patient Balance<br/>₹{aarav_primary.get('patient_responsibility', 0):,.0f}"]
        A4 --> A5["{aarav_secondary.get('payer', 'Plan A')} (Secondary)<br/>Deductible: ₹{aarav_secondary.get('deductible_applied', 0):,.0f}"]
        A5 --> A6["Insurer Pays<br/>₹{aarav_secondary.get('insurer_payment', 0):,.0f}"]
        A5 --> A7["Patient OOP<br/>₹{aarav.get('final_patient_oop', 0):,.0f}"]
    end

    subgraph "Priya's PT Sessions (₹30,000)"
        P1["Total Bill<br/>₹30,000"] --> P2["{priya_primary.get('payer', 'Plan A')} (Primary)<br/>Deductible: ₹{priya_primary.get('deductible_applied', 0):,.0f}"]
        P2 --> P3["Insurer Pays<br/>₹{priya_primary.get('insurer_payment', 0):,.0f}"]
        P2 --> P4["Patient Balance<br/>₹{priya_primary.get('patient_responsibility', 0):,.0f}"]
        P4 --> P5["{priya_secondary.get('payer', 'Plan B')} (Secondary)<br/>Deductible: ₹{priya_secondary.get('deductible_applied', 0):,.0f}"]
        P5 --> P6["Insurer Pays<br/>₹{priya_secondary.get('insurer_payment', 0):,.0f}"]
        P5 --> P7["Patient OOP<br/>₹{priya.get('final_patient_oop', 0):,.0f}"]
    end

    A7 & P7 --> TOTAL["Family Total OOP<br/>₹{family_oop:,.0f}"]

    style A3 fill:#4CAF50,color:#fff
    style A6 fill:#4CAF50,color:#fff
    style P3 fill:#4CAF50,color:#fff
    style P6 fill:#4CAF50,color:#fff
    style A7 fill:#FF5722,color:#fff
    style P7 fill:#FF5722,color:#fff
    style TOTAL fill:#FF5722,color:#fff"""

    return diagram


def generate_plotly_chart(financial: dict) -> str:
    """
    Generate an interactive Plotly chart for cost breakdown.

    Args:
        financial: Financial breakdown dict.

    Returns:
        Path to the saved HTML chart file.
    """
    try:
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots

        aarav = financial.get("aarav_surgery", {})
        priya = financial.get("priya_pt", {})

        # Create subplot with 1 row, 2 columns
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=(
                "Aarav's ACL Surgery (₹4,50,000)",
                "Priya's PT Sessions (₹30,000)"
            ),
            specs=[[{"type": "pie"}, {"type": "pie"}]],
        )

        # Aarav's breakdown
        aarav_values = [
            aarav.get("primary_claim", {}).get("insurer_payment", 0),
            aarav.get("secondary_claim", {}).get("insurer_payment", 0),
            aarav.get("primary_claim", {}).get("deductible_applied", 0) + aarav.get("secondary_claim", {}).get("deductible_applied", 0),
            aarav.get("final_patient_oop", 0) - (aarav.get("primary_claim", {}).get("deductible_applied", 0) + aarav.get("secondary_claim", {}).get("deductible_applied", 0)),
        ]
        aarav_labels = [
            f"Plan B (Primary): ₹{aarav_values[0]:,.0f}",
            f"Plan A (Secondary): ₹{aarav_values[1]:,.0f}",
            f"Deductibles: ₹{aarav_values[2]:,.0f}",
            f"Patient Coinsurance: ₹{max(0, aarav_values[3]):,.0f}",
        ]

        fig.add_trace(
            go.Pie(
                labels=aarav_labels,
                values=[max(0, v) for v in aarav_values],
                marker_colors=["#2196F3", "#4CAF50", "#FF9800", "#F44336"],
                hole=0.4,
                textinfo="percent+label",
                textposition="outside",
            ),
            row=1, col=1
        )

        # Priya's breakdown
        priya_values = [
            priya.get("primary_claim", {}).get("insurer_payment", 0),
            priya.get("secondary_claim", {}).get("insurer_payment", 0),
            priya.get("primary_claim", {}).get("deductible_applied", 0) + priya.get("secondary_claim", {}).get("deductible_applied", 0),
            max(0, priya.get("final_patient_oop", 0) - (priya.get("primary_claim", {}).get("deductible_applied", 0) + priya.get("secondary_claim", {}).get("deductible_applied", 0))),
        ]
        priya_labels = [
            f"Plan A (Primary): ₹{priya_values[0]:,.0f}",
            f"Plan B (Secondary): ₹{priya_values[1]:,.0f}",
            f"Deductibles: ₹{priya_values[2]:,.0f}",
            f"Patient Coinsurance: ₹{max(0, priya_values[3]):,.0f}",
        ]

        fig.add_trace(
            go.Pie(
                labels=priya_labels,
                values=[max(0, v) for v in priya_values],
                marker_colors=["#2196F3", "#4CAF50", "#FF9800", "#F44336"],
                hole=0.4,
                textinfo="percent+label",
                textposition="outside",
            ),
            row=1, col=2
        )

        fig.update_layout(
            title_text="DuCO-Agent: Family Insurance Cost Breakdown",
            title_font_size=18,
            showlegend=False,
            height=500,
            width=1100,
        )

        output_path = os.path.join(COST_FLOW_DIR, "cost_breakdown.html")
        fig.write_html(output_path)
        return output_path

    except Exception as e:
        return f"Error generating chart: {e}"
