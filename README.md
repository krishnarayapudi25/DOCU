# DuCO-Agent: Agentic Multi-Modal Insurance COB System

## Overview

**DuCO-Agent** is an AI-powered, multi-agent system that automates **Coordination of Benefits (COB)** for dual-coverage health insurance scenarios in India. Built with **LangGraph** for agentic orchestration, **Google Gemini** for multi-modal reasoning (vision + text + TTS), and **Langfuse** for observability.

## Scenario

Priya and Aarav Sen have dual health insurance coverage:
- **Plan A (Insurer1)**: Priya is Primary; Aarav is Dependent
- **Plan B (Insurer2)**: Aarav is Primary; Priya is Dependent

The system processes:
- Aarav's upcoming ACL reconstruction surgery (₹4,50,000)
- Priya's physical therapy bills (₹30,000)

## Architecture

```
Multi-Modal Inputs → Intake Agent → Clinical Coding Agent → COB Adjudicator → Communications Agent → Validator
                                                                  ↑                                       |
                                                                  └───── Validation Loop ─────────────────┘
```

### Agents
| Agent | Role |
|---|---|
| **Intake Agent** | Ingests images (Gemini Vision), PDFs (PyMuPDF), and text files |
| **Clinical Coding Agent** | Maps procedures to CPT codes, diagnoses to ICD-10 codes |
| **COB Adjudicator** | Determines primary/secondary, calculates payouts via mock APIs |
| **Communications Agent** | Generates pre-auth letters (PDF), cost visuals, audio briefing |
| **Validator Agent** | Reflection loop — cross-checks math, compliance, and completeness |

### HITL (Human-in-the-Loop)
The system pauses for user approval at:
1. **Financial Review** — After COB calculation, before generating letters
2. **Letter Review** — After generating pre-auth letters, before finalizing

## Tech Stack

- **Python 3.11+** | **LangChain + LangGraph** | **Google Gemini**
- **Streamlit** (UI) | **FastAPI** (Mock APIs) | **Langfuse** (Observability)
- **PyMuPDF** (PDF) | **ReportLab** (PDF Generation) | **Plotly** (Charts)

## Setup

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/duco-agent-ai-assessment.git
cd duco-agent-ai-assessment

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 5. Start Mock API Server (in a separate terminal)
source venv/bin/activate
python -m uvicorn src.mock_apis.server:app --port 8100

# 6. Run the Streamlit App
streamlit run app.py
```

## Project Structure

```
├── app.py                    # Streamlit UI
├── src/
│   ├── agents/               # LangGraph agents
│   ├── tools/                # LangChain tools
│   ├── mock_apis/            # FastAPI mock insurance APIs
│   ├── cob/                  # COB business logic
│   ├── outputs/              # Output generators
│   └── utils/                # Shared utilities
├── data/                     # Mock input files
├── tests/                    # Unit tests
└── generated_outputs/        # Runtime outputs
```

## Testing

```bash
source venv/bin/activate
python -m pytest tests/ -v
```

## License

Private — Assessment Project
