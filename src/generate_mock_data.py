"""
Mock Data Generator for DuCO-Agent.

Generates the 4 multi-modal input files:
1. priya_pt_invoice.png - Scanned physical therapy invoice
2. aarav_mri_report.pdf - MRI radiology report
3. surgeon_estimate.jpg - Surgeon billing estimate
4. user_query.txt - Voice-to-text transcript (already created manually)
"""

import os
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _get_font(size=16, bold=False):
    """Get a font, falling back to default if custom fonts unavailable."""
    try:
        if bold:
            return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
        return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
    except (OSError, IOError):
        try:
            return ImageFont.truetype("arial.ttf", size)
        except (OSError, IOError):
            return ImageFont.load_default()


def generate_pt_invoice():
    """
    Generate priya_pt_invoice.png — A scanned, slightly crumpled invoice
    for Priya's Physical Therapy sessions.

    Contains:
    - Clinic header
    - Patient name: Priya Sen
    - Hand-written style notes
    - Line items with dates and charges
    - Total: ₹30,000
    - NO explicit CPT or ICD-10 codes (agent must infer)
    """
    # Create a slightly off-white background to simulate scanned paper
    width, height = 900, 1200
    img = Image.new("RGB", (width, height), color=(252, 248, 240))
    draw = ImageDraw.Draw(img)

    # Add subtle paper texture - random dots
    import random
    random.seed(42)
    for _ in range(200):
        x = random.randint(0, width)
        y = random.randint(0, height)
        shade = random.randint(235, 250)
        draw.point((x, y), fill=(shade, shade, shade - 5))

    # Fonts
    font_title = _get_font(28, bold=True)
    font_subtitle = _get_font(16)
    font_body = _get_font(14)
    font_small = _get_font(12)
    font_total = _get_font(20, bold=True)
    font_handwritten = _get_font(13)

    # --- Clinic Header ---
    y_pos = 40
    draw.text((width // 2 - 250, y_pos), "MUMBAI PHYSIOTHERAPY &", fill=(20, 60, 120), font=font_title)
    y_pos += 35
    draw.text((width // 2 - 200, y_pos), "WELLNESS CENTRE", fill=(20, 60, 120), font=font_title)
    y_pos += 40
    draw.text((width // 2 - 220, y_pos), "Plot No. 45, Bandra West, Mumbai - 400050", fill=(80, 80, 80), font=font_subtitle)
    y_pos += 22
    draw.text((width // 2 - 200, y_pos), "Phone: +91-22-2649-8800  |  GSTIN: 27AAACM1234F1Z5", fill=(80, 80, 80), font=font_small)
    y_pos += 22
    draw.text((width // 2 - 150, y_pos), "Email: billing@mumbaiphysio.in", fill=(80, 80, 80), font=font_small)

    # Divider
    y_pos += 35
    draw.line([(50, y_pos), (width - 50, y_pos)], fill=(20, 60, 120), width=2)

    # --- Invoice Details ---
    y_pos += 25
    draw.text((60, y_pos), "INVOICE", fill=(180, 40, 40), font=font_title)
    draw.text((500, y_pos), "Invoice No: MPW/2025/06-1247", fill=(60, 60, 60), font=font_body)
    y_pos += 30
    draw.text((500, y_pos), "Date: 15-Jun-2025", fill=(60, 60, 60), font=font_body)

    # --- Patient Details ---
    y_pos += 40
    draw.text((60, y_pos), "Patient Name:", fill=(60, 60, 60), font=font_body)
    draw.text((200, y_pos), "Mrs. Priya Sen", fill=(10, 10, 10), font=font_total)
    y_pos += 28
    draw.text((60, y_pos), "Patient ID:", fill=(60, 60, 60), font=font_body)
    draw.text((200, y_pos), "MPW-PT-20250501", fill=(10, 10, 10), font=font_body)
    y_pos += 22
    draw.text((60, y_pos), "Referred By:", fill=(60, 60, 60), font=font_body)
    draw.text((200, y_pos), "Dr. Anil Sharma (Orthopaedics)", fill=(10, 10, 10), font=font_body)
    y_pos += 22
    draw.text((60, y_pos), "Diagnosis:", fill=(60, 60, 60), font=font_body)
    draw.text((200, y_pos), "Chronic Lower Back Pain", fill=(10, 10, 10), font=font_body)

    # Divider
    y_pos += 35
    draw.line([(50, y_pos), (width - 50, y_pos)], fill=(180, 180, 180), width=1)

    # --- Table Header ---
    y_pos += 15
    col_x = [60, 140, 460, 560, 700]
    headers = ["S.No", "Description of Service", "Date(s)", "Qty", "Amount (INR)"]
    for i, header in enumerate(headers):
        draw.text((col_x[i], y_pos), header, fill=(20, 60, 120), font=font_body)
    y_pos += 25
    draw.line([(50, y_pos), (width - 50, y_pos)], fill=(180, 180, 180), width=1)

    # --- Line Items ---
    items = [
        ("1", "Physical Therapy Evaluation\n   (Initial assessment, ROM testing,\n    pain evaluation, treatment plan)", "01-May-2025", "1", "8,000"),
        ("2", "Therapeutic Exercise Sessions\n   (Core strengthening, flexibility\n    training, postural correction)", "05-May to\n10-Jun-2025", "6", "18,000"),
        ("3", "Ultrasound Therapy\n   (Deep tissue heating for\n    lumbar region)", "08-May to\n22-May-2025", "3", "4,000"),
    ]

    for item in items:
        y_pos += 15
        draw.text((col_x[0] + 10, y_pos), item[0], fill=(10, 10, 10), font=font_body)
        # Multi-line description
        desc_lines = item[1].split("\n")
        for j, line in enumerate(desc_lines):
            draw.text((col_x[1], y_pos + j * 18), line, fill=(10, 10, 10), font=font_body)
        draw.text((col_x[2], y_pos), item[2].split("\n")[0], fill=(10, 10, 10), font=font_body)
        if "\n" in item[2]:
            draw.text((col_x[2], y_pos + 18), item[2].split("\n")[1], fill=(10, 10, 10), font=font_body)
        draw.text((col_x[3] + 10, y_pos), item[3], fill=(10, 10, 10), font=font_body)
        draw.text((col_x[4], y_pos), item[4], fill=(10, 10, 10), font=font_body)
        y_pos += 60

    # Divider before total
    y_pos += 10
    draw.line([(500, y_pos), (width - 50, y_pos)], fill=(20, 60, 120), width=2)

    # --- Total ---
    y_pos += 15
    draw.text((500, y_pos), "TOTAL:", fill=(180, 40, 40), font=font_total)
    draw.text((700, y_pos), "30,000", fill=(180, 40, 40), font=font_total)
    y_pos += 28
    draw.text((500, y_pos), "(Rupees Thirty Thousand Only)", fill=(80, 80, 80), font=font_small)

    # --- Handwritten Notes (simulate admin annotations) ---
    y_pos += 55
    draw.line([(50, y_pos), (width - 50, y_pos)], fill=(180, 180, 180), width=1)
    y_pos += 15
    # Simulate handwritten text in blue "ink"
    draw.text((60, y_pos), "Note (by billing admin):", fill=(30, 30, 150), font=font_handwritten)
    y_pos += 22
    draw.text((60, y_pos), "- Patient completed all 6 prescribed exercise sessions", fill=(30, 30, 150), font=font_handwritten)
    y_pos += 20
    draw.text((60, y_pos), "- Good improvement in ROM. Dr. Sharma may recommend", fill=(30, 30, 150), font=font_handwritten)
    y_pos += 20
    draw.text((60, y_pos), "  additional sessions if pain persists", fill=(30, 30, 150), font=font_handwritten)
    y_pos += 20
    draw.text((60, y_pos), "- Insurance claim pending - dual coverage noted", fill=(30, 30, 150), font=font_handwritten)
    y_pos += 20
    draw.text((60, y_pos), "- Payment status: UNPAID", fill=(180, 40, 40), font=font_handwritten)

    # --- Footer ---
    y_pos += 50
    draw.line([(50, y_pos), (width - 50, y_pos)], fill=(180, 180, 180), width=1)
    y_pos += 10
    draw.text((60, y_pos), "This is a computer-generated invoice. For queries, contact billing@mumbaiphysio.in", fill=(150, 150, 150), font=font_small)

    # Add slight rotation to simulate scan imperfection
    img = img.rotate(-0.5, fillcolor=(252, 248, 240), expand=False)

    # Save
    output_path = os.path.join(DATA_DIR, "priya_pt_invoice.png")
    img.save(output_path, "PNG", quality=92)
    print(f"Generated: {output_path}")
    return output_path


def generate_mri_report():
    """
    Generate aarav_mri_report.pdf — Aarav's knee MRI radiology report.

    Contains:
    - Radiology header and patient demographics
    - Clinical findings: Complete ACL tear, medial meniscus tear
    - Impression section
    - ICD-10 references in findings
    """
    output_path = os.path.join(DATA_DIR, "aarav_mri_report.pdf")
    c = canvas.Canvas(output_path, pagesize=A4)
    page_width, page_height = A4

    # --- Hospital Header ---
    c.setFillColor(HexColor("#143C7C"))
    c.rect(0, page_height - 80, page_width, 80, fill=True, stroke=False)

    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(page_width / 2, page_height - 35, "LILAVATI HOSPITAL & RESEARCH CENTRE")
    c.setFont("Helvetica", 10)
    c.drawCentredString(page_width / 2, page_height - 52, "A-791, Bandra Reclamation, Bandra West, Mumbai - 400050")
    c.drawCentredString(page_width / 2, page_height - 65, "Department of Radiology & Imaging Sciences  |  NABL Accredited")

    # --- Report Title ---
    y = page_height - 110
    c.setFillColor(HexColor("#143C7C"))
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(page_width / 2, y, "MRI RADIOLOGY REPORT")

    # Underline
    y -= 8
    c.setStrokeColor(HexColor("#143C7C"))
    c.setLineWidth(1.5)
    c.line(50, y, page_width - 50, y)

    # --- Patient Information ---
    y -= 30
    c.setFillColor(HexColor("#333333"))
    c.setFont("Helvetica-Bold", 10)

    info_data = [
        [("Patient Name:", "Mr. Aarav Sen"), ("Age/Gender:", "32 years / Male")],
        [("Patient ID:", "LH-RAD-2025-08842"), ("Date of Study:", "20-Jun-2025")],
        [("Referring Physician:", "Dr. Rajesh Malhotra (Orthopaedics)"), ("MRI Unit:", "Siemens MAGNETOM Vida 3T")],
        [("Body Part:", "Left Knee"), ("Contrast:", "Non-contrast")],
    ]

    for row in info_data:
        x_left = 60
        for label, value in row:
            c.setFont("Helvetica-Bold", 9)
            c.drawString(x_left, y, label)
            c.setFont("Helvetica", 9)
            c.drawString(x_left + len(label) * 5.5 + 5, y, value)
            x_left = 330
        y -= 18

    # Divider
    y -= 5
    c.setStrokeColor(HexColor("#CCCCCC"))
    c.setLineWidth(0.5)
    c.line(50, y, page_width - 50, y)

    # --- Clinical Indication ---
    y -= 25
    c.setFillColor(HexColor("#143C7C"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(60, y, "CLINICAL INDICATION")
    y -= 18
    c.setFillColor(HexColor("#333333"))
    c.setFont("Helvetica", 10)
    c.drawString(60, y, "Left knee pain and instability following a sports injury (football) sustained 3 weeks ago.")
    y -= 14
    c.drawString(60, y, "Clinical examination positive for Lachman test and anterior drawer test. Rule out ligamentous")
    y -= 14
    c.drawString(60, y, "and meniscal injury.")

    # --- Technique ---
    y -= 30
    c.setFillColor(HexColor("#143C7C"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(60, y, "TECHNIQUE")
    y -= 18
    c.setFillColor(HexColor("#333333"))
    c.setFont("Helvetica", 10)
    c.drawString(60, y, "Multiplanar, multisequence MRI of the left knee was performed using a 3T MRI scanner")
    y -= 14
    c.drawString(60, y, "with dedicated knee coil. Sequences include: Sagittal PD fat-sat, Coronal PD fat-sat,")
    y -= 14
    c.drawString(60, y, "Axial PD fat-sat, Sagittal T1, and Sagittal T2-weighted imaging.")

    # --- Findings ---
    y -= 30
    c.setFillColor(HexColor("#143C7C"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(60, y, "FINDINGS")

    findings = [
        ("Anterior Cruciate Ligament (ACL):", [
            "The ACL demonstrates complete discontinuity of fibers with irregular, wavy contour",
            "of the residual stump. There is diffuse high signal intensity within the ligament substance",
            "on PD fat-sat sequences, consistent with a COMPLETE TEAR of the ACL.",
            "The tibial attachment is avulsed. Surrounding hemarthrosis is noted.",
        ]),
        ("Medial Meniscus:", [
            "There is a complex tear of the posterior horn of the medial meniscus with a displaced",
            "fragment extending into the intercondylar notch, consistent with a BUCKET-HANDLE TEAR.",
            "The anterior horn appears intact. The body shows Grade 2 signal changes.",
        ]),
        ("Lateral Meniscus:", [
            "The lateral meniscus appears intact with normal morphology and signal intensity.",
            "No evidence of tear or degeneration.",
        ]),
        ("Posterior Cruciate Ligament (PCL):", [
            "The PCL is intact with normal signal intensity and thickness.",
        ]),
        ("Collateral Ligaments:", [
            "The medial collateral ligament (MCL) shows mild periligamentous edema suggesting",
            "a Grade 1 sprain. The lateral collateral ligament (LCL) is intact.",
        ]),
        ("Bone and Cartilage:", [
            "Bone marrow edema is noted in the lateral femoral condyle and posterolateral tibial",
            "plateau, consistent with bone contusions (kissing contusions) from the pivot-shift",
            "mechanism. No osteochondral fracture identified. Articular cartilage is preserved.",
        ]),
        ("Joint Effusion:", [
            "Moderate joint effusion with lipohemarthrosis is present, consistent with",
            "acute traumatic injury.",
        ]),
        ("Other:", [
            "The popliteal vessels appear normal. No Baker's cyst. Patellar tendon and",
            "quadriceps tendon are intact. No popliteal fossa mass.",
        ]),
    ]

    for section_title, lines in findings:
        y -= 22
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(HexColor("#333333"))
        c.drawString(70, y, section_title)
        c.setFont("Helvetica", 9)
        for line in lines:
            y -= 14
            if y < 80:
                # Add new page
                c.showPage()
                y = page_height - 50
                c.setFillColor(HexColor("#333333"))
                c.setFont("Helvetica", 9)
            c.drawString(85, y, line)

    # --- Impression ---
    y -= 30
    if y < 200:
        c.showPage()
        y = page_height - 50

    c.setFillColor(HexColor("#143C7C"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(60, y, "IMPRESSION")
    y -= 5
    c.setStrokeColor(HexColor("#143C7C"))
    c.line(60, y, 150, y)

    impressions = [
        "1.  COMPLETE TEAR of the Anterior Cruciate Ligament (ACL) of the left knee.",
        "    - ICD-10: S83.512A (Sprain of anterior cruciate ligament of left knee, initial encounter)",
        "",
        "2.  BUCKET-HANDLE TEAR of the posterior horn of the medial meniscus with displaced",
        "    fragment in the intercondylar notch.",
        "    - ICD-10: S83.212A (Bucket-handle tear of medial meniscus, left knee, initial encounter)",
        "",
        "3.  Grade 1 MCL sprain with periligamentous edema.",
        "",
        "4.  Bone contusions involving the lateral femoral condyle and posterolateral tibial plateau.",
        "",
        "5.  Moderate joint effusion with lipohemarthrosis.",
        "",
        "RECOMMENDATION: Orthopaedic surgical consultation for ACL reconstruction and",
        "meniscal repair is strongly recommended given the patient's age, activity level, and the",
        "presence of concomitant meniscal pathology. Pre-operative planning with weight-bearing",
        "radiographs is advised.",
    ]

    y -= 20
    c.setFillColor(HexColor("#333333"))
    for line in impressions:
        if "COMPLETE TEAR" in line or "BUCKET-HANDLE" in line or "RECOMMENDATION" in line:
            c.setFont("Helvetica-Bold", 10)
        elif "ICD-10" in line:
            c.setFont("Helvetica-Oblique", 9)
        else:
            c.setFont("Helvetica", 10)
        c.drawString(70, y, line)
        y -= 15
        if y < 80:
            c.showPage()
            y = page_height - 50
            c.setFillColor(HexColor("#333333"))

    # --- Signature ---
    y -= 30
    c.setStrokeColor(HexColor("#CCCCCC"))
    c.line(50, y, page_width - 50, y)
    y -= 25
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(HexColor("#143C7C"))
    c.drawString(60, y, "Dr. Sneha Kulkarni, MD (Radiology)")
    y -= 15
    c.setFont("Helvetica", 9)
    c.setFillColor(HexColor("#666666"))
    c.drawString(60, y, "Consultant Radiologist | Reg. No. MMC-42891")
    y -= 13
    c.drawString(60, y, "Department of Radiology & Imaging Sciences")
    y -= 13
    c.drawString(60, y, "Lilavati Hospital & Research Centre, Mumbai")
    y -= 13
    c.drawString(60, y, "Report Generated: 20-Jun-2025 | Digitally Signed")

    # Footer disclaimer
    y -= 30
    c.setFont("Helvetica-Oblique", 7)
    c.setFillColor(HexColor("#999999"))
    c.drawString(60, y, "This report is confidential and intended solely for the referring physician and patient. Clinical correlation is recommended.")

    c.save()
    print(f"Generated: {output_path}")
    return output_path


def generate_surgeon_estimate():
    """
    Generate surgeon_estimate.jpg — Surgeon's billing sheet for Aarav's surgery.

    Contains:
    - CPT 29888 (ACL Reconstruction) - Rs. 3,50,000
    - CPT 29881 (Meniscectomy) - Rs. 1,00,000
    - Total: Rs. 4,50,000
    """
    width, height = 900, 750
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    font_title = _get_font(24, bold=True)
    font_subtitle = _get_font(14)
    font_body = _get_font(14)
    font_header = _get_font(14, bold=True)
    font_total = _get_font(18, bold=True)
    font_small = _get_font(11)

    # --- Header Banner ---
    draw.rectangle([(0, 0), (width, 80)], fill=(20, 60, 120))
    draw.text((width // 2 - 200, 15), "SURGICAL COST ESTIMATE", fill="white", font=font_title)
    draw.text((width // 2 - 170, 50), "Kokilaben Dhirubhai Ambani Hospital", fill=(200, 220, 255), font=font_subtitle)

    # --- Patient & Surgeon Info ---
    y = 100
    draw.text((60, y), "Patient:", fill=(100, 100, 100), font=font_body)
    draw.text((160, y), "Mr. Aarav Sen (32/M)", fill=(10, 10, 10), font=font_header)
    draw.text((500, y), "Date:", fill=(100, 100, 100), font=font_body)
    draw.text((560, y), "22-Jun-2025", fill=(10, 10, 10), font=font_body)

    y += 25
    draw.text((60, y), "Surgeon:", fill=(100, 100, 100), font=font_body)
    draw.text((160, y), "Dr. Rajesh Malhotra, MS (Ortho)", fill=(10, 10, 10), font=font_body)
    draw.text((500, y), "Estimate ID:", fill=(100, 100, 100), font=font_body)
    draw.text((610, y), "KH-EST-25-4421", fill=(10, 10, 10), font=font_body)

    y += 25
    draw.text((60, y), "Diagnosis:", fill=(100, 100, 100), font=font_body)
    draw.text((160, y), "ACL Tear (Complete) + Medial Meniscus Tear, Left Knee", fill=(10, 10, 10), font=font_body)

    # --- Divider ---
    y += 35
    draw.line([(50, y), (width - 50, y)], fill=(20, 60, 120), width=2)

    # --- Table Header ---
    y += 15
    cols = [60, 180, 460, 590, 720]
    headers = ["CPT Code", "Procedure Description", "Category", "Qty", "Amount (INR)"]
    for i, h in enumerate(headers):
        draw.text((cols[i], y), h, fill=(20, 60, 120), font=font_header)
    y += 22
    draw.line([(50, y), (width - 50, y)], fill=(200, 200, 200), width=1)

    # --- Line Items ---
    items = [
        ("29888", "Arthroscopically Aided Anterior\nCruciate Ligament (ACL)\nRepair/Reconstruction", "Surgical", "1", "3,50,000"),
        ("29881", "Arthroscopy, Knee, Surgical;\nwith Meniscectomy including\nany Meniscal Shaving", "Surgical", "1", "1,00,000"),
    ]

    for item in items:
        y += 18
        draw.text((cols[0], y), item[0], fill=(10, 10, 10), font=font_header)
        lines = item[1].split("\n")
        for j, line in enumerate(lines):
            draw.text((cols[1], y + j * 18), line, fill=(10, 10, 10), font=font_body)
        draw.text((cols[2], y), item[2], fill=(10, 10, 10), font=font_body)
        draw.text((cols[3] + 10, y), item[3], fill=(10, 10, 10), font=font_body)
        draw.text((cols[4], y), item[4], fill=(10, 10, 10), font=font_body)
        y += 55

    # --- Total ---
    y += 10
    draw.line([(550, y), (width - 50, y)], fill=(20, 60, 120), width=2)
    y += 12
    draw.text((550, y), "ESTIMATED TOTAL:", fill=(180, 40, 40), font=font_total)
    draw.text((735, y), "4,50,000", fill=(180, 40, 40), font=font_total)

    y += 30
    draw.text((550, y), "(Rupees Four Lakhs Fifty", fill=(100, 100, 100), font=font_small)
    y += 15
    draw.text((555, y), "Thousand Only)", fill=(100, 100, 100), font=font_small)

    # --- Notes ---
    y += 40
    draw.line([(50, y), (width - 50, y)], fill=(200, 200, 200), width=1)
    y += 12
    draw.text((60, y), "Notes:", fill=(20, 60, 120), font=font_header)
    y += 22
    notes = [
        "1. Estimate includes surgeon fees, OT charges, implants, and consumables.",
        "2. Anaesthesia and room charges are billed separately by the hospital.",
        "3. This estimate is valid for 30 days from the date of issue.",
        "4. Pre-authorization from insurance is required before scheduling surgery.",
        "5. Planned admission date: To be confirmed after insurance clearance.",
    ]
    for note in notes:
        draw.text((70, y), note, fill=(80, 80, 80), font=font_small)
        y += 18

    # --- Footer ---
    y += 15
    draw.line([(50, y), (width - 50, y)], fill=(200, 200, 200), width=1)
    y += 8
    draw.text((60, y), "Dr. Rajesh Malhotra, MS (Orthopaedics) | Reg: MMC-31245 | Kokilaben Dhirubhai Ambani Hospital, Mumbai",
              fill=(150, 150, 150), font=font_small)

    # Save as JPEG
    output_path = os.path.join(DATA_DIR, "surgeon_estimate.jpg")
    img.save(output_path, "JPEG", quality=90)
    print(f"Generated: {output_path}")
    return output_path


if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)
    print("Generating mock data files...")
    generate_pt_invoice()
    generate_mri_report()
    generate_surgeon_estimate()
    print("\nAll mock data files generated successfully!")
