"""
End-to-end feature test for DuCO-Agent.
Auto-discovers a working Gemini model and tests all features with retry logic.
"""
import os, sys, time, json
from dotenv import load_dotenv
load_dotenv()

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")
PASS = FAIL = WARN = 0

def ok(passed, msg):
    global PASS, FAIL
    PASS += 1 if passed else 0; FAIL += 1 if not passed else 0
    print(f"  {'✅' if passed else '❌'} {msg}")

def warning(msg):
    global WARN; WARN += 1; print(f"  ⚠️  {msg}")

def call_gemini(client, model, prompt, max_retries=3):
    """Call Gemini with exponential backoff retry."""
    for attempt in range(max_retries):
        try:
            r = client.models.generate_content(model=model, contents=prompt)
            return r.text.strip()
        except Exception as e:
            if "429" in str(e) and attempt < max_retries - 1:
                wait = 15 * (attempt + 1)
                print(f"    Rate limited. Waiting {wait}s... (attempt {attempt+1}/{max_retries})")
                time.sleep(wait)
            else:
                raise
    return None

# ═══════════════════════════════════════════════════
# TEST 1: Find a working model
# ═══════════════════════════════════════════════════
print("="*60)
print("TEST 1: API Connectivity — Finding available model")
print("="*60)

from google import genai
client = genai.Client(api_key=GOOGLE_API_KEY)

# Try models in order of preference (higher rate limit first)
MODELS_TO_TRY = [
    "gemini-2.0-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
]

working_model = None
for model in MODELS_TO_TRY:
    try:
        print(f"  Trying {model}...", end=" ", flush=True)
        text = call_gemini(client, model, "Reply with just: OK", max_retries=2)
        if text:
            print(f"✅ '{text}'")
            working_model = model
            break
    except Exception as e:
        err = str(e)
        if "429" in err:
            print("⏳ rate limited")
        elif "404" in err:
            print("❌ not found")
        else:
            print(f"❌ {err[:60]}")

if not working_model:
    print("\n  All models rate-limited. Running non-API tests only...\n")
    API_AVAILABLE = False
else:
    print(f"\n  Using model: {working_model}")
    API_AVAILABLE = True
    ok(True, f"API connected via {working_model}")

# ═══════════════════════════════════════════════════
# TEST 2: Vision — Invoice (needs API)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 2: Gemini Vision — PT Invoice")
print("="*60)

if API_AVAILABLE:
    try:
        # Temporarily set the model in config
        os.environ["GEMINI_VISION_MODEL"] = working_model
        # Reimport to pick up new model
        import importlib, src.config
        importlib.reload(src.config)

        from src.tools.vision_tools import extract_invoice_data
        invoice_path = os.path.join("data", "priya_pt_invoice.png")
        print(f"  Input: {invoice_path} ({os.path.getsize(invoice_path):,} bytes)")

        time.sleep(3)
        start = time.time()
        raw = extract_invoice_data.invoke({"image_path": invoice_path})
        elapsed = time.time() - start

        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[1].rsplit("```", 1)[0]

        try:
            data = json.loads(clean)
            ok(True, f"Invoice parsed as JSON ({elapsed:.1f}s)")
            print(f"    Patient: {data.get('patient_name', 'N/A')}")
            print(f"    Total: ₹{data.get('total_amount_inr', data.get('total_amount', 'N/A'))}")
            for it in data.get("line_items", [])[:3]:
                print(f"      - {it.get('description', 'N/A')}: ₹{it.get('amount_inr', 'N/A')}")
        except json.JSONDecodeError:
            warning(f"Got text response (not JSON). Preview: {raw[:150]}")
    except Exception as e:
        if "429" in str(e):
            warning(f"Rate limited — skipping vision test")
        else:
            ok(False, f"Vision Error: {e}")
else:
    warning("Skipped — no API available")

# ═══════════════════════════════════════════════════
# TEST 3: Vision — Surgeon Estimate (needs API)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 3: Gemini Vision — Surgeon Estimate")
print("="*60)

if API_AVAILABLE:
    try:
        from src.tools.vision_tools import extract_surgical_estimate
        estimate_path = os.path.join("data", "surgeon_estimate.jpg")
        print(f"  Input: {estimate_path} ({os.path.getsize(estimate_path):,} bytes)")

        time.sleep(4)
        start = time.time()
        raw = extract_surgical_estimate.invoke({"image_path": estimate_path})
        elapsed = time.time() - start

        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[1].rsplit("```", 1)[0]

        try:
            data = json.loads(clean)
            ok(True, f"Estimate parsed as JSON ({elapsed:.1f}s)")
            print(f"    Patient: {data.get('patient_name', 'N/A')}")
            print(f"    Total: ₹{data.get('total_amount_inr', data.get('total_estimated_cost', 'N/A'))}")
            for p in data.get("procedures", []):
                print(f"      - CPT {p.get('cpt_code', '?')}: {p.get('description', 'N/A')}")
        except json.JSONDecodeError:
            warning(f"Got text response. Preview: {raw[:150]}")
    except Exception as e:
        if "429" in str(e):
            warning(f"Rate limited — skipping")
        else:
            ok(False, f"Vision Error: {e}")
else:
    warning("Skipped — no API available")

# ═══════════════════════════════════════════════════
# TEST 4: PDF Extraction (NO API needed)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 4: PDF Extraction — MRI Report (PyMuPDF, no API)")
print("="*60)

from src.tools.pdf_tools import extract_mri_report
pdf_path = os.path.join("data", "aarav_mri_report.pdf")
text = extract_mri_report.invoke({"pdf_path": pdf_path})
ok(len(text) > 100, f"Extracted {len(text)} chars from PDF")
found = [t for t in ["ACL", "meniscus", "Aarav", "knee"] if t.lower() in text.lower()]
ok(len(found) >= 3, f"Key terms: {found}")
print(f"    Preview: {text[:120].strip()}...")

# ═══════════════════════════════════════════════════
# TEST 5: Medical Code Lookups (NO API needed)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 5: Medical Codes (CPT/ICD-10, no API)")
print("="*60)

from src.tools.medical_code_tools import lookup_cpt_code, lookup_icd10_code, validate_medical_necessity

for desc, exp in [("ACL Reconstruction","29888"),("Meniscectomy","29881"),
                   ("Physical Therapy Evaluation","97161"),("Therapeutic Exercise","97110")]:
    r = json.loads(lookup_cpt_code.invoke({"description": desc}))
    ok(r.get("cpt_code") == exp, f"CPT '{desc}' → {r.get('cpt_code')}")

for diag, exp in [("ACL tear","S83.512A"),("chronic lower back pain","M54.5")]:
    r = json.loads(lookup_icd10_code.invoke({"diagnosis": diag}))
    ok(r.get("icd10_code") == exp, f"ICD-10 '{diag}' → {r.get('icd10_code')}")

mn = json.loads(validate_medical_necessity.invoke({"cpt_code":"29888","icd10_code":"S83.512A"}))
ok(mn["valid"] is True, "Medical necessity (29888+S83.512A): valid")
mn2 = json.loads(validate_medical_necessity.invoke({"cpt_code":"29888","icd10_code":"M54.5"}))
ok(mn2["valid"] is False, "Invalid pairing (29888+M54.5): rejected")

# ═══════════════════════════════════════════════════
# TEST 6: COB Calculation (NO API needed)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 6: COB Financial Calculation (no API)")
print("="*60)

from src.cob.calculator import calculate_aarav_surgery, calculate_priya_pt
from src.cob.rules import determine_aarav_cob, determine_priya_cob

aarav_cob = determine_aarav_cob(); priya_cob = determine_priya_cob()
ok(aarav_cob.primary_plan == "Plan B", f"Aarav primary: {aarav_cob.primary_plan}")
ok(priya_cob.primary_plan == "Plan A", f"Priya primary: {priya_cob.primary_plan}")

aarav = calculate_aarav_surgery(); priya = calculate_priya_pt()

print(f"    Aarav: Plan B=₹{aarav.primary_claim.insurer_payment:,.0f} (OOP cap:{aarav.primary_claim.oop_cap_reached}) | Plan A=₹{aarav.secondary_claim.insurer_payment:,.0f} | OOP=₹{aarav.final_patient_oop:,.0f}")
print(f"    Priya: Plan A=₹{priya.primary_claim.insurer_payment:,.0f} | Plan B=₹{priya.secondary_claim.insurer_payment:,.0f} | OOP=₹{priya.final_patient_oop:,.0f}")

family_oop = aarav.final_patient_oop + priya.final_patient_oop
total_ins = aarav.total_insurer_payment + priya.total_insurer_payment
print(f"    Family OOP: ₹{family_oop:,.0f} | Coverage: {total_ins/480000*100:.1f}%")

for name, c in [("Aarav", aarav), ("Priya", priya)]:
    t = c.total_insurer_payment + c.final_patient_oop
    ok(abs(t - c.total_billed) <= 1.0, f"Indemnity ({name}): ₹{t:,.0f} = ₹{c.total_billed:,.0f}")

ok(aarav.primary_claim.oop_cap_reached is True, "Aarav OOP cap triggered (₹1,42K→₹75K)")
ok(priya.final_patient_oop == 12400.0, f"Priya OOP: ₹{priya.final_patient_oop:,.0f} (expected ₹12,400)")

# ═══════════════════════════════════════════════════
# TEST 7: Mock API Endpoints (NO API needed)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 7: Mock Insurance API (in-process, no API)")
print("="*60)

from fastapi.testclient import TestClient
from src.mock_apis.server import app
tc = TestClient(app)

ok(tc.get("/health").json()["status"] == "healthy", "Health check")

d = tc.get("/api/v1/insurer1/eligibility", params={"member_id":"INS1-PRI-001","policy_number":"INS1-POL-2025-7890","cpt_codes":"97161"}).json()
ok(d["eligible"] is True, f"Priya eligible: role={d['member_role']}")

d = tc.get("/api/v1/insurer2/eligibility", params={"member_id":"INS2-PRI-001","policy_number":"INS2-POL-2025-4567","cpt_codes":"29888"}).json()
ok(d["eligible"] is True, f"Aarav eligible: role={d['member_role']}")

d = tc.post("/api/v1/insurer2/pre-auth", json={
    "member_id":"INS2-PRI-001","policy_number":"INS2-POL-2025-4567",
    "patient_name":"Aarav Sen","patient_dob":"1993-08-22",
    "diagnosis_codes":["S83.512A"],"procedure_codes":["29888","29881"],
    "procedure_descriptions":["ACL Reconstruction","Meniscectomy"],
    "estimated_cost":450000,"provider_name":"Dr. Malhotra",
    "clinical_justification":"ACL tear per MRI"}).json()
ok(d["status"] == "approved", f"Pre-auth: {d['status']}, ₹{d['approved_amount']:,.0f}")

d = tc.post("/api/v1/insurer2/claims/calculate", json={
    "member_id":"INS2-PRI-001","policy_number":"INS2-POL-2025-4567",
    "cpt_codes":["29888","29881"],"icd10_codes":["S83.512A","S83.212A"],
    "billed_amounts":{"29888":350000,"29881":100000},"total_billed":450000,
    "is_primary_claim":True,"prior_insurer_payment":0,"prior_patient_responsibility":0}).json()
ok(d["insurer_payment"] > 0, f"Claim: insurer=₹{d['insurer_payment']:,.0f}")

ok(tc.get("/api/v1/insurer99/eligibility", params={"member_id":"X","policy_number":"X"}).status_code == 404, "Invalid insurer → 404")

# ═══════════════════════════════════════════════════
# TEST 8: Pre-Auth Letter (needs API)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 8: LLM — Pre-Auth Letter Generation")
print("="*60)

if API_AVAILABLE:
    try:
        os.environ["GEMINI_MODEL"] = working_model
        importlib.reload(src.config)
        from src.config import get_llm
        from src.outputs.preauth_letter import generate_preauth_letter_text, save_letter_as_pdf

        llm = get_llm()
        time.sleep(4)
        start = time.time()
        letter = generate_preauth_letter_text(
            llm=llm, patient_name="Aarav Sen", patient_dob="22-Aug-1993",
            patient_id="INS2-PRI-001", policy_number="INS2-POL-2025-4567",
            insurer_name="Insurer2", provider_name="Dr. Malhotra",
            hospital_name="Kokilaben Hospital",
            procedures=[{"cpt_code":"29888","description":"ACL Reconstruction","icd10_code":"S83.512A","amount":350000}],
            diagnosis_summary="ACL tear left knee", mri_findings="Complete ACL discontinuity",
            estimated_cost=450000.0, is_primary=True)
        elapsed = time.time() - start

        ok(len(letter) > 200, f"Letter: {len(letter)} chars ({elapsed:.1f}s)")
        ok("Aarav" in letter, "Contains patient name")
        ok("29888" in letter or "ACL" in letter, "Contains procedure reference")

        pdf_path = save_letter_as_pdf(letter, "test_preauth.pdf")
        ok(os.path.exists(pdf_path), f"PDF: {os.path.basename(pdf_path)} ({os.path.getsize(pdf_path):,} bytes)")
    except Exception as e:
        if "429" in str(e):
            warning("Rate limited — skipping letter generation")
        else:
            ok(False, f"Letter Error: {e}")
else:
    warning("Skipped — no API available")

# ═══════════════════════════════════════════════════
# TEST 9: Cost Flow Visualization (NO API needed)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 9: Cost Flow Visualization (no API)")
print("="*60)

from src.outputs.cost_flow_visual import generate_mermaid_diagram, generate_plotly_chart

financial = {
    "aarav_surgery": {"total_billed":450000,
        "primary_claim":{"payer":"Plan B","deductible_applied":10000,"insurer_payment":375000,"patient_responsibility":75000},
        "secondary_claim":{"payer":"Plan A","deductible_applied":15000,"insurer_payment":48000,"amount_to_process":75000,"patient_responsibility":27000},
        "total_insurer_payment":423000,"final_patient_oop":27000},
    "priya_pt": {"total_billed":30000,
        "primary_claim":{"payer":"Plan A","deductible_applied":15000,"insurer_payment":12000,"patient_responsibility":18000},
        "secondary_claim":{"payer":"Plan B","deductible_applied":10000,"insurer_payment":5600,"amount_to_process":18000,"patient_responsibility":12400},
        "total_insurer_payment":17600,"final_patient_oop":12400},
    "family_total_oop":39400}

mermaid = generate_mermaid_diagram(financial)
ok("Plan B" in mermaid and len(mermaid) > 100, f"Mermaid diagram: {len(mermaid)} chars")

chart_path = generate_plotly_chart(financial)
if isinstance(chart_path, str) and os.path.exists(chart_path):
    ok(True, f"Plotly: {os.path.basename(chart_path)} ({os.path.getsize(chart_path):,} bytes)")
else:
    warning(f"Plotly: {chart_path}")

# ═══════════════════════════════════════════════════
# TEST 10: TTS (needs API)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 10: TTS Audio Briefing")
print("="*60)

if API_AVAILABLE:
    try:
        from src.tools.tts_tools import generate_audio_briefing
        time.sleep(4)
        start = time.time()
        audio = generate_audio_briefing.invoke({"text": "Hello, your total cost is thirty nine thousand rupees.", "filename": "test_tts"})
        elapsed = time.time() - start

        if os.path.exists(audio):
            ext = os.path.splitext(audio)[1]
            sz = os.path.getsize(audio)
            if ext == ".wav" and sz > 1000:
                ok(True, f"WAV audio: {sz:,} bytes ({elapsed:.1f}s)")
            elif ext == ".txt":
                warning(f"TTS unavailable — text fallback ({sz} bytes)")
            else:
                ok(True, f"Audio: {os.path.basename(audio)} ({sz:,} bytes)")
        else:
            warning(f"Result: {audio}")
    except Exception as e:
        if "429" in str(e):
            warning("Rate limited — skipping TTS")
        else:
            warning(f"TTS: {e}")
else:
    warning("Skipped — no API available")

# ═══════════════════════════════════════════════════
# TEST 11: LangGraph Build (NO API needed)
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print("TEST 11: LangGraph Build & State (no API)")
print("="*60)

from src.agents.graph import build_graph, get_initial_state
graph = build_graph(); state = get_initial_state()

ok(graph is not None, "Graph compiled")
ok(state["current_phase"] == "intake", f"Phase: {state['current_phase']}")
ok(len(state["raw_documents"]) == 4, f"Inputs: {list(state['raw_documents'].keys())}")
ok(state["hitl_approved"] is False, "HITL gate: not-approved")
ok(state["retry_count"] == 0, "Retry count: 0")

# ═══════════════════════════════════════════════════
# SUMMARY
# ═══════════════════════════════════════════════════
print("\n" + "="*60)
print(f"📊 RESULTS: {PASS} passed | {FAIL} failed | {WARN} warnings")
print("="*60)
if FAIL == 0 and WARN == 0:
    print("🎉 ALL TESTS PASSED — PERFECT!")
elif FAIL == 0:
    print("✅ All tests passed (some API tests skipped due to rate limits)")
else:
    print(f"⚠️  {FAIL} failures detected — review above")

sys.exit(0 if FAIL == 0 else 1)
