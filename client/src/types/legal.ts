export type LanguageMode = 'en' | 'hi' | 'hinglish';

export type Mode = 'live' | 'mock';

export type UrgencyLevel = 'HIGH' | 'MEDIUM' | 'LOW';

export type ActStatus = 'current' | 'repealed' | 'reference';

export type SourceType = 'statute' | 'qa' | 'user_document';

export interface PartiesInvolved {
  sender: string;
  recipient: string;
}

export interface CriticalDeadline {
  dateOrTimeframe: string;
  actionRequired: string;
}

export interface RedFlag {
  clauseOrIssue: string;
  explanation: string;
  severity: 'HIGH' | 'MEDIUM';
}

export interface RelevantIndianLaw {
  actAndSection: string;
  context: string;
  sourceId?: string | null;
}

export interface DocumentAnalysis {
  documentType: string;
  urgencyLevel: UrgencyLevel;
  plainSummary: string;
  partiesInvolved: PartiesInvolved;
  criticalDeadlines: CriticalDeadline[];
  redFlags: RedFlag[];
  relevantIndianLaws: RelevantIndianLaw[];
  nextStepsChecklist: string[];
  disclaimer: string;
}

export interface Source {
  id: string;
  title: string;
  act?: string | null;
  actName: string;
  section?: string | null;
  language: string;
  sourceType: SourceType;
  status: ActStatus;
  snippet: string;
  score: number;
  source: string;
  page?: number | null;
  text?: string | null;
}

export interface ExtractionInfo {
  method: string;
  pages?: number | null;
  chars: number;
  truncated: boolean;
  warnings: string[];
}

export interface AnalyzeResponse {
  sessionId: string;
  mode: Mode;
  fileName: string;
  analysis: DocumentAnalysis;
  sources: Source[];
  extraction: ExtractionInfo;
  retrievalMode: string;
}

export interface ActInfo {
  code: string;
  name: string;
  shortName: string;
  language: string;
  status: ActStatus;
  replacedBy?: string | null;
  replaces?: string | null;
  description: string;
  pages: number;
  chunks: number;
  readable: boolean;
}

export interface CorpusStats {
  builtAt: string;
  chunks: number;
  statuteChunks: number;
  qaChunks: number;
  qaPairs: number;
  acts: number;
  languages: string[];
  retrieval: string;
  embeddingDim?: number | null;
  skippedFiles: string[];
}

export interface CorpusResponse {
  stats: CorpusStats;
  acts: ActInfo[];
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  liveAi: boolean;
  llmProvider: string;
  retrieval: string;
  corpus: CorpusStats;
  activeSessions: number;
  sessionTtlMinutes: number;
  maxUploadMb: number;
}

export interface SearchResponse {
  query: string;
  results: Source[];
}

export interface ChatTurn {
  role: 'user' | 'assistant';
  content: string;
  sources?: Source[];
  suggestDraft?: boolean;
  suggestedDraftType?: string | null;
  isError?: boolean;
}

export interface ChatRequestPayload {
  sessionId?: string | null;
  message: string;
  language: LanguageMode;
  history: Array<Pick<ChatTurn, 'role' | 'content'>>;
}

export interface ChatResponse {
  reply: string;
  mode: Mode;
  sources: Source[];
  suggestDraft: boolean;
  suggestedDraftType?: string | null;
}

export interface DraftRequestPayload {
  sessionId?: string | null;
  draftType: string;
  instructions?: string;
  language: LanguageMode;
}

export interface DraftResponse {
  title: string;
  content: string;
  placeholders: string[];
  disclaimer: string;
  mode: Mode;
}

export interface WipeResponse {
  wiped: boolean;
  existed: boolean;
  message: string;
}

export interface SessionStatusResponse {
  sessionId: string;
  active: boolean;
  fileName?: string;
  language?: string;
  createdAt?: string;
  lastAccessed?: string;
  messageCount?: number;
}
