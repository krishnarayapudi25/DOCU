"""
Vision Tools for DuCO-Agent.

Uses Google Gemini Vision to extract structured information from
scanned medical documents and billing images.
"""

import base64
import os
from typing import Optional

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool

from src.config import get_vision_llm


def _encode_image(image_path: str) -> str:
    """Read and base64-encode an image file."""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _get_mime_type(file_path: str) -> str:
    """Determine MIME type from file extension."""
    ext = os.path.splitext(file_path)[1].lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    return mime_map.get(ext, "image/png")


@tool
def extract_invoice_data(image_path: str) -> str:
    """
    Extract structured data from a scanned medical invoice/bill image.

    Analyzes the image using Gemini Vision to identify:
    - Patient name and details
    - Clinic/hospital name
    - Line items with descriptions, dates, quantities, and amounts
    - Total amount
    - Any handwritten notes or annotations
    - Payment status

    Args:
        image_path: Absolute path to the invoice image file.

    Returns:
        JSON-formatted string with extracted invoice data.
    """
    if not os.path.exists(image_path):
        return f"Error: Image file not found at {image_path}"

    llm = get_vision_llm()
    image_data = _encode_image(image_path)
    mime_type = _get_mime_type(image_path)

    prompt = """Analyze this scanned medical invoice/bill image carefully and extract ALL information.

Return the data as a structured JSON object with these fields:
{
    "clinic_name": "Full clinic/hospital name",
    "clinic_address": "Full address",
    "invoice_number": "Invoice number if visible",
    "invoice_date": "Date of invoice",
    "patient_name": "Full patient name",
    "patient_id": "Patient ID if visible",
    "referring_doctor": "Referring physician name if mentioned",
    "diagnosis": "Primary diagnosis or reason for treatment",
    "line_items": [
        {
            "serial_no": "Item number",
            "description": "Full description of the service/procedure",
            "dates_of_service": "Date(s) when service was provided",
            "quantity": "Number of sessions/units",
            "amount_inr": "Amount in INR (numeric only)"
        }
    ],
    "total_amount_inr": "Total amount (numeric only)",
    "handwritten_notes": ["Any handwritten annotations found"],
    "payment_status": "PAID or UNPAID",
    "additional_info": "Any other relevant information"
}

Be thorough — extract every detail visible in the image, including handwritten notes.
Return ONLY the JSON object, no other text."""

    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime_type};base64,{image_data}"},
            },
        ]
    )

    response = llm.invoke([message])
    return response.content


@tool
def extract_surgical_estimate(image_path: str) -> str:
    """
    Extract structured data from a surgeon's billing estimate image.

    Identifies CPT codes, procedure descriptions, and costs.

    Args:
        image_path: Absolute path to the surgeon estimate image file.

    Returns:
        JSON-formatted string with extracted surgical estimate data.
    """
    if not os.path.exists(image_path):
        return f"Error: Image file not found at {image_path}"

    llm = get_vision_llm()
    image_data = _encode_image(image_path)
    mime_type = _get_mime_type(image_path)

    prompt = """Analyze this surgeon's billing estimate image and extract ALL information.

Return the data as a structured JSON object with these fields:
{
    "hospital_name": "Hospital/facility name",
    "patient_name": "Patient name",
    "patient_age_gender": "Age and gender",
    "surgeon_name": "Operating surgeon name",
    "estimate_id": "Estimate ID/reference number",
    "estimate_date": "Date of estimate",
    "diagnosis": "Diagnosis description",
    "procedures": [
        {
            "cpt_code": "CPT code (e.g., 29888)",
            "description": "Full procedure description",
            "category": "Category (e.g., Surgical)",
            "quantity": "Number of procedures",
            "amount_inr": "Amount in INR (numeric only)"
        }
    ],
    "total_amount_inr": "Total estimated amount (numeric only)",
    "notes": ["Any notes or conditions listed"],
    "validity_period": "How long the estimate is valid"
}

Pay special attention to CPT codes — extract them exactly as shown.
Return ONLY the JSON object, no other text."""

    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime_type};base64,{image_data}"},
            },
        ]
    )

    response = llm.invoke([message])
    return response.content
