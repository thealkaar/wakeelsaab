# AGENTS.md — WakeelSaab Project Rules & Guardrails

## 1. Product Identity & Legal Scope
- **WakeelSaab** is an educational legal information and document-simplification assistant for Indian citizens.
- **No Legal Advice (Section 29, Advocates Act, 1961):** WakeelSaab is NOT a substitute for an enrolled advocate and does NOT provide formal legal advice or legal representation. Every analysis and chat response must maintain an educational, informational tone and advise consulting an enrolled advocate before taking legal action.

## 2. Indian Statutory Accuracy Rules
- **Updated Criminal Laws (Effective July 1, 2024):** Always reference current Indian criminal statutes first:
  - **Bharatiya Nyaya Sanhita, 2023 (BNS)** (replacing IPC, 1860)
  - **Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)** (replacing CrPC, 1973)
  - **Bharatiya Sakshya Adhiniyam, 2023 (BSA)** (replacing Indian Evidence Act, 1872)
  - Mention old IPC / CrPC / Evidence Act equivalents in brackets *only* if helpful for citizen clarity (e.g., `Section 318 BNS (formerly Section 420 IPC)`).
- **Civil, Commercial & Special Laws:** Reference applicable statutes accurately, such as:
  - Indian Contract Act, 1872
  - Transfer of Property Act, 1882 & Model Tenancy Act / State Rent Control Acts
  - Consumer Protection Act, 2019
  - Negotiable Instruments Act, 1881 (e.g., Section 138 cheque bounce)
  - Code of Civil Procedure, 1908 (CPC)
  - Right to Information Act, 2005 (RTI)
  - SARFAESI Act, 2002 / RBI Fair Practices Code (for bank recovery notices)
- **Zero Citation Hallucination:**
  - NEVER fabricate case law citations, AIR/SCC references, or section numbers.
  - Only cite sections explicitly present in the uploaded document or universally established statutory provisions directly relevant to the document type.
  - When state-specific rules apply (e.g., stamp duty, rent control, police procedures, court fee), explicitly state that **local state rules/amendments apply** and should be verified with a local advocate.

## 3. Zero-Retention Privacy Rules
- **In-Memory Processing Only:** Uploaded PDFs and images must be handled in memory via FastAPI `UploadFile`/bytes and never written to public folders, disk upload directories, or unencrypted third-party buckets.
- **Transient Session State:** Any extracted text or conversation context held in memory must have a short TTL (30 minutes) and be immediately purgeable via the **1-Click Privacy Wipe** (`DELETE /api/session/{sessionId}`).
- **No Secrets in Code:** Never hardcode `GEMINI_API_KEY` or other credentials. Always load via environment variables/Pydantic settings and document in `.env.example`.

## 4. Code & UI Conventions
- **Stack:** Python + FastAPI + Pydantic + BM25/Gemini RAG (`backend/`), React + Vite + TypeScript + Tailwind CSS + Lucide Icons (`client/`). The legacy Node/Express backend has been removed.
- **Design Palette:** Deep Navy (`#0F172A`), Warm Ivory (`#FAFAF9`), Muted Gold/Amber (`#D97706`).
- **Multilingual Support:** UI supports English, Hindi (हिंदी), and Hinglish; backend prompts must respect the user's selected language.
- **No Stubs:** All routes, components, and services must be fully implemented and type-safe (`npx tsc --noEmit` must pass with zero errors).
