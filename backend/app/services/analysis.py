from __future__ import annotations

import logging
import re
from typing import Any

from pydantic import ValidationError

from app.config import Settings
from app.models.schemas import (
    CriticalDeadline,
    DocumentAnalysis,
    PartiesInvolved,
    RedFlag,
    RelevantIndianLaw,
    Source,
)
from app.prompts import (
    ANALYSIS_RESPONSE_SCHEMA,
    SYSTEM_GUARDRAILS,
    build_analysis_prompt,
)
from app.rag.index import CorpusManager
from app.services.gemini import GeminiClient, LLMError
from app.services.retrieval import search_law_chunks, source_from_chunk
from app.utils import dedupe_preserve, find_section_numbers, safe_json_loads

logger = logging.getLogger("wakeelsaab.analysis")

DISCLAIMER = "Educational information only; consult an enrolled advocate before taking legal action."

MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december|"
    "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)

DATE_PATTERNS = [
    re.compile(r"\b\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}\b"),
    re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTHS})\.?,?\s+\d{{4}}\b", re.IGNORECASE),
    re.compile(rf"\b(?:{MONTHS})\.?\s+\d{{1,2}},?\s+\d{{4}}\b", re.IGNORECASE),
]
RELATIVE_PATTERNS = [
    re.compile(
        r"\bwithin\s+(?:\d+|one|two|three|seven|ten|fourteen|fifteen|twenty|thirty|forty|forty-five|sixty|ninety)\s+"
        r"(?:working\s+|calendar\s+|business\s+)?(?:days?|hours?|weeks?|months?)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bon\s+or\s+before\s+[^.,;\n]{4,40}", re.IGNORECASE),
    re.compile(r"\bnot\s+later\s+than\s+[^.,;\n]{4,40}", re.IGNORECASE),
]
AMOUNT_RE = re.compile(
    r"(?:Rs\.?|INR|₹)\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:lakh|lakhs|lac|crore|thousand))?",
    re.IGNORECASE,
)

DOC_TYPE_RULES: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("cheque", "check", "dishonour", "dishonor", "138"),
        "Cheque Dishonour / Section 138 NI Act Notice",
        "HIGH",
    ),
    (
        ("sarfaesi", "e-auction", "auction", "npa", "recovery notice", "loan account", "willful defaulter"),
        "Bank Loan Recovery / SARFAESI Notice",
        "HIGH",
    ),
    (
        ("eviction", "vacate", "evict", "tenancy", "landlord", "rent arrears", "lease deed"),
        "Rent / Eviction Notice",
        "HIGH",
    ),
    (
        ("summons", "suit no", "case no", "civil suit", "appear before", "plaint"),
        "Court Summons / Civil Suit Notice",
        "HIGH",
    ),
    (
        ("first information report", "fir", "police station", "station house officer", "bnss", "cognizable"),
        "Police Notice / FIR-related Document",
        "HIGH",
    ),
    (
        ("divorce", "judicial separation", "matrimonial", "hindu marriage", "maintenance", "restoration of conjugal"),
        "Matrimonial / Maintenance Notice",
        "MEDIUM",
    ),
    (
        ("consumer complaint", "consumer forum", "deficiency in service", "defective product", "unfair trade"),
        "Consumer Complaint / Consumer Notice",
        "MEDIUM",
    ),
    (
        ("right to information", "rti", "public information officer", "first appellate authority"),
        "RTI Application / Reply",
        "LOW",
    ),
    (
        ("termination", "dismissal", "salary dues", "employer", "employee", "resignation"),
        "Employment / Termination Notice",
        "MEDIUM",
    ),
    (
        ("sale deed", "property", "registry", "possession", "title deed", "encumbrance"),
        "Property / Title Document",
        "MEDIUM",
    ),
    (
        ("agreement", "contract", "memorandum of understanding", "mou", "indemnity"),
        "Agreement / Contract",
        "MEDIUM",
    ),
    (
        ("legal notice", "notice", "demand notice"),
        "Legal Notice",
        "MEDIUM",
    ),
]


def _t(language: str, en: str, hi: str, hinglish: str) -> str:
    if language == "hi":
        return hi
    if language == "hinglish":
        return hinglish
    return en


def detect_document_type(text: str) -> tuple[str, str]:
    lower = text.lower()
    scores: list[tuple[int, str, str]] = []
    for keywords, doc_type, urgency in DOC_TYPE_RULES:
        hits = sum(1 for kw in keywords if kw in lower)
        if hits:
            scores.append((hits, doc_type, urgency))
    if scores:
        scores.sort(key=lambda item: item[0], reverse=True)
        doc_type = scores[0][1]
        urgency = scores[0][2]
    else:
        doc_type = "Legal Document / Notice"
        urgency = "MEDIUM"
    if any(term in lower for term in ("arrest", "immediate", "e-auction", "auction", "vacate", "warrant")):
        urgency = "HIGH"
    return doc_type, urgency


def _extract_deadlines(text: str, language: str) -> list[CriticalDeadline]:
    found: list[CriticalDeadline] = []
    seen: set[str] = set()
    sentences = re.split(r"(?<=[.!?।])\s+|\n+", text)

    def add(value: str, sentence: str) -> None:
        key = value.strip().lower()
        if not key or key in seen:
            return
        seen.add(key)
        action = sentence.strip()
        if len(action) > 240:
            action = action[:237].rstrip() + "…"
        prefix = _t(language, "Document mentions: ", "दस्तावेज़ में उल्लेख: ", "Document mein likha hai: ")
        found.append(
            CriticalDeadline(
                date_or_timeframe=value.strip(),
                action_required=prefix + (action or value.strip()),
            )
        )

    for sentence in sentences:
        if not sentence.strip():
            continue
        for pattern in DATE_PATTERNS:
            for match in pattern.finditer(sentence):
                add(match.group(0), sentence)
        for pattern in RELATIVE_PATTERNS:
            for match in pattern.finditer(sentence):
                add(match.group(0), sentence)
        if len(found) >= 6:
            break
    return found[:6]


def _extract_parties(text: str, language: str) -> PartiesInvolved:
    lines = [line.strip(" \t:,-") for line in text.splitlines() if line.strip()]
    sender = ""
    recipient = ""
    for idx, line in enumerate(lines):
        lower = line.lower()
        if not sender and lower.startswith(("from:", "issued by", "sender:", "authority:")):
            sender = line.split(":", 1)[1].strip() if ":" in line else line
            if not sender and idx + 1 < len(lines):
                sender = lines[idx + 1]
        if not recipient and lower.startswith(("to:", "to,", "addressed to", "recipient:", "dear sir", "dear madam")):
            if ":" in line:
                recipient = line.split(":", 1)[1].strip()
            elif lower.startswith("to,") or lower.startswith("to:"):
                recipient = lines[idx + 1] if idx + 1 < len(lines) else line
            else:
                recipient = line
    if not sender:
        lower = text.lower()
        if any(k in lower for k in ("bank", "financial institution", "lender", "nbfc")):
            sender = _t(language, "Bank / Financial Institution", "बैंक / वित्तीय संस्थान", "Bank / Financial Institution")
        elif "landlord" in lower or "lessor" in lower:
            sender = _t(language, "Landlord / Lessor", "मकान मालिक / पट्टादाता", "Landlord / Lessor")
        elif "court" in lower:
            sender = _t(language, "Court / Authority", "न्यायालय / प्राधिकरण", "Court / Authority")
        elif "advocate" in lower or "lawyer" in lower:
            sender = _t(language, "Advocate on behalf of sender", "भेजने वाले की ओर से अधिवक्ता", "Sender ki taraf se Advocate")
    if not recipient:
        lower = text.lower()
        if "tenant" in lower or "lessee" in lower:
            recipient = _t(language, "Tenant / Lessee", "किरायेदार / पट्टाकर्ता", "Tenant / Lessee")
        elif "borrower" in lower or "guarantor" in lower:
            recipient = _t(language, "Borrower / Guarantor", "उधारकर्ता / गारंटर", "Borrower / Guarantor")
        elif "employee" in lower:
            recipient = _t(language, "Employee", "कर्मचारी", "Employee")
    def shorten(value: str) -> str:
        value = " ".join(value.split())
        return value[:120] + ("…" if len(value) > 120 else "")
    return PartiesInvolved(
        sender=shorten(sender) or _t(language, "Not clearly stated", "स्पष्ट नहीं है", "Clearly nahi likha hai"),
        recipient=shorten(recipient) or _t(language, "Not clearly stated", "स्पष्ट नहीं है", "Clearly nahi likha hai"),
    )


RED_FLAG_RULES: list[dict[str, Any]] = [
    {
        "triggers": ("arrest", "warrant", "detention", "custody"),
        "severity": "HIGH",
        "title": ("Risk of arrest / coercive action mentioned", "गिरफ्तारी / दंडात्मक कार्रवाई का उल्लेख", "Arrest / coercive action ka mention hai"),
        "explanation": (
            "The document refers to arrest or coercive action. Do not ignore it; contact an advocate immediately and check the exact legal basis.",
            "दस्तावेज़ में गिरफ्तारी या दंडात्मक कार्रवाई का ज़िक्र है। इसे नज़रअंदाज़ न करें; तुरंत वकील से संपर्क करें और सटीक कानूनी आधार जांचें।",
            "Document mein arrest ya coercive action ka zikr hai. Isko ignore na karein; turant advocate se baat karein aur exact legal basis check karein.",
        ),
    },
    {
        "triggers": ("vacate", "eviction", "hand over possession", "take possession", "forcible possession"),
        "severity": "HIGH",
        "title": ("Possession / eviction demand", "कब्ज़ा / बेदखली की मांग", "Possession / eviction ki demand"),
        "explanation": (
            "The sender is demanding possession or vacation of the property. Eviction usually requires a lawful process; verify the notice and state rent rules before acting.",
            "भेजने वाला संपत्ति खाली करने या कब्ज़ा देने की मांग कर रहा है। बेदखली के लिए आम तौर पर कानूनी प्रक्रिया ज़रूरी है; कार्रवाई से पहले नोटिस और राज्य के किराया नियम जांचें।",
            "Sender property khali karne ya possession dene ki demand kar raha hai. Eviction ke liye usually legal process chahiye; action se pehle notice aur state rent rules verify karein.",
        ),
    },
    {
        "triggers": ("auction", "e-auction", "sale of mortgaged", "forfeiture", "forfeit"),
        "severity": "HIGH",
        "title": ("Auction / forfeiture risk", "नीलामी / ज़ब्ती का जोखिम", "Auction / forfeiture ka risk"),
        "explanation": (
            "The document warns about auction, sale, or forfeiture of property or money. Check the timeline and the exact clause or statutory notice relied on.",
            "दस्तावेज़ संपत्ति या पैसे की नीलामी, बिक्री या ज़ब्ती की चेतावनी देता है। समय-सीमा और संबंधित धारा/नोटिस की जांच करें।",
            "Document property ya paise ki auction, sale ya forfeiture ki warning deta hai. Timeline aur exact clause/statutory notice check karein.",
        ),
    },
    {
        "triggers": ("admit liability", "acknowledge the debt", "confession", "admit the claim", "unconditional apology"),
        "severity": "HIGH",
        "title": ("Admission of liability requested", "देनदारी स्वीकारने को कहा गया", "Liability admit karne ko kaha gaya hai"),
        "explanation": (
            "Do not sign or send any admission of liability without legal review. A written admission can be used against you later.",
            "कानूनी समीक्षा के बिना देनदारी स्वीकार करने वाला कोई भी दस्तावेज़ न भेजें और न हस्ताक्षर करें। लिखित स्वीकृति बाद में आपके खिलाफ इस्तेमाल हो सकती है।",
            "Legal review ke bina liability admit karne wala koi bhi document na bhejein aur na sign karein. Written admission baad mein aapke against use ho sakta hai.",
        ),
    },
    {
        "triggers": ("blank cheque", "blank signed", "security cheque", "undated cheque"),
        "severity": "HIGH",
        "title": ("Blank / security cheque mentioned", "खाली / सिक्योरिटी चेक का ज़िक्र", "Blank / security cheque ka mention"),
        "explanation": (
            "Handing over blank or undated signed cheques is risky. Record exactly what was agreed and take legal advice before providing any cheque.",
            "खाली या बिना तारीख वाले हस्ताक्षरित चेक देना जोखिम भरा है। जो सहमति हुई हो उसे लिखित में दर्ज करें और चेक देने से पहले वकील से सलाह लें।",
            "Blank ya undated signed cheque dena risky hai. Jo agreement hui hai use written mein record karein aur cheque dene se pehle legal advice lein.",
        ),
    },
    {
        "triggers": ("guarantor", "personal guarantee", "co-borrower", "co borrower"),
        "severity": "HIGH",
        "title": ("Personal guarantee / guarantor liability", "व्यक्तिगत गारंटी / गारंटर देनदारी", "Personal guarantee / guarantor liability"),
        "explanation": (
            "A guarantor can be pursued for the debt. Verify the guarantee documents and whether proper notice was given.",
            "गारंटर से भी कर्ज की वसूली की जा सकती है। गारंटी दस्तावेज़ और नोटिस की वैधता की जांच करें।",
            "Guarantor se bhi debt recover kiya ja sakta hai. Guarantee documents aur notice ki validity check karein.",
        ),
    },
    {
        "triggers": ("within 7 days", "within seven days", "within 3 days", "within 24 hours", "immediately", "forthwith", "within 48 hours"),
        "severity": "HIGH",
        "title": ("Very short response deadline", "बहुत कम जवाब देने की समय-सीमा", "Bahut short response deadline"),
        "explanation": (
            "A very short deadline is mentioned. Count the days from receipt of the notice and contact an advocate urgently; do not ignore the date.",
            "बहुत कम समय-सीमा दी गई है। नोटिस मिलने की तारीख से दिन गिनें और तुरंत वकील से संपर्क करें; तारीख को अनदेखा न करें।",
            "Bahut short deadline di gayi hai. Notice milne ki date se days count karein aur turant advocate se contact karein; date ignore na karein.",
        ),
    },
    {
        "triggers": ("section 138", "cheque dishonour", "cheque bounce", "dishonour of cheque", "dishonor of cheque"),
        "severity": "MEDIUM",
        "title": ("Cheque dishonour notice - criminal complaint risk", "चेक अनादरण नोटिस - आपराधिक शिकायत का जोखिम", "Cheque dishonour notice - criminal complaint ka risk"),
        "explanation": (
            "A dishonoured cheque can lead to a criminal complaint under Section 138 of the Negotiable Instruments Act, 1881 if the statutory timeline is not followed. Respond in writing and get legal advice.",
            "अनादृत चेक पर नेगोशिएबल इंस्ट्रूमेंट्स अधिनियम, 1881 की धारा 138 के तहत आपराधिक शिकायत हो सकती है यदि कानूनी समय-सीमा का पालन न हो। लिखित जवाब दें और वकील से सलाह लें।",
            "Dishonoured cheque par Negotiable Instruments Act, 1881 ki Section 138 ke tahat criminal complaint ho sakti hai agar statutory timeline follow na ho. Written reply dein aur advocate se salah lein.",
        ),
    },
    {
        "triggers": ("penalty", "penal charges", "interest @", "interest at", "late fee", "compound interest", "additional interest"),
        "severity": "MEDIUM",
        "title": ("Interest / penalty charges", "ब्याज / दंड शुल्क", "Interest / penalty charges"),
        "explanation": (
            "The document claims interest or penalty charges. Ask for a written statement of the calculation and check whether the rate is permitted by the agreement and applicable law.",
            "दस्तावेज़ में ब्याज या दंड शुल्क का दावा है। गणना का लिखित विवरण मांगें और जांचें कि दर समझौते व लागू कानून के अनुसार है या नहीं।",
            "Document mein interest ya penalty charges ka claim hai. Calculation ka written statement maangein aur check karein ki rate agreement aur applicable law ke hisaab se hai ya nahi.",
        ),
    },
    {
        "triggers": ("indemnity", "indemnify", "waive", "waiver", "relinquish", "no claim"),
        "severity": "MEDIUM",
        "title": ("Rights may be waived / indemnity clause", "अधिकार छोड़ने / क्षतिपूर्ति का प्रावधान", "Rights waive / indemnity clause"),
        "explanation": (
            "The document may require you to waive rights or indemnify the other side. Read this clause carefully with an advocate before agreeing.",
            "दस्तावेज़ में आपसे अधिकार छोड़ने या दूसरे पक्ष को क्षतिपूर्ति देने की मांग हो सकती है। सहमति से पहले यह प्रावधान वकील के साथ ध्यान से पढ़ें।",
            "Document mein aapse rights waive karne ya dusre party ko indemnify karne ki demand ho sakti hai. Agree karne se pehle ye clause advocate ke saath dhyan se padhein.",
        ),
    },
    {
        "triggers": ("exclusive jurisdiction", "jurisdiction of", "arbitration", "arbitrator"),
        "severity": "MEDIUM",
        "title": ("Jurisdiction / arbitration clause", "क्षेत्राधिकार / मध्यस्थता प्रावधान", "Jurisdiction / arbitration clause"),
        "explanation": (
            "The document refers to a specific court's jurisdiction or arbitration. This can affect where and how you can raise your grievance; verify it with an advocate.",
            "दस्तावेज़ किसी विशेष न्यायालय के क्षेत्राधिकार या मध्यस्थता का ज़िक्र करता है। यह प्रभावित कर सकता है कि आप कहाँ और कैसे शिकायत कर सकते हैं; वकील से जांच करें।",
            "Document kisi specific court ke jurisdiction ya arbitration ka zikr karta hai. Ye affect kar sakta hai ki aap kahan aur kaise grievance raise kar sakte hain; advocate se verify karein.",
        ),
    },
]


def _extract_red_flags(text: str, language: str) -> list[RedFlag]:
    lower = text.lower()
    flags: list[RedFlag] = []
    for rule in RED_FLAG_RULES:
        if any(trigger in lower for trigger in rule["triggers"]):
            title = _t(language, *rule["title"])
            explanation = _t(language, *rule["explanation"])
            flags.append(RedFlag(clause_or_issue=title, explanation=explanation, severity=rule["severity"]))
        if len(flags) >= 5:
            break
    amounts = AMOUNT_RE.findall(text)
    if amounts and not any(
        any(word in f.clause_or_issue.lower() for word in ("amount", "payment", "राशि", "भुगतान"))
        for f in flags
    ):
        unique_amounts = dedupe_preserve(amounts)[:3]
        flags.insert(
            0,
            RedFlag(
                clause_or_issue=_t(
                    language,
                    "Monetary demand: " + ", ".join(unique_amounts),
                    "धनराशि की मांग: " + ", ".join(unique_amounts),
                    "Paise ki demand: " + ", ".join(unique_amounts),
                ),
                explanation=_t(
                    language,
                    "The document demands payment. Verify the amount, the calculation, and whether you have acknowledged the debt in writing.",
                    "दस्तावेज़ में भुगतान की मांग है। राशि, गणना और क्या आपने लिखित में देनदारी स्वीकार की है, इसे जांचें।",
                    "Document mein payment ki demand hai. Amount, calculation aur kya aapne written mein debt acknowledge kiya hai, ye verify karein.",
                ),
                severity="HIGH" if any("within" in s.lower() for s in RELATIVE_PATTERNS[0].findall(text)) else "MEDIUM",
            ),
        )
    return flags[:6]


def _extract_key_sentence(text: str) -> str:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", text) if s.strip()]
    for sentence in sentences:
        lower = sentence.lower()
        if any(
            word in lower
            for word in ("pay", "payment", "reply", "vacate", "appear", "comply", "furnish", "deposit", "refund", "produce")
        ):
            if 20 <= len(sentence) <= 320:
                return sentence
    return sentences[0][:260] if sentences else ""


def _build_mock_summary(text: str, doc_type: str, language: str, parties: PartiesInvolved) -> str:
    key = _extract_key_sentence(text)
    amounts = dedupe_preserve(AMOUNT_RE.findall(text))[:2]
    if language == "hi":
        parts = [f"यह दस्तावेज़ एक '{doc_type}' प्रतीत होता है।"]
        parts.append(f"भेजने वाला: {parties.sender}; प्राप्तकर्ता: {parties.recipient}।")
        if amounts:
            parts.append("दस्तावेज़ में उल्लिखित राशि: " + ", ".join(amounts) + "।")
        if key:
            parts.append(f"मुख्य मांग/सूचना: {key}")
        parts.append("यह केवल सरल भाषा में सारांश है; कार्रवाई से पहले दस्तावेज़ की मूल प्रति और वकील से पुष्टि करें।")
        return " ".join(parts)
    if language == "hinglish":
        parts = [f"Ye document ek '{doc_type}' lagta hai."]
        parts.append(f"Sender: {parties.sender}; Recipient: {parties.recipient}.")
        if amounts:
            parts.append("Document mein amount: " + ", ".join(amounts) + ".")
        if key:
            parts.append(f"Main demand/point: {key}")
        parts.append("Ye sirf simple bhasha mein summary hai; action lene se pehle original document aur advocate se verify karein.")
        return " ".join(parts)
    parts = [f"This document appears to be a {doc_type}."]
    parts.append(f"Sender/authority: {parties.sender}; recipient: {parties.recipient}.")
    if amounts:
        parts.append("Amount(s) mentioned: " + ", ".join(amounts) + ".")
    if key:
        parts.append(f"Key demand or statement: {key}")
    parts.append("This is a plain-language summary only; verify the original document and consult an advocate before acting.")
    return " ".join(parts)


def _mock_checklist(doc_type: str, language: str) -> list[str]:
    common_en = [
        "Keep the original document, envelope, and proof of receipt safely; make scanned copies.",
        "Note every date and deadline in a calendar and count days from the date you received the document.",
        "Do not ignore the notice or deadline; if you dispute it, send a written reply with proof of delivery.",
        "Collect supporting documents (agreement, receipts, bank statements, messages, IDs) before meeting an advocate.",
        "Verify whether any state-specific rules (rent control, stamp duty, court fees, police procedure) apply.",
        "Consult an enrolled advocate before signing any admission, settlement, or reply.",
    ]
    common_hi = [
        "मूल दस्तावेज़, लिफ़ाफ़ा और प्राप्ति का प्रमाण सुरक्षित रखें; स्कैन कॉपी बनाएं।",
        "हर तारीख और समय-सीमा कैलेंडर में नोट करें और दस्तावेज़ मिलने की तारीख से दिन गिनें।",
        "नोटिस या समय-सीमा को अनदेखा न करें; विवाद हो तो डाक/प्रमाण के साथ लिखित जवाब भेजें।",
        "वकील से मिलने से पहले संबंधित दस्तावेज़ (समझौता, रसीदें, बैंक स्टेटमेंट, संदेश, पहचान पत्र) इकट्ठा करें।",
        "जांचें कि राज्य-विशेष नियम (किराया नियंत्रण, स्टांप ड्यूटी, कोर्ट फीस, पुलिस प्रक्रिया) लागू होते हैं या नहीं।",
        "कोई भी स्वीकृति, समझौता या जवाब हस्ताक्षर/भेजने से पहले पंजीकृत वकील से सलाह लें।",
    ]
    common_hing = [
        "Original document, envelope aur receipt proof safely rakhein; scanned copies banayein.",
        "Har date aur deadline calendar mein note karein aur document milne ki date se days count karein.",
        "Notice ya deadline ignore na karein; dispute ho to written reply proof of delivery ke saath bhejein.",
        "Advocate se milne se pehle related documents (agreement, receipts, bank statements, messages, ID) collect karein.",
        "Check karein ki state-specific rules (rent control, stamp duty, court fees, police procedure) apply hote hain ya nahi.",
        "Koi bhi admission, settlement ya reply sign/bhejne se pehle enrolled advocate se salah lein.",
    ]
    extra_en: list[str] = []
    extra_hi: list[str] = []
    extra_hing: list[str] = []
    lower = doc_type.lower()
    if "cheque" in lower:
        extra_en.append("For a cheque dishonour notice, preserve the cheque return memo and bank intimation; do not make a fresh payment without legal advice.")
        extra_hi.append("चेक अनादरण नोटिस में चेक रिटर्न मेमो और बैंक सूचना सुरक्षित रखें; वकील की सलाह के बिना नया भुगतान न करें।")
        extra_hing.append("Cheque dishonour notice mein cheque return memo aur bank intimation sambhal ke rakhein; legal advice ke bina fresh payment na karein.")
    elif "bank" in lower or "sarfaesi" in lower:
        extra_en.append("Ask the bank in writing for the notice, account statement, and calculation; verify the SARFAESI timeline and your right to representation.")
        extra_hi.append("बैंक से नोटिस, खाता विवरण और गणना लिखित में मांगें; SARFAESI समय-सीमा और अपने प्रतिनिधित्व के अधिकार की जांच करें।")
        extra_hing.append("Bank se notice, account statement aur calculation written mein maangein; SARFAESI timeline aur representation right verify karein.")
    elif "rent" in lower or "eviction" in lower:
        extra_en.append("Review the rent agreement, rent receipts, and applicable state Rent Control Act; do not vacate or hand over possession without legal advice.")
        extra_hi.append("किरायानामा, किराये की रसीदें और लागू राज्य किराया नियंत्रण अधिनियम देखें; वकील की सलाह के बिना घर खाली या कब्ज़ा न दें।")
        extra_hing.append("Rent agreement, rent receipts aur applicable state Rent Control Act check karein; legal advice ke bina house khali ya possession na dein.")
    elif "summons" in lower or "court" in lower:
        extra_en.append("Check the court name, case number, and appearance date; engage an advocate promptly and do not skip the hearing.")
        extra_hi.append("न्यायालय का नाम, केस नंबर और पेशी की तारीख जांचें; समय पर वकील नियुक्त करें और सुनवाई न छोड़ें।")
        extra_hing.append("Court ka naam, case number aur appearance date check karein; time par advocate engage karein aur hearing skip na karein.")
    elif "rti" in lower:
        extra_en.append("If a reply is delayed or missing, check the RTI Act timeline and the first-appeal route to the appellate authority.")
        extra_hi.append("जवाब देर से आए या न आए तो RTI अधिनियम की समय-सीमा और प्रथम अपील की प्रक्रिया जांचें।")
        extra_hing.append("Reply late aaye ya na aaye to RTI Act timeline aur first appeal route check karein.")
    elif "police" in lower or "fir" in lower:
        extra_en.append("Keep a copy of the FIR/complaint receipt and note the police station and case details; you can seek legal advice on bail or anticipatory bail if needed.")
        extra_hi.append("FIR/शिकायत की रसीद की कॉपी रखें और थाना व केस विवरण नोट करें; ज़रूरत पर जमानत या अग्रिम जमानत पर वकील से सलाह लें।")
        extra_hing.append("FIR/complaint receipt ki copy rakhein aur police station aur case details note karein; zarurat par bail ya anticipatory bail par advocate se salah lein.")
    if language == "hi":
        return common_hi + extra_hi
    if language == "hinglish":
        return common_hing + extra_hing
    return common_en + extra_en


def _verify_law_reference(law: RelevantIndianLaw, evidence_text: str, valid_source_ids: set[str]) -> bool:
    if law.source_id and law.source_id in valid_source_ids:
        return True
    sections = find_section_numbers(law.act_and_section)
    if sections:
        return any(section.lower() in evidence_text.lower() for section in sections)
    act_text = law.act_and_section.lower()
    tokens = [t for t in re.findall(r"[a-z]{4,}", act_text)]
    if not tokens:
        return False
    return all(token in evidence_text.lower() for token in tokens[:2])


def _mock_laws(sources: list[Source], language: str, limit: int = 4) -> list[RelevantIndianLaw]:
    laws: list[RelevantIndianLaw] = []
    seen: set[str] = set()
    for idx, source in enumerate(sources):
        if source.source_type != "statute":
            continue
        label = source.act_name or source.title
        if source.section:
            label = f"Section {source.section}, {source.act_name}"
        key = label.lower()
        if key in seen:
            continue
        seen.add(key)
        status_note = ""
        if source.status == "repealed":
            status_note = _t(
                language,
                " This is an older law replaced from 1 July 2024; check the corresponding current provision.",
                " यह पुराना कानून है जिसे 1 जुलाई 2024 से बदला गया है; संबंधित वर्तमान प्रावधान जांचें।",
                " Ye purana law hai jo 1 July 2024 se replace hua hai; corresponding current provision check karein.",
            )
        laws.append(
            RelevantIndianLaw(
                act_and_section=label,
                context=source.snippet[:260] + ("…" if len(source.snippet) > 260 else "") + status_note,
                source_id=f"S{idx + 1}",
            )
        )
        if len(laws) >= limit:
            break
    if not laws:
        for idx, source in enumerate(sources[:3]):
            laws.append(
                RelevantIndianLaw(
                    act_and_section=source.title,
                    context=source.snippet[:260],
                    source_id=f"S{idx + 1}",
                )
            )
    return laws


def build_retrieval_query(text: str, doc_type: str) -> str:
    excerpt = " ".join(text[:2200].split())
    return f"{doc_type} India law {excerpt}"


def mock_analysis(text: str, language: str, sources: list[Source]) -> DocumentAnalysis:
    doc_type, urgency = detect_document_type(text)
    deadlines = _extract_deadlines(text, language)
    if deadlines and urgency == "LOW":
        urgency = "MEDIUM"
    parties = _extract_parties(text, language)
    summary = _build_mock_summary(text, doc_type, language, parties)
    red_flags = _extract_red_flags(text, language)
    laws = _mock_laws(sources, language)
    checklist = _mock_checklist(doc_type, language)
    return DocumentAnalysis(
        document_type=doc_type,
        urgency_level=urgency,  # type: ignore[arg-type]
        plain_summary=summary,
        parties_involved=parties,
        critical_deadlines=deadlines,
        red_flags=red_flags,
        relevant_indian_laws=laws,
        next_steps_checklist=checklist,
        disclaimer=DISCLAIMER,
    )


def _sanitize_analysis(analysis: DocumentAnalysis, text: str, language: str) -> DocumentAnalysis:
    analysis.disclaimer = DISCLAIMER
    analysis.critical_deadlines = analysis.critical_deadlines[:6]
    analysis.red_flags = analysis.red_flags[:6]
    analysis.next_steps_checklist = dedupe_preserve(analysis.next_steps_checklist)[:8]
    if not analysis.plain_summary.strip():
        parties = _extract_parties(text, language)
        analysis.plain_summary = _build_mock_summary(text, analysis.document_type, language, parties)
    if not analysis.document_type.strip():
        analysis.document_type, _ = detect_document_type(text)
    if analysis.urgency_level not in ("HIGH", "MEDIUM", "LOW"):
        analysis.urgency_level = "MEDIUM"
    return analysis


async def analyze_document(
    *,
    text: str,
    file_name: str,
    language: str,
    corpus: CorpusManager,
    gemini: GeminiClient,
    settings: Settings,
) -> tuple[DocumentAnalysis, list[Source], list[dict], str]:
    """Return (analysis, sources, raw_retrieval_results, mode_used)."""
    heuristic_type, _ = detect_document_type(text)
    query = build_retrieval_query(text, heuristic_type)
    results = await search_law_chunks(
        corpus,
        query,
        k=settings.retrieval_top_k,
        language=language if language in ("en", "hi") else None,
        min_score=0.0,
        gemini=gemini,
    )
    sources = [
        source_from_chunk(item["chunk"], score=item["score"]) for item in results
    ]

    if gemini.live:
        prompt = build_analysis_prompt(
            document_text=text[:26000],
            file_name=file_name,
            language=language,
            sources=results,
        )
        try:
            raw = await gemini.generate_json(
                prompt,
                schema=ANALYSIS_RESPONSE_SCHEMA,
                system=SYSTEM_GUARDRAILS,
                temperature=0.2,
                max_tokens=4096,
            )
            parsed = safe_json_loads(raw)
            if parsed:
                analysis = DocumentAnalysis.model_validate(parsed)
                analysis = _sanitize_analysis(analysis, text, language)
                evidence = text + "\n" + "\n".join(
                    item["chunk"].get("text", "") for item in results
                )
                valid_ids = {f"S{i + 1}" for i in range(len(sources))}
                verified: list[RelevantIndianLaw] = []
                for law in analysis.relevant_indian_laws:
                    if _verify_law_reference(law, evidence, valid_ids):
                        verified.append(law)
                if not verified:
                    verified = _mock_laws(sources, language)
                analysis.relevant_indian_laws = verified[:6]
                if not analysis.critical_deadlines:
                    analysis.critical_deadlines = _extract_deadlines(text, language)
                if not analysis.red_flags:
                    analysis.red_flags = _extract_red_flags(text, language)
                return analysis, sources, results, "live"
            logger.warning("Gemini returned unparseable analysis JSON; using retrieval preview.")
        except (LLMError, ValidationError, ValueError) as exc:
            logger.warning("Live analysis failed; falling back to retrieval preview: %s", exc)

    return mock_analysis(text, language, sources), sources, results, "mock"
