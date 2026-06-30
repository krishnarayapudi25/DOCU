"""
Audio Briefing Generator for DuCO-Agent.

Generates patient-friendly text summaries that are converted to speech via Gemini TTS.
"""


def generate_briefing_text(financial: dict, cob_determination: dict) -> str:
    """
    Generate a patient-friendly audio briefing text.

    Explains the COB results in simple, non-technical language.

    Args:
        financial: Financial breakdown dict
        cob_determination: COB determination dict

    Returns:
        Text suitable for TTS conversion.
    """
    aarav = financial.get("aarav_surgery", {})
    priya = financial.get("priya_pt", {})
    family_oop = financial.get("family_total_oop", 0)

    aarav_cob = cob_determination.get("aarav_surgery", {})
    priya_cob = cob_determination.get("priya_pt", {})

    briefing = f"""Hello Aarav and Priya! This is your DuCO-Agent insurance briefing. 
I've analyzed both your claims with your dual insurance coverage, and here's what you need to know.

First, let's talk about Aarav's knee surgery. 
The total estimated cost for your ACL reconstruction and meniscectomy is four lakh fifty thousand rupees. 
Since you are the primary policyholder on Plan B with Insurer 2, that plan will pay first. 
After applying your ten thousand rupee deductible, Plan B will cover about seventy percent of the remaining amount, which comes to approximately {aarav.get('primary_claim', {}).get('insurer_payment', 0):,.0f} rupees.
The remaining balance then goes to Plan A, where you are listed as a dependent. 
After their fifteen thousand rupee deductible, Plan A covers eighty percent, paying about {aarav.get('secondary_claim', {}).get('insurer_payment', 0):,.0f} rupees.
Your final out-of-pocket cost for the surgery will be approximately {aarav.get('final_patient_oop', 0):,.0f} rupees.

Now for Priya's physical therapy bills. 
The total bill is thirty thousand rupees for your PT sessions and ultrasound therapy for chronic back pain. 
Since Priya is the primary policyholder on Plan A with Insurer 1, that plan pays first. 
After the fifteen thousand rupee deductible, Plan A covers eighty percent, paying about {priya.get('primary_claim', {}).get('insurer_payment', 0):,.0f} rupees.
The remaining amount goes to Plan B where Priya is a dependent. 
After Plan B's ten thousand rupee deductible, they cover seventy percent, paying approximately {priya.get('secondary_claim', {}).get('insurer_payment', 0):,.0f} rupees.
Priya's final out-of-pocket for physical therapy will be approximately {priya.get('final_patient_oop', 0):,.0f} rupees.

So in total, your family's combined out-of-pocket expense will be approximately {family_oop:,.0f} rupees, 
out of a total of four lakh eighty thousand rupees in medical bills. 
That means your dual insurance is covering over ninety percent of the costs!

Here are the next steps. 
First, I've generated pre-authorization letters for Aarav's surgery for both insurers. 
Please review them and submit to the insurance companies as soon as possible.
Second, Priya's PT bills can be submitted directly for reimbursement with the claim letters I've prepared.
Third, make sure to keep all original invoices and the MRI report handy, as the insurers may request copies.

If you have any questions, feel free to ask. Good luck with the surgery, Aarav!"""

    return briefing
