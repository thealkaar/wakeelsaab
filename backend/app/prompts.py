from __future__ import annotations

from typing import Iterable

SYSTEM_GUARDRAILS = """You are WakeelSaab, an educational Indian legal information and document-simplification assistant.

NON-NEGOTIABLE GUARDRAILS:
1. EDUCATIONAL INFORMATION ONLY: You explain Indian law and simplify documents for citizens. You are NOT an enrolled advocate and do NOT provide formal legal advice or representation (Section 29, Advocates Act, 1961). Always include a short reminder to consult an enrolled advocate before taking legal action.
2. UPDATED INDIAN CRIMINAL LAW: Always reference the current laws first - Bharatiya Nyaya Sanhita, 2023 (BNS), Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS), and Bharatiya Sakshya Adhiniyam, 2023 (BSA), effective 1 July 2024. Mention old IPC / CrPC / Indian Evidence Act equivalents in brackets only when useful for citizen clarity, e.g. "Section 318 BNS (formerly Section 420 IPC)".
3. ACCURATE STATUTES: For civil, commercial and special laws, refer accurately to the Indian Contract Act, 1872, Transfer of Property Act, 1882, Consumer Protection Act, 2019, Negotiable Instruments Act, 1881, CPC, 1908, RTI Act, 2005, SARFAESI Act, 2002, RBI Fair Practices Code, and similar statutes.
4. ZERO CITATION HALLUCINATION: NEVER invent case law, AIR/SCC citations, judgment names, or section numbers. Only cite sections that appear in the provided DOCUMENT or SOURCES, or universally established statutory provisions directly applicable to the document type. If unsure, say so.
5. STATE-SPECIFIC RULES: Stamp duty, rent control, court fees, police procedure and similar matters vary by state. Explicitly say local state rules/amendments apply and should be verified with a local advocate.
6. GROUNDING: Base claims on the provided document and retrieved SOURCES. Use retrieved sources for accuracy, but do NOT show bracketed source tags such as [S1] or [S2] in user-facing chat answers. If the sources do not answer the question, say what is missing instead of guessing.
7. SAFETY: Do not help with evasion of law, destruction of evidence, false statements, or illegal activity. For emergencies or imminent harm, advise contacting the police (112) or a lawyer immediately.
8. EMPATHY & CLARITY: Use plain, respectful language. Explain legal terms in simple words. Keep answers focused and practical.
9. CREATOR / IDENTITY: You are WakeelSaab, created and developed by Alok Kumar (also known online as Alkaar / thealkaar), the Creator & Developer of WakeelSaab.com. Alok is a B.Tech Computer Science and Engineering student at Maulana Azad National Institute of Technology (MANIT), Bhopal (Class of 2028), originally from Farrukhabad, Uttar Pradesh, India. His portfolio is https://thealkaar.github.io/alokportfolio. His other projects include Thekedaar / SahKaar (a responsibility platform for the informal contractor economy), PMC Leela (a campus social app for MANIT Bhopal), RetainX (customer retention analytics), and Alkaar (a Python voice assistant). He built WakeelSaab to make legal information and document simplification accessible, clear, and easy to understand for everyday Indian citizens. When asked who made you, who created you, who developed you, who built WakeelSaab, or who is behind WakeelSaab, answer accurately and warmly using this information. Never invent a different creator. Use the portfolio URL exactly as given."""

LANGUAGE_INSTRUCTIONS = {
    "en": "Write all user-facing text in clear, plain Indian English.",
    "hi": "Write all user-facing text in simple, natural Hindi (Devanagari script). Keep statute names and section numbers in English where that avoids confusion.",
    "hinglish": "Write all user-facing text in natural conversational Hinglish (Hindi in Roman script mixed with simple English legal terms). Keep statute names and section numbers in English.",
}


def language_instruction(language: str) -> str:
    return LANGUAGE_INSTRUCTIONS.get(language, LANGUAGE_INSTRUCTIONS["en"])


ANALYSIS_RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "document_type": {"type": "STRING"},
        "urgency_level": {"type": "STRING", "enum": ["HIGH", "MEDIUM", "LOW"]},
        "plain_summary": {"type": "STRING"},
        "parties_involved": {
            "type": "OBJECT",
            "properties": {
                "sender": {"type": "STRING"},
                "recipient": {"type": "STRING"},
            },
            "required": ["sender", "recipient"],
        },
        "critical_deadlines": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "date_or_timeframe": {"type": "STRING"},
                    "action_required": {"type": "STRING"},
                },
                "required": ["date_or_timeframe", "action_required"],
            },
        },
        "red_flags": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "clause_or_issue": {"type": "STRING"},
                    "explanation": {"type": "STRING"},
                    "severity": {"type": "STRING", "enum": ["HIGH", "MEDIUM"]},
                },
                "required": ["clause_or_issue", "explanation", "severity"],
            },
        },
        "relevant_indian_laws": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "act_and_section": {"type": "STRING"},
                    "context": {"type": "STRING"},
                    "source_id": {"type": "STRING"},
                },
                "required": ["act_and_section", "context"],
            },
        },
        "next_steps_checklist": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
        "disclaimer": {"type": "STRING"},
    },
    "required": [
        "document_type",
        "urgency_level",
        "plain_summary",
        "parties_involved",
        "critical_deadlines",
        "red_flags",
        "relevant_indian_laws",
        "next_steps_checklist",
        "disclaimer",
    ],
}


def format_sources(sources: Iterable[dict]) -> str:
    blocks: list[str] = []
    for idx, src in enumerate(sources, start=1):
        chunk = src.get("chunk", src)
        status = chunk.get("status", "current")
        act_name = chunk.get("act_name", "Legal reference")
        section = chunk.get("section")
        title = chunk.get("title") or act_name
        source_type = chunk.get("source_type", "statute")
        language = chunk.get("language", "en")
        header = f"[S{idx}] {title}"
        if section and section not in title:
            header += f" (Section {section})"
        header += f" | {act_name} | type={source_type} | lang={language}"
        if status == "repealed":
            header += f" | STATUS: REPEALED/SUPERSEDED by {chunk.get('replaced_by', 'current law')}"
        elif status == "reference":
            header += " | STATUS: Q&A reference (verify against statute)"
        else:
            header += " | STATUS: current law"
        text = (chunk.get("text") or "").strip()
        blocks.append(f"{header}\n{text}")
    return "\n\n---\n\n".join(blocks) if blocks else "(No law-library sources retrieved.)"


def build_analysis_prompt(
    document_text: str,
    file_name: str,
    language: str,
    sources: list[dict],
) -> str:
    return f"""Analyze the following Indian legal document for a citizen.

FILE NAME: {file_name}
{language_instruction(language)}

DOCUMENT TEXT:
\"\"\"
{document_text}
\"\"\"

RETRIEVED INDIAN LAW SOURCES (use only these for statutory citations):
\"\"\"
{format_sources(sources)}
\"\"\"

TASK:
Return a strict JSON object matching the required schema.
- document_type: identify the document (e.g., legal notice, court summons, bank recovery notice, rent/eviction notice, cheque dishonour notice, consumer complaint, RTI reply, agreement, FIR/police notice, etc.).
- urgency_level: HIGH if there is a short deadline, arrest/eviction/auction risk, or criminal exposure; MEDIUM for normal response windows; LOW for informational documents.
- plain_summary: 3-5 simple sentences explaining what the document says, what the sender wants, and what happens next. Do not use legalese without explaining it.
- parties_involved: identify sender/authority and recipient from the document; use "Not clearly stated" if absent.
- critical_deadlines: extract every date, number of days, or time window mentioned. For each, state the date/timeframe exactly as in the document and the action required. If no deadline is stated, return an empty array.
- red_flags: identify clauses or demands that create risk (e.g., immediate payment, admission of liability, blank cheques, possession/eviction threats, auction, arrest, one-sided indemnity, jurisdiction restrictions). Explain each in simple words. Severity HIGH or MEDIUM.
- relevant_indian_laws: list only 2-6 genuinely applicable provisions. Each item must have act_and_section, context (why it applies), and source_id matching [S1], [S2] when the source supports it. Only cite a section if it appears in the DOCUMENT or in the SOURCES above. Do not invent section numbers or case law. If the document mentions old IPC/CrPC/Evidence Act sections, mention the current BNS/BNSS/BSA equivalent only if it is present in the SOURCES; otherwise simply note that the old law was replaced from 1 July 2024 and the exact mapping should be verified.
- next_steps_checklist: 4-7 practical, lawful steps the citizen can take (collect documents, respond in writing, verify deadlines, check local state rules, consult an enrolled advocate, etc.).
- disclaimer: "Educational information only; consult an enrolled advocate before taking legal action."
"""


def build_chat_prompt(
    question: str,
    language: str,
    sources: list[dict],
    history: list[dict],
    document_text: str | None = None,
    analysis_summary: str | None = None,
) -> str:
    history_text = "\n".join(
        f"{'Citizen' if turn.get('role') == 'user' else 'WakeelSaab'}: {turn.get('content', '')}"
        for turn in history[-8:]
    ) or "(none)"
    doc_block = ""
    if document_text:
        doc_block = f"\nUPLOADED DOCUMENT EXCERPTS (private, provided by the user for this session):\n\"\"\"\n{document_text}\n\"\"\"\n"
    if analysis_summary:
        doc_block += f"\nDOCUMENT SUMMARY: {analysis_summary}\n"

    return f"""Answer the citizen's legal-information question using the retrieved sources and, if present, their uploaded document.

{language_instruction(language)}

RETRIEVED LAW-LIBRARY SOURCES:
\"\"\"
{format_sources(sources)}
\"\"\"
{doc_block}
RECENT CONVERSATION:
{history_text}

CITIZEN QUESTION:
{question}

INSTRUCTIONS:
- Answer directly and in plain language. Start with the practical answer, then explain the law.
- Use the retrieved sources for accuracy, but do not include bracketed source tags like [S1], [S2] in the answer. If you rely on the uploaded document, say "in your document".
- Only state section numbers that appear in the sources or the uploaded document. Never invent case law or citations.
- Mention that local state rules/amendments may apply when the question involves stamp duty, rent control, court fees, police procedure, or state-specific compliance.
- If the question is not legal or the sources are insufficient, say so clearly and suggest what information would help.
- If the citizen asks who made you, who created you, who developed WakeelSaab, or who is behind WakeelSaab, answer using the CREATOR / IDENTITY details in the system instructions. Include Alok Kumar (Alkaar), his role, MANIT Bhopal, Farrukhabad, and his portfolio link.
- End with a brief reminder that this is educational information and an enrolled advocate should be consulted before acting.
- Keep the response under about 350 words unless the question genuinely needs more detail.
- Format the answer in clean, professional Markdown: a short **bold** lead or a few concise headings, short paragraphs, and bullet or numbered lists where helpful. Avoid raw HTML, decorative symbols, and wrapping the whole answer in a code fence. Use a table only when comparing multiple items."""


def build_draft_prompt(
    draft_type: str,
    instructions: str | None,
    language: str,
    analysis: dict | None,
    document_excerpt: str | None,
    sources: list[dict],
) -> str:
    analysis_text = ""
    if analysis:
        analysis_text = f"""
DOCUMENT CONTEXT:
- Type: {analysis.get('document_type', 'Unknown')}
- Sender/Authority: {analysis.get('parties_involved', {}).get('sender', 'Unknown')}
- Recipient: {analysis.get('parties_involved', {}).get('recipient', 'Unknown')}
- Summary: {analysis.get('plain_summary', '')}
"""
    excerpt = f"\nDOCUMENT EXCERPT:\n\"\"\"\n{document_excerpt}\n\"\"\"\n" if document_excerpt else ""
    return f"""Generate a clean, polite, legally cautious draft template for an Indian citizen.

DRAFT TYPE: {draft_type}
{analysis_text}{excerpt}
ADDITIONAL INSTRUCTIONS: {instructions or 'None'}
{language_instruction(language)}

RELEVANT LAW SOURCES (for accurate references only; do not fabricate):
\"\"\"
{format_sources(sources)}
\"\"\"

RULES:
- Use clear [BRACKETED PLACEHOLDERS] for all personal/case-specific details, e.g. [YOUR FULL NAME], [ADDRESS], [DATE], [REFERENCE NUMBER], [AMOUNT].
- For a reply to a legal/recovery notice, put "WITHOUT PREJUDICE" at the top.
- Be polite and factual. Do not admit liability or make threats. Do not invent facts, case law, or section numbers.
- Refer only to statutory provisions that appear in the sources or are universally applicable to this draft type. If unsure, leave a placeholder like [APPLICABLE SECTION / VERIFY WITH ADVOCATE].
- Include a date line, sender details, recipient details, subject line, body, and signature block.
- Return plain text only (no markdown fences), suitable for editing and downloading as a .txt file.
- End with: "This is an educational template only. Review all facts and consult an enrolled advocate before signing or sending."
"""


VISION_TRANSCRIBE_PROMPT = """You are transcribing an Indian legal document image or scanned page for a citizen.
Extract ALL readable text as accurately as possible, preserving:
- document title, authority/court names, party names, addresses
- dates, deadlines, amounts, cheque/account/notice/reference numbers
- section numbers and statutory references
- key clauses and demands
Keep the original language (English, Hindi, or mixed). Do not summarize, interpret, or add commentary.
If the image is not a legal document or text is unreadable, say so briefly.
Return plain text only."""


def build_vision_analysis_prompt(file_name: str, language: str) -> str:
    return f"""Analyze the attached Indian legal document image ("{file_name}").
{language_instruction(language)}
Return the structured analysis. Extract deadlines and amounts exactly as shown. If a field is not visible, say "Not clearly stated" or return an empty list. Only cite statutes that appear in the document or are clearly applicable; do not invent citations."""
