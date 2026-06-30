"""
Pre-Authorization Letter Generator for DuCO-Agent.

Generates clinically compliant pre-authorization letters using Gemini LLM,
and saves them as PDF documents using ReportLab.
"""

import os
from datetime import date

from src.config import PREAUTH_LETTERS_DIR


def generate_preauth_letter_text(
    llm,
    patient_name: str,
    patient_dob: str,
    patient_id: str,
    policy_number: str,
    insurer_name: str,
    provider_name: str,
    hospital_name: str,
    procedures: list,
    diagnosis_summary: str,
    mri_findings: str,
    estimated_cost: float,
    is_primary: bool = True,
) -> str:
    """
    Generate a clinically compliant pre-authorization letter using LLM.

    Args:
        llm: LangChain LLM instance
        patient_name: Full name of the patient
        patient_dob: Date of birth
        patient_id: Insurance member ID
        policy_number: Policy number
        insurer_name: Name of the insurance company
        provider_name: Treating physician name and credentials
        hospital_name: Hospital/facility name
        procedures: List of procedure dicts with cpt_code, description, amount
        diagnosis_summary: Clinical diagnosis summary
        mri_findings: MRI or diagnostic findings
        estimated_cost: Total estimated cost in INR
        is_primary: Whether this is for the primary or secondary insurer

    Returns:
        Generated letter text.
    """
    # Build procedure table
    proc_table = ""
    for p in procedures:
        cpt = p.get("cpt_code", "N/A")
        desc = p.get("description", "N/A")
        icd = p.get("icd10_code", "N/A")
        amt = p.get("amount", 0)
        proc_table += f"  - CPT {cpt}: {desc} (ICD-10: {icd}) — ₹{amt:,.0f}\n"

    claim_type = "PRIMARY" if is_primary else "SECONDARY (Coordination of Benefits)"
    today = date.today().strftime("%d-%b-%Y")

    prompt = f"""Generate a professional, clinically compliant pre-authorization request letter for health insurance. 
The letter should be formal, detailed, and include all elements required by Indian insurance companies.

**Letter Details:**
- Date: {today}
- To: Medical Director / Pre-Authorization Department, {insurer_name}
- From: {provider_name}, {hospital_name}
- Re: Pre-Authorization Request for {patient_name}

**Patient Information:**
- Name: {patient_name}
- Date of Birth: {patient_dob}
- Member ID: {patient_id}
- Policy Number: {policy_number}
- Claim Type: {claim_type}

**Clinical Information:**
- Diagnosis: {diagnosis_summary}
- Diagnostic Findings: {mri_findings}

**Procedures Requiring Authorization:**
{proc_table}

**Estimated Total Cost:** ₹{estimated_cost:,.0f}

**Requirements for the letter:**
1. Start with a formal salutation
2. Clearly state the purpose (pre-authorization request)
3. Include patient demographics and policy details
4. Provide detailed clinical justification with medical necessity rationale
5. List all CPT codes with descriptions and corresponding ICD-10 diagnosis codes
6. Reference the supporting diagnostic evidence (MRI report, clinical examination)
7. State the estimated cost and planned admission date
8. Include a professional closing with provider credentials
9. {"Note that this is a secondary claim under Coordination of Benefits — primary claim filed with the other insurer" if not is_primary else ""}

Write the complete letter text. Be thorough and professional."""

    response = llm.invoke(prompt)
    return response.content


def _sanitize_for_reportlab(text: str) -> str:
    """
    Sanitize markdown text for ReportLab Paragraph XML.

    Converts **bold** to <b>bold</b> with proper pairing,
    strips all other markdown and unsafe XML characters.
    """
    import re

    # Step 1: Convert paired **bold** markers to <b>bold</b>
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)

    # Step 2: Remove any remaining single asterisks
    text = text.replace('*', '')

    # Step 3: Escape XML-unsafe characters (but not our <b> tags)
    # Temporarily protect our <b> and </b> tags
    text = text.replace('<b>', '%%BOPEN%%').replace('</b>', '%%BCLOSE%%')
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;').replace('>', '&gt;')
    # Restore our bold tags
    text = text.replace('%%BOPEN%%', '<b>').replace('%%BCLOSE%%', '</b>')

    # Step 4: Final safety — ensure all <b> have matching </b>
    open_count = text.count('<b>')
    close_count = text.count('</b>')
    if open_count != close_count:
        text = text.replace('<b>', '').replace('</b>', '')

    return text


def save_letter_as_pdf(letter_text: str, filename: str) -> str:
    """
    Save a pre-authorization letter as a PDF document.

    Args:
        letter_text: The letter content
        filename: PDF filename

    Returns:
        Path to the saved PDF file.
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

    output_path = os.path.join(PREAUTH_LETTERS_DIR, filename)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=25 * mm,
        leftMargin=25 * mm,
        topMargin=25 * mm,
        bottomMargin=25 * mm,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    body_style = ParagraphStyle(
        "LetterBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=6,
    )

    header_style = ParagraphStyle(
        "LetterHeader",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        spaceAfter=8,
        textColor=HexColor("#143C7C"),
    )

    # Build story (list of flowable elements)
    story = []

    # Split letter into paragraphs and format
    paragraphs = letter_text.split("\n")
    for para in paragraphs:
        para = para.strip()
        if not para:
            story.append(Spacer(1, 6))
            continue

        # Detect headers (lines that are bold/capitalized)
        if para.startswith("**") and para.endswith("**"):
            clean = para.replace("**", "")
            story.append(Paragraph(clean, header_style))
        elif para.startswith("#"):
            clean = para.lstrip("#").strip()
            story.append(Paragraph(clean, header_style))
        else:
            # Robust markdown → ReportLab XML cleanup
            clean = _sanitize_for_reportlab(para)
            story.append(Paragraph(clean, body_style))

    try:
        doc.build(story)
    except Exception:
        # Fallback: save as plain text PDF
        c = canvas.Canvas(output_path, pagesize=A4)
        page_width, page_height = A4
        y = page_height - 50
        c.setFont("Helvetica", 9)
        for line in letter_text.split("\n"):
            clean = line.replace("**", "").replace("*", "").replace("#", "").strip()
            if y < 50:
                c.showPage()
                y = page_height - 50
                c.setFont("Helvetica", 9)
            c.drawString(50, y, clean[:90])
            y -= 12
        c.save()

    return output_path
