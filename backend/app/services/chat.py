from __future__ import annotations

import logging
from typing import Any

from app.config import Settings
from app.models.schemas import ChatResponse, ChatTurn, Source
from app.prompts import SYSTEM_GUARDRAILS, build_chat_prompt
from app.rag.index import CorpusManager
from app.services.analysis import DISCLAIMER
from app.services.gemini import GeminiClient, LLMError
from app.services.retrieval import (
    make_snippet,
    retrieve_document_chunks,
    search_law_chunks,
    source_from_chunk,
)
from app.services.sessions import DocumentSession
from app.utils import dedupe_preserve

logger = logging.getLogger("wakeelsaab.chat")


def _t(language: str, en: str, hi: str, hinglish: str) -> str:
    if language == "hi":
        return hi
    if language == "hinglish":
        return hinglish
    return en


CREATOR_QUESTION_TRIGGERS = (
    "who made you",
    "who created you",
    "who developed you",
    "who built you",
    "who is your creator",
    "who's your creator",
    "who is your developer",
    "who's your developer",
    "your creator",
    "your developer",
    "about your creator",
    "about the creator",
    "who made wakeelsaab",
    "who created wakeelsaab",
    "who developed wakeelsaab",
    "who built wakeelsaab",
    "who owns wakeelsaab",
    "who is behind wakeelsaab",
    "who is behind this app",
    "who made this app",
    "who built this app",
    "who created this app",
    "who are you",
    "who is alok",
    "who is alkaar",
    "tumhe kisne banaya",
    "tumhen kisne banaya",
    "tujhe kisne banaya",
    "aapko kisne banaya",
    "tumhara developer kaun",
    "tumhara creator kaun",
    "wakeelsaab kisne banaya",
    "wakeelsaab ko kisne banaya",
    "is app ko kisne banaya",
    "tum kaun ho",
    "aap kaun hain",
    "तुम्हें किसने बनाया",
    "तुम्हे किसने बनाया",
    "आपको किसने बनाया",
    "तुम्हारा डेवलपर",
    "तुम्हारे निर्माता",
    "वकीलसाब किसने बनाया",
    "इसे किसने बनाया",
    "तुम कौन हो",
    "आप कौन हैं",
)


def _is_creator_question(message: str) -> bool:
    lower = " ".join(message.lower().split())
    return any(trigger in lower for trigger in CREATOR_QUESTION_TRIGGERS)


def _creator_answer(language: str) -> str:
    if language == "hi":
        return (
            "मुझे **Alok Kumar** (जिन्हें **Alkaar** / `thealkaar` के नाम से भी जाना जाता है) ने बनाया है। "
            "वे **WakeelSaab.com** के Creator & Developer हैं।\n\n"
            "- **शिक्षा:** B.Tech (Computer Science and Engineering), Maulana Azad National Institute of Technology (MANIT), भोपाल (Class of 2028)\n"
            "- **गृहनगर:** फ़र्रुख़ाबाद, उत्तर प्रदेश, भारत\n"
            "- **पोर्टफोलियो:** [thealkaar.github.io/alokportfolio](https://thealkaar.github.io/alokportfolio)\n"
            "- **अन्य काम:** Thekedaar / SahKaar, PMC Leela, RetainX, और Alkaar\n\n"
            "उन्होंने WakeelSaab को इसलिए बनाया ताकि आम भारतीय नागरिकों के लिए कानूनी जानकारी और दस्तावेज़ों को समझना आसान, स्पष्ट और सुलभ हो सके।"
        )
    if language == "hinglish":
        return (
            "Mujhe **Alok Kumar** (online **Alkaar** / `thealkaar`) ne banaya hai. "
            "Woh **WakeelSaab.com** ke Creator & Developer hain.\n\n"
            "- **Education:** B.Tech in Computer Science and Engineering, Maulana Azad National Institute of Technology (MANIT), Bhopal (Class of 2028)\n"
            "- **Hometown:** Farrukhabad, Uttar Pradesh, India\n"
            "- **Portfolio:** [thealkaar.github.io/alokportfolio](https://thealkaar.github.io/alokportfolio)\n"
            "- **Other work:** Thekedaar / SahKaar, PMC Leela, RetainX, aur Alkaar\n\n"
            "Unhone WakeelSaab ko isliye banaya taaki everyday Indian citizens ke liye legal information aur document simplification accessible, clear aur easy ho."
        )
    return (
        "I was created by **Alok Kumar** (also known online as **Alkaar** / `thealkaar`), the Creator & Developer of **WakeelSaab.com**.\n\n"
        "- **Education:** B.Tech in Computer Science and Engineering at Maulana Azad National Institute of Technology (MANIT), Bhopal (Class of 2028)\n"
        "- **Hometown:** Farrukhabad, Uttar Pradesh, India\n"
        "- **Portfolio:** [thealkaar.github.io/alokportfolio](https://thealkaar.github.io/alokportfolio)\n"
        "- **Other work:** Thekedaar / SahKaar, PMC Leela, RetainX, and Alkaar\n\n"
        "He built WakeelSaab to make legal information and document simplification accessible, clear, and easy to understand for everyday Indian citizens."
    )


def detect_draft_suggestion(message: str, has_session: bool) -> tuple[bool, str | None]:
    lower = message.lower()
    triggers = ("draft", "reply", "respond", "response", "application", "letter", "template", "likh", "likho", "जवाब", "पत्र", "ड्राफ्ट")
    if not any(trigger in lower for trigger in triggers):
        return False, None
    if "rti" in lower or "right to information" in lower:
        return True, "RTI Application"
    if "cheque" in lower or "138" in lower:
        return True, "Cheque Bounce Reply (Section 138 NI Act)"
    if "consumer" in lower or "refund" in lower or "defective" in lower:
        return True, "Consumer Complaint"
    if "rent" in lower or "evict" in lower or "landlord" in lower or "tenant" in lower:
        return True, "Rent / Eviction Reply"
    if "police" in lower or "fir" in lower:
        return True, "Police Complaint / Representation"
    if "bank" in lower or "loan" in lower or "sarfaesi" in lower:
        return True, "Reply to Bank Recovery Notice"
    if has_session:
        return True, "Reply to Legal Notice"
    return True, "General Legal Request"


def _extract_qa_answer(chunk: dict) -> str | None:
    text = chunk.get("text", "")
    marker = "Answer:"
    idx = text.find(marker)
    if idx == -1:
        return None
    answer = text[idx + len(marker):].strip()
    return answer or None


def _source_label(src: Source) -> str:
    if src.source_type == "user_document":
        return src.title
    if src.section:
        return f"Section {src.section}, {src.act_name}"
    return src.act_name or src.title


def _mock_doc_answer(
    session: DocumentSession,
    message: str,
    language: str,
    doc_sources: list[Source],
    law_sources: list[Source],
) -> str:
    lower = message.lower()
    analysis = session.analysis
    parts: list[str] = []

    if any(word in lower for word in ("ignore", "miss", "deadline", "last date", "what happens", "nahi kiya", "अनदेखा", "समय-सीमा", "चूक")):
        if analysis.critical_deadlines:
            parts.append(
                _t(
                    language,
                    "Deadlines found in your document:",
                    "आपके दस्तावेज़ में मिली समय-सीमाएँ:",
                    "Aapke document mein mili deadlines:",
                )
            )
            for item in analysis.critical_deadlines[:4]:
                parts.append(f"- {item.date_or_timeframe}: {item.action_required}")
        else:
            parts.append(
                _t(
                    language,
                    "No clear deadline was detected in the document. Check the original notice for any response period, and do not assume there is extra time.",
                    "दस्तावेज़ में स्पष्ट समय-सीमा नहीं मिली। मूल नोटिस में जवाब देने की अवधि ज़रूर देखें और यह न मानें कि अतिरिक्त समय है।",
                    "Document mein clear deadline nahi mili. Original notice mein response period zaroor check karein aur ye na maanein ki extra time hai.",
                )
            )
        parts.append(
            _t(
                language,
                f"The document is rated {analysis.urgency_level} urgency. Ignoring a legal notice can lead to further action such as a court case, recovery proceedings, or a criminal complaint depending on the notice. Contact an enrolled advocate before the deadline.",
                f"दस्तावेज़ की तात्कालिकता {analysis.urgency_level} आंकी गई है। कानूनी नोटिस को अनदेखा करने पर नोटिस के प्रकार के अनुसार मुकदमा, वसूली कार्रवाई या आपराधिक शिकायत जैसी अगली कार्रवाई हो सकती है। समय-सीमा से पहले पंजीकृत वकील से संपर्क करें।",
                f"Document ki urgency {analysis.urgency_level} hai. Legal notice ignore karne par notice ke type ke hisaab se court case, recovery proceedings ya criminal complaint jaise next steps ho sakte hain. Deadline se pehle enrolled advocate se contact karein.",
            )
        )
    elif any(word in lower for word in ("document", "collect", "lawyer", "advocate", "prepare", "कागज़", "दस्तावेज़", "वकील")):
        parts.append(
            _t(
                language,
                "Documents and preparation checklist from your analysis:",
                "आपके विश्लेषण से दस्तावेज़ और तैयारी की चेकलिस्ट:",
                "Aapke analysis se documents aur preparation checklist:",
            )
        )
        for step in analysis.next_steps_checklist[:5]:
            parts.append(f"- {step}")
    elif any(word in lower for word in ("section", "law", "ipc", "bns", "bnss", "bsa", "धारा", "कानून")):
        if analysis.relevant_indian_laws:
            parts.append(
                _t(
                    language,
                    "Provisions identified for your document:",
                    "आपके दस्तावेज़ के लिए पहचाने गए प्रावधान:",
                    "Aapke document ke liye identified provisions:",
                )
            )
            for law in analysis.relevant_indian_laws[:5]:
                parts.append(f"- {law.act_and_section}: {law.context}")
        else:
            parts.append(
                _t(
                    language,
                    "No specific statutory provision was reliably identified. Please share the exact clause or section text.",
                    "कोई विशिष्ट कानूनी प्रावधान भरोसे से नहीं पहचाना जा सका। कृपया सटीक क्लॉज़ या धारा का पाठ साझा करें।",
                    "Koi specific statutory provision reliably identify nahi hua. Please exact clause ya section ka text share karein.",
                )
            )
    elif any(word in lower for word in ("red flag", "risk", "problem", "issue", "warning", "जोखिम", "खतरा")):
        if analysis.red_flags:
            parts.append(
                _t(
                    language,
                    "Risk points identified in your document:",
                    "आपके दस्तावेज़ में पहचाने गए जोखिम बिंदु:",
                    "Aapke document mein identified risk points:",
                )
            )
            for flag in analysis.red_flags[:5]:
                parts.append(f"- [{flag.severity}] {flag.clause_or_issue}: {flag.explanation}")
    else:
        if doc_sources:
            parts.append(
                _t(
                    language,
                    "From your uploaded document:",
                    "आपके अपलोड किए दस्तावेज़ से:",
                    "Aapke uploaded document se:",
                )
            )
            parts.append(f"\"{make_snippet(doc_sources[0].text or doc_sources[0].snippet, 520)}\"")
        parts.append(
            _t(
                language,
                f"Document type: {analysis.document_type}. Summary: {analysis.plain_summary}",
                f"दस्तावेज़ का प्रकार: {analysis.document_type}। सारांश: {analysis.plain_summary}",
                f"Document type: {analysis.document_type}. Summary: {analysis.plain_summary}",
            )
        )

    if law_sources:
        parts.append(
            _t(
                language,
                "Related law-library references (educational):",
                "संबंधित कानून-पुस्तकालय संदर्भ (शैक्षिक):",
                "Related law-library references (educational):",
            )
        )
        for idx, src in enumerate(law_sources[:3]):
            parts.append(f"- [S{idx + 1}] {_source_label(src)}: {src.snippet}")
    parts.append(
        _t(
            language,
            "This is educational information, not legal advice. Consult an enrolled advocate before acting.",
            "यह शैक्षिक जानकारी है, कानूनी सलाह नहीं। कार्रवाई से पहले पंजीकृत वकील से सलाह लें।",
            "Ye educational information hai, legal advice nahi. Action se pehle enrolled advocate se salah lein.",
        )
    )
    return "\n".join(parts)


def _mock_law_answer(
    message: str,
    language: str,
    law_sources: list[Source],
    results: list[dict],
) -> str:
    parts: list[str] = []
    top_chunk = results[0]["chunk"] if results else None
    top_source = law_sources[0] if law_sources else None

    if top_chunk and top_chunk.get("source_type") == "qa" and results[0]["score"] >= 0.28:
        answer = _extract_qa_answer(top_chunk)
        if answer:
            parts.append(
                _t(
                    language,
                    "From the WakeelSaab legal Q&A reference:",
                    "WakeelSaab कानूनी प्रश्नोत्तर संदर्भ से:",
                    "WakeelSaab legal Q&A reference se:",
                )
            )
            parts.append(make_snippet(answer, 1100))

    if not parts:
        parts.append(
            _t(
                language,
                "Here is what the law library suggests for your question:",
                "आपके प्रश्न के लिए कानून-पुस्तकालय से मिली जानकारी:",
                "Aapke question ke liye law library se mili information:",
            )
        )
        if top_source:
            parts.append(f"- [S1] {_source_label(top_source)}: {top_source.snippet}")

    if law_sources:
        extra = [s for s in law_sources[1:4]] if parts else law_sources[:3]
        if extra:
            parts.append(
                _t(
                    language,
                    "Other relevant references:",
                    "अन्य संबंधित संदर्भ:",
                    "Other relevant references:",
                )
            )
            for src in extra:
                idx = law_sources.index(src) + 1
                parts.append(f"- [S{idx}] {_source_label(src)}: {src.snippet}")

    parts.append(
        _t(
            language,
            "Next step: match these general provisions with your specific facts. Local state rules may apply, and only an enrolled advocate can advise on your case.",
            "अगला कदम: इन सामान्य प्रावधानों को अपने विशिष्ट तथ्यों से मिलाएं। राज्य-विशेष नियम लागू हो सकते हैं, और केवल पंजीकृत वकील ही आपके मामले पर सलाह दे सकते हैं।",
            "Next step: in general provisions ko apne specific facts se match karein. State-specific rules apply ho sakte hain, aur sirf enrolled advocate hi aapke case par advice de sakta hai.",
        )
    )
    parts.append(DISCLAIMER)
    return "\n".join(parts)


async def generate_chat(
    *,
    message: str,
    language: str,
    history: list[ChatTurn],
    session: DocumentSession | None,
    corpus: CorpusManager,
    gemini: GeminiClient,
    settings: Settings,
) -> ChatResponse:
    if _is_creator_question(message):
        reply = _creator_answer(language)
        if session is not None:
            session.history.append({"role": "user", "content": message})
            session.history.append({"role": "assistant", "content": reply})
            session.history = session.history[-20:]
        return ChatResponse(
            reply=reply,
            mode="live" if gemini.live else "mock",
            sources=[],
            suggest_draft=False,
            suggested_draft_type=None,
        )

    k_law = settings.retrieval_top_k
    law_query = message
    doc_results: list[dict] = []
    doc_sources: list[Source] = []
    doc_excerpt: str | None = None
    analysis_summary: str | None = None

    if session is not None:
        doc_results = retrieve_document_chunks(session, message, k=4)
        doc_sources = [
            source_from_chunk(item["chunk"], score=item["score"], include_text=True)
            for item in doc_results
        ]
        doc_excerpt = "\n\n---\n\n".join(
            item["chunk"].get("text", "") for item in doc_results
        )[:5000] or session.extracted_text[:5000]
        analysis_summary = session.analysis.plain_summary
        law_query = f"{message} {session.analysis.document_type}"
        k_law = max(3, min(settings.retrieval_top_k, 5))

    law_results = await search_law_chunks(
        corpus,
        law_query,
        k=k_law,
        language=language if language in ("en", "hi") else None,
        min_score=0.0,
        gemini=gemini,
    )
    law_sources = [
        source_from_chunk(item["chunk"], score=item["score"], include_text=False)
        for item in law_results
    ]

    history_dicts = [turn.model_dump() for turn in history[-settings.max_chat_history:]]
    if not history_dicts and session is not None:
        history_dicts = session.history[-settings.max_chat_history:]

    reply: str
    mode = "mock"
    if gemini.live:
        prompt = build_chat_prompt(
            question=message,
            language=language,
            sources=law_results,
            history=history_dicts,
            document_text=doc_excerpt,
            analysis_summary=analysis_summary,
        )
        try:
            reply = await gemini.generate_text(
                prompt,
                system=SYSTEM_GUARDRAILS,
                temperature=0.3,
                max_tokens=2048,
            )
            mode = "live"
        except LLMError as exc:
            logger.warning("Live chat failed; using retrieval preview: %s", exc)
            note = _t(
                language,
                "[AI service unavailable - showing a retrieval-grounded preview.]\n\n",
                "[AI सेवा उपलब्ध नहीं - पुस्तकालय-आधारित पूर्वावलोकन दिखाया जा रहा है।]\n\n",
                "[AI service unavailable - retrieval-grounded preview dikhaya ja raha hai.]\n\n",
            )
            if session is not None:
                reply = note + _mock_doc_answer(session, message, language, doc_sources, law_sources)
            else:
                reply = note + _mock_law_answer(message, language, law_sources, law_results)
    else:
        if session is not None:
            reply = _mock_doc_answer(session, message, language, doc_sources, law_sources)
        else:
            reply = _mock_law_answer(message, language, law_sources, law_results)

    suggest_draft, draft_type = detect_draft_suggestion(message, session is not None)
    sources = law_sources + doc_sources
    if session is not None:
        session.history.append({"role": "user", "content": message})
        session.history.append({"role": "assistant", "content": reply})
        session.history = session.history[-20:]

    return ChatResponse(
        reply=reply,
        mode=mode,  # type: ignore[arg-type]
        sources=sources,
        suggest_draft=suggest_draft,
        suggested_draft_type=draft_type,
    )
