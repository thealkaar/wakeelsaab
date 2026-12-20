import {
  AnalyzeResponse,
  ChatRequestPayload,
  ChatResponse,
  CorpusResponse,
  DraftRequestPayload,
  DraftResponse,
  HealthResponse,
  LanguageMode,
  SearchResponse,
  SessionStatusResponse,
  WipeResponse,
} from '../types/legal';

const API_BASE = '/api';

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function handleJson<T>(res: Response): Promise<T> {
  const data = (await res.json().catch(() => ({}))) as {
    error?: string;
    detail?: string;
  };
  if (!res.ok) {
    throw new ApiError(
      data.error || data.detail || `Request failed (${res.status})`,
      res.status
    );
  }
  return data as T;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  return handleJson<HealthResponse>(res);
}

export async function fetchCorpus(): Promise<CorpusResponse> {
  const res = await fetch(`${API_BASE}/corpus`);
  return handleJson<CorpusResponse>(res);
}

export async function fetchDraftTypes(): Promise<string[]> {
  const res = await fetch(`${API_BASE}/draft-types`);
  const data = await handleJson<{ draftTypes: string[] }>(res);
  return data.draftTypes;
}

export async function searchLaw(
  query: string,
  language: LanguageMode,
  k = 8
): Promise<SearchResponse> {
  const params = new URLSearchParams({
    q: query,
    k: String(k),
    language: language === 'hi' ? 'hi' : 'en',
  });
  const res = await fetch(`${API_BASE}/search?${params.toString()}`);
  return handleJson<SearchResponse>(res);
}

export async function analyzeFile(
  file: File,
  language: LanguageMode
): Promise<AnalyzeResponse> {
  const form = new FormData();
  form.append('file', file);
  form.append('language', language);

  const res = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    body: form,
  });
  return handleJson<AnalyzeResponse>(res);
}

export async function analyzeText(
  text: string,
  title: string,
  language: LanguageMode
): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/analyze/text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, title, language }),
  });
  return handleJson<AnalyzeResponse>(res);
}

export async function sendChatMessage(
  payload: ChatRequestPayload
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleJson<ChatResponse>(res);
}

export async function generateDraft(
  payload: DraftRequestPayload
): Promise<DraftResponse> {
  const res = await fetch(`${API_BASE}/draft`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  return handleJson<DraftResponse>(res);
}

export async function wipeSession(sessionId: string): Promise<WipeResponse> {
  const res = await fetch(`${API_BASE}/session/${encodeURIComponent(sessionId)}`, {
    method: 'DELETE',
  });
  return handleJson<WipeResponse>(res);
}

export async function fetchSessionStatus(
  sessionId: string
): Promise<SessionStatusResponse> {
  const res = await fetch(`${API_BASE}/session/${encodeURIComponent(sessionId)}`);
  return handleJson<SessionStatusResponse>(res);
}
