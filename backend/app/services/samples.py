from __future__ import annotations

from app.models.schemas import SampleInfo

SAMPLES: dict[str, dict[str, str]] = {
    "bank-recovery": {
        "label": "Bank Loan Recovery Notice",
        "file_name": "sample-bank-recovery-notice.txt",
        "category": "Banking",
        "description": "A SARFAESI-style demand notice with a 60-day timeline and auction warning.",
        "text": """From:
Bharat National Bank
Asset Reconstruction Branch, 4th Floor, Central Business District, Mumbai 400001

To,
Mr. Rohan Kumar Sharma
Flat 302, Shanti Residency, Andheri East, Mumbai 400069

Date: 05/11/2026
Reference: BNB/ARC/2026/44821
Loan Account No.: BNB-HL-998231

SUBJECT: DEMAND NOTICE UNDER SECTION 13(2) OF THE SECURITISATION AND RECONSTRUCTION OF FINANCIAL ASSETS AND ENFORCEMENT OF SECURITY INTEREST ACT, 2002 (SARFAESI ACT) - HOME LOAN ACCOUNT

Dear Sir,

This is to inform you that your home loan account bearing number BNB-HL-998231 has been classified as a Non-Performing Asset (NPA) due to non-payment of dues. As on 31/10/2026, the total outstanding amount payable by you is Rs. 42,75,630 (Rupees Forty-Two Lakh Seventy-Five Thousand Six Hundred Thirty only), inclusive of principal, interest and penal charges.

You are hereby called upon to pay the entire outstanding amount of Rs. 42,75,630 within 60 days from the date of receipt of this notice, failing which the Bank shall be entitled to take possession of the secured asset, being Flat 302, Shanti Residency, Andheri East, Mumbai 400069, and to sell or auction the same to recover its dues.

Please note that if you fail to comply, the Bank may initiate proceedings under Section 13(4) of the SARFAESI Act, 2002, including taking possession of the mortgaged property and publishing an e-auction notice. You may also be liable for additional interest, penal charges and legal costs. The guarantor, Mr. Suresh Sharma, shall also be liable for the outstanding dues.

You may make a representation or raise objections to the Authorised Officer within 45 days from the date of receipt of this notice along with supporting documents. No oral representation will be considered.

Please contact the undersigned for a statement of account and calculation of dues.

Yours faithfully,
Authorised Officer
Bharat National Bank
Asset Reconstruction Branch, Mumbai
""",
    },
    "cheque-bounce": {
        "label": "Cheque Dishonour Legal Notice",
        "file_name": "sample-cheque-dishonour-notice.txt",
        "category": "Cheque / NI Act",
        "description": "A Section 138 NI Act notice demanding payment within 15 days after cheque dishonour.",
        "text": """From:
M/s Verma Traders
Through Advocate Meera Nair, Advocate
Office: 12, Lawyer's Chambers, District Court Road, Pune 411001

To,
Mr. Amit Deshmukh
Plot 14, Sahyadri Nagar, Kothrud, Pune 411038

Date: 18/11/2026
Reference: VT/LEGAL/2026/117

SUBJECT: STATUTORY LEGAL NOTICE UNDER SECTION 138 OF THE NEGOTIABLE INSTRUMENTS ACT, 1881

Dear Sir,

Under instructions from and on behalf of my client, M/s Verma Traders, I hereby serve upon you the following legal notice:

1. That you purchased goods from my client on credit and, towards discharge of your legally enforceable debt of Rs. 2,50,000, issued cheque bearing No. 445612 dated 10/11/2026 drawn on Pune Cooperative Bank, Kothrud Branch, for a sum of Rs. 2,50,000 in favour of my client.

2. That the said cheque was presented for encashment on 12/11/2026 and was returned unpaid by the bank with the endorsement "Insufficient Funds" vide cheque return memo dated 12/11/2026. The bank intimation was received by my client on 13/11/2026.

3. That the said cheque was issued by you in discharge of a legally enforceable debt and you have deliberately failed to make payment despite repeated requests.

4. That you are hereby called upon to pay the sum of Rs. 2,50,000 along with interest within 15 days from the date of receipt of this notice, failing which my client shall be constrained to initiate criminal proceedings against you under Section 138 of the Negotiable Instruments Act, 1881, and you shall be liable for all costs and consequences.

5. That a copy of this notice is retained in my office for record and proof of service.

Please note that no fresh cheque should be issued and no partial payment should be made without obtaining legal advice.

Yours faithfully,
Advocate Meera Nair
Advocate for M/s Verma Traders
""",
    },
    "rent-eviction": {
        "label": "Rent / Eviction Notice",
        "file_name": "sample-rent-eviction-notice.txt",
        "category": "Rent & Property",
        "description": "A landlord's notice to vacate with rent arrears and a 15-day deadline.",
        "text": """From:
Mr. Rajesh Gupta
Owner, House No. 27, Sector 15, Gurugram, Haryana 122001

To,
Ms. Neha Verma
Tenant, House No. 27, Sector 15, Gurugram, Haryana 122001

Date: 20/11/2026
Reference: RG/TEN/2026/09

SUBJECT: NOTICE TO VACATE THE PREMISES AND PAY RENT ARREARS

Dear Madam,

I refer to the Rent Agreement dated 01/04/2025 under which you are occupying the ground floor of House No. 27, Sector 15, Gurugram, as a tenant at a monthly rent of Rs. 18,000.

You have failed to pay the rent for the months of August 2026, September 2026, October 2026 and November 2026. The total rent arrears as on the date of this notice are Rs. 72,000. Despite repeated oral requests and a written reminder dated 05/11/2026, you have not cleared the arrears.

You are hereby directed to pay the entire arrears of Rs. 72,000 and vacate the premises within 15 days from the receipt of this notice. If you fail to comply, I shall be constrained to take possession of the premises and initiate appropriate civil proceedings for eviction and recovery of rent and damages. You shall also be liable to pay penal interest at 18% per annum on the outstanding amount.

Please note that the security deposit of Rs. 36,000 will be adjusted only after deducting arrears and any damage to the property, as per the agreement.

Kindly hand over the keys to the premises and clear all utility dues at the time of vacating.

Yours faithfully,
Rajesh Gupta
Owner
""",
    },
}


def get_samples() -> list[SampleInfo]:
    return [
        SampleInfo(
            id=sample_id,
            label=data["label"],
            file_name=data["file_name"],
            category=data["category"],
            description=data["description"],
        )
        for sample_id, data in SAMPLES.items()
    ]


def get_sample(sample_id: str) -> dict[str, str] | None:
    return SAMPLES.get(sample_id)
