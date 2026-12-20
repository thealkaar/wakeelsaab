from __future__ import annotations

import logging
import re
from typing import Any

from app.config import Settings
from app.models.schemas import DocumentAnalysis, DraftResponse, Source
from app.prompts import SYSTEM_GUARDRAILS, build_draft_prompt
from app.rag.index import CorpusManager
from app.services.gemini import GeminiClient, LLMError
from app.services.retrieval import search_law_chunks, source_from_chunk
from app.services.sessions import DocumentSession

logger = logging.getLogger("wakeelsaab.draft")

DRAFT_DISCLAIMER = (
    "Educational template only. Review all facts and consult an enrolled advocate before signing or sending."
)
PLACEHOLDER_RE = re.compile(r"\[[^\[\]\n]{2,80}\]")

DRAFT_TYPES = [
    "Reply to Legal Notice",
    "Reply to Bank Recovery Notice",
    "Rent / Eviction Reply",
    "Cheque Bounce Reply (Section 138 NI Act)",
    "RTI Application",
    "Consumer Complaint",
    "Police Complaint / Representation",
    "General Legal Request",
]


def _t(language: str, en: str, hi: str, hinglish: str) -> str:
    if language == "hi":
        return hi
    if language == "hinglish":
        return hinglish
    return en


def _extract_placeholders(content: str) -> list[str]:
    seen: list[str] = []
    for match in PLACEHOLDER_RE.findall(content):
        if match not in seen:
            seen.append(match)
    return seen


def _context_line(analysis: DocumentAnalysis | None, language: str) -> str:
    if analysis is None:
        return ""
    return _t(
        language,
        f"\nReference: {analysis.document_type}. Parties: {analysis.parties_involved.sender} -> {analysis.parties_involved.recipient}.\n",
        f"\nसंदर्भ: {analysis.document_type}। पक्ष: {analysis.parties_involved.sender} -> {analysis.parties_involved.recipient}।\n",
        f"\nReference: {analysis.document_type}. Parties: {analysis.parties_involved.sender} -> {analysis.parties_involved.recipient}.\n",
    )


def _template_kind(draft_type: str) -> str:
    lower = draft_type.lower()
    if "rti" in lower or "right to information" in lower:
        return "rti"
    if "consumer" in lower:
        return "consumer"
    if "police" in lower or "fir" in lower:
        return "police"
    if "cheque" in lower or "138" in lower:
        return "cheque"
    if "rent" in lower or "evict" in lower or "tenant" in lower or "landlord" in lower:
        return "rent"
    if "bank" in lower or "sarfaesi" in lower or "recovery" in lower or "loan" in lower:
        return "bank"
    if "notice" in lower or "reply" in lower:
        return "reply"
    return "general"


def build_mock_draft(
    draft_type: str,
    language: str,
    analysis: DocumentAnalysis | None,
) -> DraftResponse:
    kind = _template_kind(draft_type)
    context = _context_line(analysis, language)

    if kind == "rti":
        if language == "hi":
            content = f"""दिनांक: [दिनांक]

प्रति,
लोक सूचना अधिकारी (Public Information Officer),
[विभाग / कार्यालय का नाम और पता]

विषय: सूचना का अधिकार अधिनियम, 2005 के अंतर्गत सूचना प्राप्त करने हेतु आवेदन

महोदय / महोदया,

सूचना का अधिकार अधिनियम, 2005 की धारा 6 के अंतर्गत, मैं निम्नलिखित सूचना प्राप्त करना चाहता/चाहती हूँ:
1. [आप जो सूचना चाहते हैं, उसे स्पष्ट रूप से लिखें - दस्तावेज़ का नाम, अवधि, विभाग आदि]
2. [अतिरिक्त बिंदु, यदि कोई हो]

कृपया यह सूचना निर्धारित समय-सीमा के भीतर [डाक पता / ईमेल] पर भेजने की कृपा करें। निर्धारित शुल्क संलग्न है / ऑनलाइन जमा किया गया है।

यदि सूचना देने से इनकार किया जाता है, तो कृपया अस्वीकृति के कारण और प्रथम अपील की जानकारी दें।

भवदीय,
[आपका पूरा नाम]
[पता]
[मोबाइल नंबर / ईमेल]
[हस्ताक्षर]
"""
        elif language == "hinglish":
            content = f"""Date: [DATE]

To,
Public Information Officer,
[Department / Office Name and Address]

Subject: Application for information under the Right to Information Act, 2005

Respected Sir/Madam,

Under Section 6 of the Right to Information Act, 2005, I request the following information:
1. [Jo information chahiye use clearly likhein - document name, period, department etc.]
2. [Additional point, if any]

Please provide the information within the statutory time limit at [POSTAL ADDRESS / EMAIL]. The prescribed fee is enclosed / paid online.

If the information is refused, please state the reasons and the details for filing a first appeal.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
[SIGNATURE]
"""
        else:
            content = f"""Date: [DATE]

To,
The Public Information Officer,
[Department / Office Name and Address]

Subject: Application for information under the Right to Information Act, 2005

Respected Sir/Madam,

Under Section 6 of the Right to Information Act, 2005, I request the following information:
1. [Clearly describe the information sought - document name, period, department, etc.]
2. [Additional point, if any]

Please provide the information within the statutory time limit at [POSTAL ADDRESS / EMAIL]. The prescribed fee is enclosed / paid online.

If the information is refused, please state the reasons and the details for filing a first appeal.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
[SIGNATURE]
"""
        title = "RTI Application Template"

    elif kind == "consumer":
        if language == "hi":
            content = f"""दिनांक: [दिनांक]

प्रति,
[उपभोक्ता आयोग / विपरीत पक्ष का नाम और पता]

विषय: उपभोक्ता संरक्षण अधिनियम, 2019 के अंतर्गत शिकायत / विक्रेता को लिखित शिकायत

महोदय / महोदया,

मैंने [दिनांक] को [विक्रेता/सेवा प्रदाता का नाम] से [उत्पाद/सेवा] खरीदी/प्राप्त की, जिसका भुगतान [राशि] था (बिल/रसीद संख्या: [नंबर])।{context}
उत्पाद/सेवा में निम्नलिखित कमी/दोष है:
[समस्या का स्पष्ट विवरण - कब खरीदा, क्या खराबी है, कब शिकायत की, क्या जवाब मिला]

मैंने [दिनांक] को शिकायत की, परंतु [समाधान नहीं मिला / जवाब नहीं आया]। अतः मैं निम्नलिखित राहत चाहता/चाहती हूँ:
1. [उत्पाद की मरम्मत / बदलाव / पूर्ण रिफंड]
2. [मुआवजा / अन्य राहत]
3. [शिकायत की लागत]

कृपया [7/15] दिनों के भीतर लिखित समाधान दें, अन्यथा मैं उपभोक्ता संरक्षण अधिनियम, 2019 के तहत उपभोक्ता आयोग में शिकायत दर्ज करने के लिए स्वतंत्र हूँ।

संलग्न: बिल, वारंटी, भुगतान प्रमाण, पत्राचार की प्रतियां।

भवदीय,
[आपका पूरा नाम]
[पता]
[मोबाइल नंबर / ईमेल]
"""
        elif language == "hinglish":
            content = f"""Date: [DATE]

To,
[Consumer Commission / Opposite Party Name and Address]

Subject: Complaint under the Consumer Protection Act, 2019 / Written complaint to seller

Respected Sir/Madam,

I purchased/received [PRODUCT/SERVICE] from [SELLER/SERVICE PROVIDER NAME] on [DATE] for [AMOUNT] (invoice/receipt no. [NUMBER]).{context}
The product/service has the following defect/deficiency:
[Clearly describe the problem - what was bought, what is wrong, when you complained, what response you received]

I complained on [DATE], but [no resolution was provided / no response was received]. I therefore seek the following relief:
1. [Repair / replacement / full refund of the product]
2. [Compensation / other relief]
3. [Costs of the complaint]

Please provide a written resolution within [7/15] days, failing which I am free to file a complaint before the Consumer Commission under the Consumer Protection Act, 2019.

Enclosures: invoice, warranty card, payment proof, copies of correspondence.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
"""
        else:
            content = f"""Date: [DATE]

To,
[Consumer Commission / Opposite Party Name and Address]

Subject: Complaint under the Consumer Protection Act, 2019 / Written complaint to seller

Respected Sir/Madam,

I purchased/received [PRODUCT/SERVICE] from [SELLER/SERVICE PROVIDER NAME] on [DATE] for [AMOUNT] (invoice/receipt no. [NUMBER]).{context}
The product/service has the following defect/deficiency:
[Clearly describe the problem - what was bought, what is wrong, when you complained, what response you received]

I complained on [DATE], but [no resolution was provided / no response was received]. I therefore seek the following relief:
1. [Repair / replacement / full refund of the product]
2. [Compensation / other relief]
3. [Costs of the complaint]

Please provide a written resolution within [7/15] days, failing which I am free to file a complaint before the Consumer Commission under the Consumer Protection Act, 2019.

Enclosures: invoice, warranty card, payment proof, copies of correspondence.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
"""
        title = "Consumer Complaint Template"

    elif kind == "police":
        if language == "hi":
            content = f"""दिनांक: [दिनांक]

प्रति,
थाना प्रभारी / वरिष्ठ पुलिस अधिकारी,
[थाना / कार्यालय का नाम और पता]

विषय: [घटना] की लिखित शिकायत / प्रथम सूचना रिपोर्ट दर्ज करने हेतु आवेदन

महोदय / महोदया,

मैं [आपका नाम], निवासी [पता], यह शिकायत दर्ज कराना चाहता/चाहती हूँ कि:
[घटना की तारीख, समय, स्थान और क्या हुआ - स्पष्ट और तथ्यात्मक रूप से लिखें]
{context}
आरोपी/संबंधित व्यक्ति: [नाम / विवरण, यदि ज्ञात हो]
गवाह: [नाम और संपर्क, यदि कोई हो]

मैंने [दिनांक] को [थाना/अधिकारी] में शिकायत देने का प्रयास किया, परंतु [FIR दर्ज नहीं की गई / कोई कार्रवाई नहीं हुई]। अतः कृपया उपरोक्त शिकायत पर उचित कानूनी कार्रवाई करें और शिकायत की प्राप्ति रसीद दें।

संलग्न: पहचान पत्र की प्रति, घटना से संबंधित दस्तावेज़/फोटो/संदेश, [अन्य]।

भवदीय,
[आपका पूरा नाम]
[पता]
[मोबाइल नंबर]
[हस्ताक्षर]
"""
        elif language == "hinglish":
            content = f"""Date: [DATE]

To,
Station House Officer / Senior Police Officer,
[Police Station / Office Name and Address]

Subject: Written complaint / request to register FIR regarding [INCIDENT]

Respected Sir/Madam,

I, [YOUR NAME], resident of [ADDRESS], wish to lodge the following complaint:
[Date, time, place and what happened - write clearly and factually]
{context}
Accused/concerned person: [NAME / DETAILS, if known]
Witnesses: [NAMES AND CONTACT, if any]

I attempted to complain on [DATE] at [POLICE STATION/OFFICER], but [the FIR was not registered / no action was taken]. Please take appropriate legal action on this complaint and provide me with a receipt/acknowledgement of the complaint.

Enclosures: copy of ID, relevant documents/photos/messages, [OTHERS].

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER]
[SIGNATURE]
"""
        else:
            content = f"""Date: [DATE]

To,
The Station House Officer / Senior Police Officer,
[Police Station / Office Name and Address]

Subject: Written complaint / request to register FIR regarding [INCIDENT]

Respected Sir/Madam,

I, [YOUR NAME], resident of [ADDRESS], wish to lodge the following complaint:
[Date, time, place and what happened - write clearly and factually]
{context}
Accused/concerned person: [NAME / DETAILS, if known]
Witnesses: [NAMES AND CONTACT, if any]

I attempted to complain on [DATE] at [POLICE STATION/OFFICER], but [the FIR was not registered / no action was taken]. Please take appropriate legal action on this complaint and provide me with a receipt/acknowledgement of the complaint.

Enclosures: copy of ID, relevant documents/photos/messages, [OTHERS].

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER]
[SIGNATURE]
"""
        title = "Police Complaint / FIR Representation Template"

    elif kind == "general":
        if language == "hi":
            content = f"""दिनांक: [दिनांक]

प्रति,
[प्राप्तकर्ता का नाम / विभाग]
[पता]

विषय: {draft_type} - {analysis.document_type if analysis else '[विषय का विवरण]'}

महोदय / महोदया,

मैं [आपका नाम], निवासी [पता], आपके [दिनांक] के [नोटिस/पत्र/दस्तावेज़ संदर्भ संख्या] के संबंध में यह पत्र लिख रहा/रही हूँ।{context}
[अपनी बात संक्षेप में, तथ्यात्मक और विनम्र भाषा में लिखें। कोई भी देनदारी स्वीकार न करें।]

आपसे अनुरोध है कि [आप क्या चाहते हैं - जानकारी, समय, सुधार, या लिखित जवाब] पर विचार करें और [7/15] दिनों के भीतर लिखित जवाब दें।

भवदीय,
[आपका पूरा नाम]
[पता]
[मोबाइल नंबर / ईमेल]
[हस्ताक्षर]
"""
        elif language == "hinglish":
            content = f"""Date: [DATE]

To,
[RECIPIENT NAME / DEPARTMENT]
[ADDRESS]

Subject: {draft_type} - {analysis.document_type if analysis else '[SUBJECT DETAILS]'}

Respected Sir/Madam,

I, [YOUR NAME], resident of [ADDRESS], am writing with reference to your [NOTICE/LETTER/DOCUMENT REFERENCE NUMBER] dated [DATE].{context}
[Write your point briefly, factually and politely. Do not admit any liability.]

I request you to consider [WHAT YOU WANT - information, time, correction, or a written reply] and provide a written response within [7/15] days.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
[SIGNATURE]
"""
        else:
            content = f"""Date: [DATE]

To,
[RECIPIENT NAME / DEPARTMENT]
[ADDRESS]

Subject: {draft_type} - {analysis.document_type if analysis else '[SUBJECT DETAILS]'}

Respected Sir/Madam,

I, [YOUR NAME], resident of [ADDRESS], am writing with reference to your [NOTICE/LETTER/DOCUMENT REFERENCE NUMBER] dated [DATE].{context}
[Write your point briefly, factually and politely. Do not admit any liability.]

I request you to consider [WHAT YOU WANT - information, time, correction, or a written reply] and provide a written response within [7/15] days.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
[SIGNATURE]
"""
        title = f"{draft_type} Template"

    else:
        # Reply templates: legal notice, bank recovery, rent/eviction, cheque bounce.
        kind_subject = {
            "cheque": "Reply to Cheque Dishonour Notice (Section 138, Negotiable Instruments Act, 1881)",
            "rent": "Reply to Rent / Eviction Notice",
            "bank": "Reply to Bank Loan Recovery / SARFAESI Notice",
            "reply": "Reply to Legal Notice",
        }[kind]
        extra_en = ""
        extra_hi = ""
        extra_hing = ""
        if kind == "cheque":
            extra_en = "\n- I deny the allegations made in the notice. The notice and the cheque return memo are being examined. Please provide a legible copy of the cheque, the return memo, and the complete particulars of the alleged debt.\n- Nothing in this reply should be treated as an admission of liability or of the debt. I reserve the right to take all lawful defences available under the Negotiable Instruments Act, 1881 and general law.\n"
            extra_hi = "\n- मैं नोटिस में लगाए गए आरोपों से इनकार करता/करती हूँ। नोटिस और चेक रिटर्न मेमो की जांच की जा रही है। कृपया चेक, रिटर्न मेमो और कथित देनदारी का पूरा विवरण स्पष्ट प्रति में भेजें।\n- इस जवाब को देनदारी या कर्ज की स्वीकृति न माना जाए। मैं नेगोशिएबल इंस्ट्रूमेंट्स अधिनियम, 1881 और सामान्य कानून के तहत सभी वैध बचाव का अधिकार सुरक्षित रखता/रखती हूँ।\n"
            extra_hing = "\n- Main notice mein lagaye gaye allegations se inkaar karta/karti hoon. Notice aur cheque return memo ki jaanch ki ja rahi hai. Kripya cheque, return memo aur alleged debt ka poora detail saaf copy mein bhejein.\n- Is reply ko liability ya debt ki acceptance na maana jaaye. Main Negotiable Instruments Act, 1881 aur general law ke tahat sabhi lawful defences ka right reserve karta/karti hoon.\n"
        elif kind == "bank":
            extra_en = "\n- I dispute the amount claimed and request a complete statement of account, the loan agreement, the notice, and the calculation of interest and charges.\n- I request you to provide the details of the authorised officer and the timeline/forum for representation or objection under the applicable law.\n- Nothing in this reply should be treated as an admission of liability.\n"
            extra_hi = "\n- मैं दावा की गई राशि का विवाद करता/करती हूँ और पूरा खाता विवरण, ऋण समझौता, नोटिस तथा ब्याज व शुल्क की गणना मांगता/मांगती हूँ।\n- कृपया अधिकृत अधिकारी का विवरण और लागू कानून के तहत प्रतिनिधित्व/आपत्ति की समय-सीमा व मंच बताएं।\n- इस जवाब को देनदारी की स्वीकृति न माना जाए।\n"
            extra_hing = "\n- Main claimed amount ko dispute karta/karti hoon aur complete statement of account, loan agreement, notice aur interest/charges ki calculation maangta/maangti hoon.\n- Kripya authorised officer ka detail aur applicable law ke tahat representation/objection ki timeline aur forum batayein.\n- Is reply ko liability ki acceptance na maana jaaye.\n"
        elif kind == "rent":
            extra_en = "\n- I deny the allegations of default or unauthorized occupation. The rent agreement, rent receipts, and applicable state rent legislation are being reviewed.\n- I request you to provide a detailed statement of the alleged dues and to refrain from any coercive action, including disconnection of essential services or forcible eviction, without following due process of law.\n"
            extra_hi = "\n- मैं चूक या अवैध कब्ज़े के आरोपों से इनकार करता/करती हूँ। किरायानामा, किराये की रसीदें और लागू राज्य किराया कानून की समीक्षा की जा रही है।\n- कृपया कथित बकाया का विस्तृत विवरण दें और कानूनी प्रक्रिया का पालन किए बिना किसी भी दबावपूर्ण कार्रवाई (आवश्यक सेवाएं बंद करना या जबरन बेदखली) से बचें।\n"
            extra_hing = "\n- Main default ya unauthorized occupation ke allegations se inkaar karta/karti hoon. Rent agreement, rent receipts aur applicable state rent law ki review ki ja rahi hai.\n- Kripya alleged dues ka detailed statement dein aur due process of law follow kiye bina kisi coercive action (essential services disconnect karna ya forcible eviction) se bachein.\n"
        else:
            extra_en = "\n- I deny all allegations, claims, and demands made in the notice, except those expressly admitted in writing. Nothing in this reply should be treated as an admission of liability.\n- Please provide copies of all documents relied upon in the notice and specify the exact relief or action you are seeking.\n"
            extra_hi = "\n- मैं नोटिस में किए गए सभी आरोपों, दावों और मांगों से इनकार करता/करती हूँ, सिवाय उनके जो लिखित में स्पष्ट रूप से स्वीकार किए गए हों। इस जवाब को देनदारी की स्वीकृति न माना जाए।\n- कृपया नोटिस में भरोसे गए सभी दस्तावेज़ों की प्रतियां भेजें और स्पष्ट करें कि आप कौन-सी राहत या कार्रवाई चाहते हैं।\n"
            extra_hing = "\n- Main notice mein kiye gaye sabhi allegations, claims aur demands se inkaar karta/karti hoon, siwaye unke jo written mein expressly admit kiye gaye hon. Is reply ko liability ki acceptance na maana jaaye.\n- Kripya notice mein rely kiye gaye sabhi documents ki copies bhejein aur clearly batayein ki aap kaunsi relief ya action chahte hain.\n"

        if language == "hi":
            content = f"""बिना पूर्वाग्रह (WITHOUT PREJUDICE)

दिनांक: [दिनांक]

प्रति,
[प्रेषक / प्राधिकरण का नाम और पता]

विषय: आपके दिनांक [नोटिस की तारीख] के नोटिस संख्या [संदर्भ संख्या] का जवाब

महोदय / महोदया,

कृपया आपके उपरोक्त नोटिस के संदर्भ में यह पत्र स्वीकार करें।{context}
मैं आपके नोटिस में उल्लिखित तथ्यों और दावों पर अपनी स्थिति स्पष्ट कर रहा/रही हूँ। मैं नोटिस में दिए गए आरोपों और मांगों का खंडन करता/करती हूँ और आपसे अनुरोध करता/करती हूँ कि कोई भी कार्रवाई करने से पहले निम्नलिखित दस्तावेज़ और विवरण उपलब्ध कराएं:
{extra_hi}
मैं अपने सभी कानूनी अधिकार और बचाव सुरक्षित रखता/रखती हूँ। कृपया भविष्य की सभी बातचीत लिखित में करें।

भवदीय,
[आपका पूरा नाम]
[पता]
[मोबाइल नंबर / ईमेल]
[हस्ताक्षर]

संलग्न: [दस्तावेज़ों की सूची]

यह केवल शैक्षिक टेम्पलेट है। हस्ताक्षर या भेजने से पहले सभी तथ्यों की समीक्षा करें और पंजीकृत वकील से सलाह लें।"""
        elif language == "hinglish":
            content = f"""WITHOUT PREJUDICE

Date: [DATE]

To,
[SENDER / AUTHORITY NAME AND ADDRESS]

Subject: Reply to your notice dated [NOTICE DATE], reference no. [REFERENCE NUMBER]

Respected Sir/Madam,

Please accept this letter in response to your notice referred to above.{context}
I am clarifying my position on the facts and claims stated in your notice. I deny the allegations and demands made therein and request you to provide the following documents and details before taking any action:
{extra_hing}
I reserve all my legal rights and defences. Please keep all future communication in writing.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
[SIGNATURE]

Enclosures: [LIST OF DOCUMENTS]

This is an educational template only. Review all facts and consult an enrolled advocate before signing or sending."""
        else:
            content = f"""WITHOUT PREJUDICE

Date: [DATE]

To,
[SENDER / AUTHORITY NAME AND ADDRESS]

Subject: Reply to your notice dated [NOTICE DATE], reference no. [REFERENCE NUMBER]

Respected Sir/Madam,

Please accept this letter in response to your notice referred to above.{context}
I am clarifying my position on the facts and claims stated in your notice. I deny the allegations and demands made therein and request you to provide the following documents and details before taking any action:
{extra_en}
I reserve all my legal rights and defences. Please keep all future communication in writing.

Yours faithfully,
[YOUR FULL NAME]
[ADDRESS]
[MOBILE NUMBER / EMAIL]
[SIGNATURE]

Enclosures: [LIST OF DOCUMENTS]

This is an educational template only. Review all facts and consult an enrolled advocate before signing or sending."""
        title = f"{kind_subject} Template"

    content = content.strip() + "\n"
    return DraftResponse(
        title=title,
        content=content,
        placeholders=_extract_placeholders(content),
        disclaimer=DRAFT_DISCLAIMER,
        mode="mock",
    )


async def generate_draft(
    *,
    draft_type: str,
    instructions: str | None,
    language: str,
    session: DocumentSession | None,
    corpus: CorpusManager,
    gemini: GeminiClient,
    settings: Settings,
) -> DraftResponse:
    analysis = session.analysis if session else None
    query = f"{draft_type} {analysis.document_type if analysis else ''} {instructions or ''}"
    results = await search_law_chunks(
        corpus,
        query,
        k=4,
        language=language if language in ("en", "hi") else None,
        min_score=0.0,
        gemini=gemini,
    )
    sources: list[Source] = [source_from_chunk(item["chunk"], score=item["score"]) for item in results]

    if gemini.live:
        prompt = build_draft_prompt(
            draft_type=draft_type,
            instructions=instructions,
            language=language,
            analysis=analysis.model_dump() if analysis else None,
            document_excerpt=session.extracted_text[:4000] if session else None,
            sources=results,
        )
        try:
            content = await gemini.generate_text(
                prompt,
                system=SYSTEM_GUARDRAILS,
                temperature=0.25,
                max_tokens=3000,
            )
            content = content.strip()
            if content:
                return DraftResponse(
                    title=draft_type,
                    content=content + "\n",
                    placeholders=_extract_placeholders(content),
                    disclaimer=DRAFT_DISCLAIMER,
                    mode="live",
                )
        except LLMError as exc:
            logger.warning("Live draft failed; using template: %s", exc)

    return build_mock_draft(draft_type, language, analysis)
