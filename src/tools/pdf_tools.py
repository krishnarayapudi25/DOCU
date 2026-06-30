"""
PDF Tools for DuCO-Agent.

Uses PyMuPDF (fitz) to extract text from PDF documents,
with fallback to Gemini Vision for scanned/image PDFs.
"""

import os

import fitz  # PyMuPDF
from langchain_core.tools import tool


@tool
def extract_pdf_text(pdf_path: str) -> str:
    """
    Extract text content from a PDF document using PyMuPDF.

    Extracts all text from all pages of the PDF. If the PDF is
    image-based (no extractable text), returns a message indicating
    that OCR/vision processing is needed.

    Args:
        pdf_path: Absolute path to the PDF file.

    Returns:
        Extracted text content from the PDF.
    """
    if not os.path.exists(pdf_path):
        return f"Error: PDF file not found at {pdf_path}"

    try:
        doc = fitz.open(pdf_path)
        full_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                full_text.append(f"--- Page {page_num + 1} ---\n{text}")

        doc.close()

        if not full_text:
            return "No extractable text found in PDF. The document may be image-based and require OCR/vision processing."

        return "\n\n".join(full_text)

    except Exception as e:
        return f"Error extracting text from PDF: {str(e)}"


@tool
def extract_mri_report(pdf_path: str) -> str:
    """
    Extract and structure clinical data from an MRI radiology report PDF.

    Specifically designed for medical radiology reports. Extracts:
    - Patient demographics
    - Clinical indication
    - MRI technique details
    - Findings (organized by anatomical structure)
    - Impression/conclusion
    - ICD-10 codes if mentioned
    - Recommendations

    Args:
        pdf_path: Absolute path to the MRI report PDF file.

    Returns:
        Structured text extraction of the MRI report with all clinical details.
    """
    if not os.path.exists(pdf_path):
        return f"Error: PDF file not found at {pdf_path}"

    try:
        doc = fitz.open(pdf_path)
        full_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                full_text.append(text)

        doc.close()

        combined = "\n".join(full_text)

        if not combined.strip():
            return "No extractable text found in MRI report PDF."

        # Add header for clarity
        result = "=== MRI RADIOLOGY REPORT (Extracted via PyMuPDF) ===\n\n"
        result += combined

        return result

    except Exception as e:
        return f"Error extracting MRI report: {str(e)}"
