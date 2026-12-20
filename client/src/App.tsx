import { useEffect, useState } from 'react';
import {
  AlertCircle,
  FileText,
  Globe as LanguageIcon,
  ShieldCheck,
  Loader2,
  MessageSquare,
  Trash2,
} from 'lucide-react';
import { AnalysisDashboard } from './components/AnalysisDashboard';
import { DraftModal } from './components/DraftModal';
import { AskWorkspace } from './components/AskWorkspace';
import { LegalChat } from './components/LegalChat';
import { UploadZone } from './components/UploadZone';
import { workspaceCopy } from './i18n/workspaceCopy';
import { TRANSLATIONS } from './i18n/translations';
import {
  analyzeFile,
  analyzeText,
  ApiError,
  fetchDraftTypes,
  fetchHealth,
  generateDraft,
  sendChatMessage,
  wipeSession,
} from './services/api';
import {
  AnalyzeResponse,
  ChatTurn,
  DraftResponse,
  LanguageMode,
} from './types/legal';

type TabId = 'review' | 'ask';

const LANGUAGE_OPTIONS: Array<{ id: LanguageMode; label: string }> = [
  { id: 'en', label: 'English' },
  { id: 'hi', label: 'हिंदी' },
  { id: 'hinglish', label: 'Hinglish' },
];

const DEFAULT_DRAFT_TYPE = 'Reply to Legal Notice';

function errorText(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

export function App() {
  const [language, setLanguage] = useState<LanguageMode>('en');
  const [activeTab, setActiveTab] = useState<TabId>('review');

  const [backendOffline, setBackendOffline] = useState(false);
  const [draftTypes, setDraftTypes] = useState<string[]>([]);

  const [session, setSession] = useState<AnalyzeResponse | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [mobilePane, setMobilePane] = useState<'analysis' | 'chat'>('analysis');

  const [docMessages, setDocMessages] = useState<ChatTurn[]>([]);
  const [isSendingDoc, setIsSendingDoc] = useState(false);
  const [askMessages, setAskMessages] = useState<ChatTurn[]>([]);
  const [isAsking, setIsAsking] = useState(false);

  const [draftOpen, setDraftOpen] = useState(false);
  const [draft, setDraft] = useState<DraftResponse | null>(null);
  const [draftType, setDraftType] = useState(DEFAULT_DRAFT_TYPE);
  const [draftInstructions, setDraftInstructions] = useState('');
  const [isGeneratingDraft, setIsGeneratingDraft] = useState(false);

  const [isWiping, setIsWiping] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const t = TRANSLATIONS[language];
  const copy = workspaceCopy[language];

  async function loadBackend() {
    const [healthResult, draftsResult] = await Promise.allSettled([
      fetchHealth(),
      fetchDraftTypes(),
    ]);

    if (healthResult.status === 'fulfilled') {
      setBackendOffline(false);
    } else {
      setBackendOffline(true);
    }
    if (draftsResult.status === 'fulfilled') {
      setDraftTypes(draftsResult.value);
    }
  }

  useEffect(() => {
    void loadBackend();
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 4000);
    return () => window.clearTimeout(timer);
  }, [toast]);

  async function replaceSession(loader: () => Promise<AnalyzeResponse>) {
    setAnalysisError(null);
    setIsAnalyzing(true);
    const oldId = session?.sessionId;
    try {
      const result = await loader();
      if (oldId) {
        void wipeSession(oldId).catch(() => undefined);
      }
      setSession(result);
      setDocMessages([]);
      setMobilePane('analysis');
      setActiveTab('review');
    } catch (err) {
      setAnalysisError(errorText(err, t.errorGeneric));
    } finally {
      setIsAnalyzing(false);
    }
  }

  function handleFileSelect(file: File) {
    void replaceSession(() => analyzeFile(file, language));
  }

  function handleTextAnalyze(text: string, title: string) {
    void replaceSession(() => analyzeText(text, title, language));
  }

  async function handleSendDocumentMessage(text: string) {
    if (!session) return;
    const userTurn: ChatTurn = { role: 'user', content: text };
    const nextMessages = [...docMessages, userTurn];
    setDocMessages(nextMessages);
    setIsSendingDoc(true);
    try {
      const res = await sendChatMessage({
        sessionId: session.sessionId,
        message: text,
        language,
        history: nextMessages.map(({ role, content }) => ({ role, content })),
      });
      setDocMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.reply,
          sources: res.sources,
          suggestDraft: res.suggestDraft,
          suggestedDraftType: res.suggestedDraftType,
        },
      ]);
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        setSession(null);
        setDocMessages([]);
        setMobilePane('analysis');
        setActiveTab('review');
        setToast(t.sessionExpired);
      } else {
        setDocMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: errorText(err, t.errorGeneric),
            isError: true,
          },
        ]);
      }
    } finally {
      setIsSendingDoc(false);
    }
  }

  async function handleAskMessage(text: string) {
    const userTurn: ChatTurn = { role: 'user', content: text };
    const nextMessages = [...askMessages, userTurn];
    setAskMessages(nextMessages);
    setIsAsking(true);
    try {
      const res = await sendChatMessage({
        sessionId: null,
        message: text,
        language,
        history: nextMessages.map(({ role, content }) => ({ role, content })),
      });
      setAskMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.reply,
          sources: res.sources,
          suggestDraft: res.suggestDraft,
          suggestedDraftType: res.suggestedDraftType,
        },
      ]);
    } catch (err) {
      setAskMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: errorText(err, t.errorGeneric),
          isError: true,
        },
      ]);
    } finally {
      setIsAsking(false);
    }
  }

  function suggestedDraftType(): string {
    if (session) {
      const docType = session.analysis.documentType.toLowerCase();
      if (docType.includes('cheque')) return 'Cheque Bounce Reply (Section 138 NI Act)';
      if (docType.includes('bank') || docType.includes('sarfaesi')) {
        return 'Reply to Bank Recovery Notice';
      }
      if (docType.includes('rent') || docType.includes('eviction')) {
        return 'Rent / Eviction Reply';
      }
      if (docType.includes('rti')) return 'RTI Application';
      if (docType.includes('consumer')) return 'Consumer Complaint';
      if (docType.includes('police') || docType.includes('fir')) {
        return 'Police Complaint / Representation';
      }
      return 'Reply to Legal Notice';
    }
    return draftTypes[0] ?? DEFAULT_DRAFT_TYPE;
  }

  function handleOpenDraft(type?: string) {
    setDraftType(type ?? suggestedDraftType());
    setDraft(null);
    setDraftInstructions('');
    setDraftOpen(true);
  }

  async function handleGenerateDraft() {
    if (!draftType) return;
    setIsGeneratingDraft(true);
    try {
      const res = await generateDraft({
        sessionId: session?.sessionId ?? null,
        draftType,
        instructions: draftInstructions.trim() || undefined,
        language,
      });
      setDraft(res);
    } catch (err) {
      setToast(errorText(err, t.errorGeneric));
    } finally {
      setIsGeneratingDraft(false);
    }
  }

  async function handlePrivacyWipe() {
    setIsWiping(true);
    const activeId = session?.sessionId;
    setSession(null);
    setDocMessages([]);
    setAskMessages([]);
    setDraft(null);
    setDraftOpen(false);
    setAnalysisError(null);
    setMobilePane('analysis');
    try {
      localStorage.clear();
      sessionStorage.clear();
    } catch {
      // ignore storage errors
    }
    try {
      if (activeId) await wipeSession(activeId);
    } catch {
      // Local state is already cleared; server expiry will also purge it.
    } finally {
      setIsWiping(false);
      setToast(t.wipeDone);
    }
  }

  const hasAnything = Boolean(
    session || docMessages.length > 0 || askMessages.length > 0 || draft
  );
  const navItems = [
    { id: 'review' as TabId, label: copy.review, Icon: FileText },
    { id: 'ask' as TabId, label: copy.ask, Icon: MessageSquare },
  ];

  return (
    <div className="flex min-h-screen flex-col app-shell text-[#17263a]">
      <header className="sticky top-0 z-40 border-b border-[#e0d9cb] bg-[#fffdf8]/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-3 px-5 py-3 sm:px-8">
          <button type="button" onClick={() => setActiveTab('review')} className="flex items-center gap-3 text-left">
            <img src="/wakeelsaab-mark.svg" alt="" className="brand-mark h-12 w-12 rounded-[15px]" />
            <span>
              <span className="block font-serif text-[23px] font-bold leading-tight tracking-tight">WakeelSaab</span>
              <span className="block text-[11px] font-medium text-slate-500">{copy.descriptor}</span>
            </span>
          </button>
          <nav aria-label="Main navigation" className="order-3 flex w-full gap-1 rounded-xl bg-[#eeede7] p-1 lg:order-2 lg:w-auto">
            {navItems.map(({ id, label, Icon }) => (
              <button key={id} type="button" aria-current={activeTab === id ? 'page' : undefined}
                onClick={() => setActiveTab(id)}
                className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition sm:flex-none ${activeTab === id ? 'bg-white text-[#17263a] shadow-sm' : 'text-slate-600 hover:text-[#17263a]'}`}>
                <Icon className="h-4 w-4" />{label}
              </button>
            ))}
          </nav>
          <div className="order-2 flex items-center gap-2 lg:order-3">
            <label className="flex items-center gap-1.5 rounded-xl border border-[#deded7] bg-white px-2.5 py-2">
              <LanguageIcon className="h-4 w-4 text-slate-500" />
              <select aria-label={copy.language} value={language} onChange={(e) => setLanguage(e.target.value as LanguageMode)}
                className="max-w-24 cursor-pointer bg-transparent text-sm font-medium outline-none">
                {LANGUAGE_OPTIONS.map(opt => <option key={opt.id} value={opt.id}>{opt.label}</option>)}
              </select>
            </label>
            {hasAnything && <button type="button" onClick={() => void handlePrivacyWipe()} disabled={isWiping}
              title={copy.clear} aria-label={copy.clear}
              className="inline-flex items-center gap-2 rounded-xl border border-[#deded7] bg-white p-2.5 text-slate-600 hover:bg-slate-100">
              {isWiping ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
              <span className="hidden text-sm font-medium md:inline">{copy.clear}</span>
            </button>}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-[1200px] flex-1 space-y-6 px-5 py-8 sm:px-8 sm:py-12">
        {backendOffline && (
          <div className="flex flex-col items-start justify-between gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 sm:flex-row sm:items-center">
            <div className="flex items-start gap-2">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{t.apiOffline}</span>
            </div>
            <button
              type="button"
              onClick={() => void loadBackend()}
              className="rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-semibold text-red-800 hover:bg-red-100 transition cursor-pointer"
            >
              {t.retry}
            </button>
          </div>
        )}

        {activeTab === 'review' && (
          <>
            {!session ? (
              <>
                <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(260px,1fr)]">
                  <UploadZone t={t} copy={copy} isLoading={isAnalyzing} error={analysisError}
                    onFileSelect={handleFileSelect} onTextAnalyze={handleTextAnalyze} />
                  <aside className="premium-card rounded-3xl border border-[#e3dccf] bg-[#fffdf8] p-6 sm:p-7">
                    <h2 className="font-serif text-xl font-bold">{copy.guide}</h2>
                    <ol className="mt-6 space-y-6">
                      {[[copy.step1, copy.step1Body], [copy.step2, copy.step2Body], [copy.step3, copy.step3Body]].map(([title, body], index) =>
                        <li key={title} className="flex gap-3.5">
                          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-[#e5d0aa] bg-[#f6ecd9] font-serif text-base font-bold text-[#805016]">{index + 1}</span>
                          <div><h3 className="text-sm font-semibold">{title}</h3><p className="mt-1 text-sm leading-relaxed text-slate-600">{body}</p></div>
                        </li>)}
                    </ol>
                    <div className="mt-6 flex gap-3 border-t border-[#e4e1d8] pt-5">
                      <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#95601f]" />
                      <div><p className="text-sm font-semibold">{copy.privacy}</p><p className="mt-1 text-sm leading-relaxed text-slate-600">{copy.privacyBody}</p></div>
                    </div>
                  </aside>
                </div>
              </>
            ) : (
              <>
                <div className="flex rounded-xl border border-slate-200 bg-white p-1 lg:hidden">
                  <button
                    type="button"
                    onClick={() => setMobilePane('analysis')}
                    className={`flex-1 rounded-lg py-2 text-xs font-semibold transition cursor-pointer ${
                      mobilePane === 'analysis'
                        ? 'bg-[#0F172A] text-[#FAFAF9]'
                        : 'text-slate-600 hover:text-[#0F172A]'
                    }`}
                  >
                    {t.tabAnalysis}
                  </button>
                  <button
                    type="button"
                    onClick={() => setMobilePane('chat')}
                    className={`flex-1 rounded-lg py-2 text-xs font-semibold transition cursor-pointer ${
                      mobilePane === 'chat'
                        ? 'bg-[#0F172A] text-[#FAFAF9]'
                        : 'text-slate-600 hover:text-[#0F172A]'
                    }`}
                  >
                    {t.tabAssistant}
                  </button>
                </div>

                <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                  <div
                    className={`lg:col-span-7 ${
                      mobilePane === 'analysis' ? 'block' : 'hidden lg:block'
                    }`}
                  >
                    <AnalysisDashboard
                      key={session.sessionId}
                      t={t}
                      session={session}
                      onOpenDraft={() => handleOpenDraft()}
                      isGeneratingDraft={isGeneratingDraft}
                    />
                  </div>

                  <div
                    className={`lg:col-span-5 ${
                      mobilePane === 'chat' ? 'block' : 'hidden lg:block'
                    }`}
                  >
                    <LegalChat
                      t={t}
                      messages={docMessages}
                      isSending={isSendingDoc}
                      placeholder={t.chatPlaceholder}
                      emptyText={t.chatEmpty}
                      quickChips={t.quickChips}
                      onSendMessage={(text) => void handleSendDocumentMessage(text)}
                      onOpenDraft={(type) => handleOpenDraft(type)}
                      title={t.chatTitle}
                      subtitle={t.chatSubtitle}
                    />
                  </div>
                </div>
              </>
            )}
          </>
        )}

        {activeTab === 'ask' && (
          <AskWorkspace language={language} t={t} messages={askMessages} isSending={isAsking}
            onSend={text => void handleAskMessage(text)} onNewChat={() => setAskMessages([])}
            onOpenDraft={type => handleOpenDraft(type)} />
        )}


      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-1 px-4 py-4 text-[11px] text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <span>{copy.legal}</span>
        </div>
      </footer>

      <DraftModal
        t={t}
        isOpen={draftOpen}
        draftTypes={draftTypes}
        draftType={draftType}
        onDraftTypeChange={setDraftType}
        instructions={draftInstructions}
        onInstructionsChange={setDraftInstructions}
        onGenerate={() => void handleGenerateDraft()}
        isGenerating={isGeneratingDraft}
        draft={draft}
        onClose={() => setDraftOpen(false)}
      />

      {toast && (
        <div className="fixed bottom-4 left-1/2 z-[60] w-[calc(100%-2rem)] max-w-md -translate-x-1/2 rounded-xl border border-slate-700 bg-[#0F172A] px-4 py-3 text-center text-xs font-medium text-[#FAFAF9] shadow-xl">
          {toast}
        </div>
      )}
    </div>
  );
}

export default App;
