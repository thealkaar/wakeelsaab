import { useEffect, useRef, useState } from 'react';
import { ArrowUp, FileSearch, House, MessageCircle, ReceiptText, ShieldCheck, Wallet, Plus, FileEdit } from 'lucide-react';
import { askCopy } from '../i18n/askCopy';
import { UIStrings } from '../i18n/translations';
import { ChatTurn, LanguageMode } from '../types/legal';
import { MarkdownContent } from './MarkdownContent';

const topicIcons = [ReceiptText, House, Wallet, FileSearch];

interface AskWorkspaceProps {
  language: LanguageMode;
  t: UIStrings;
  messages: ChatTurn[];
  isSending: boolean;
  onSend: (text: string) => void;
  onNewChat: () => void;
  onOpenDraft: (type?: string) => void;
}

export function AskWorkspace({ language, t, messages, isSending, onSend, onNewChat, onOpenDraft }: AskWorkspaceProps) {
  const copy = askCopy[language];
  const [input, setInput] = useState('');
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const hasMessages = messages.length > 0;

  useEffect(() => {
    if (hasMessages) endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [messages, isSending, hasMessages]);

  function send() {
    const value = input.trim();
    if (!value || isSending) return;
    setInput('');
    onSend(value);
  }

  function chooseTopic(index: number) {
    setInput(copy.prompts[index]);
    inputRef.current?.focus();
  }

  return (
    <section className="mx-auto max-w-4xl">
      <div className="mb-6 flex items-center justify-between gap-3">
        <div>
          <h1 className="font-serif text-3xl font-bold tracking-tight sm:text-4xl">{t.navAsk === 'Ask Legal AI' ? (language === 'en' ? 'Ask a question' : language === 'hi' ? 'सवाल पूछें' : 'Sawal poochhein') : t.navAsk}</h1>
        </div>
        {hasMessages && <button type="button" disabled={isSending} onClick={() => { setInput(''); onNewChat(); }}
          className="inline-flex items-center gap-2 rounded-xl border border-[#ded6c8] bg-[#fffdf8] px-3.5 py-2 text-sm font-semibold text-[#364355] hover:bg-white">
          <Plus className="h-4 w-4" />{t.newChat}
        </button>}
      </div>
      <div className="premium-card overflow-hidden rounded-[26px] border border-[#e3dccf] bg-[#fffefa]">
        {!hasMessages ? (
          <div className="px-5 pb-6 pt-8 sm:px-9 sm:pt-10">
            <div className="flex flex-col items-center text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-[#e6d7bb] bg-[#f7edda] text-[#805016]">
                <MessageCircle className="h-6 w-6" strokeWidth={1.7} />
              </div>
              <h2 className="font-serif text-2xl font-bold sm:text-3xl">{copy.greeting}</h2>
              <p className="mt-2 max-w-lg text-sm leading-relaxed text-slate-600 sm:text-base">{copy.intro}</p>
            </div>
            <div className="mt-8">
              <h3 className="mb-3 text-xs font-semibold tracking-wide text-slate-500">{copy.suggestions}</h3>
              <div className="grid gap-2.5 sm:grid-cols-2">
                {copy.topics.map((topic, index) => {
                  const Icon = topicIcons[index];
                  return <button key={topic} type="button" onClick={() => chooseTopic(index)}
                    className="group flex items-center gap-3 rounded-2xl border border-[#e5dfd3] bg-white p-3.5 text-left transition hover:border-[#c8a36a] hover:bg-[#fcf7ed]">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#f4eee3] text-[#805016]"><Icon className="h-5 w-5" strokeWidth={1.7} /></span>
                    <span><span className="block text-sm font-semibold">{topic}</span><span className="mt-0.5 block text-xs text-slate-500">{copy.descriptions[index]}</span></span>
                  </button>;
                })}
              </div>
            </div>
          </div>
        ) : (
          <div role="log" aria-live="polite" className="max-h-[60vh] min-h-[260px] space-y-5 overflow-y-auto px-5 py-6 sm:px-8">
            {messages.map((msg, index) => <div key={index} className={msg.role === 'user' ? 'flex flex-col items-end' : 'flex flex-col items-start'}>
              <span className="mb-1.5 text-xs font-semibold text-slate-500">{msg.role === 'user' ? copy.you : copy.assistant}</span>
              <div className={`max-w-[92%] break-words rounded-2xl px-4 py-3 text-sm leading-relaxed sm:max-w-[85%] ${msg.role === 'user' ? 'whitespace-pre-wrap rounded-br-sm bg-[#17263a] text-white' : msg.isError ? 'whitespace-pre-wrap border border-red-200 bg-red-50 text-red-800' : 'rounded-bl-sm border border-[#e4ded2] bg-[#f7f4ed]'}`}>{msg.role === 'assistant' && !msg.isError ? <MarkdownContent content={msg.content} /> : msg.content}</div>
              {msg.suggestDraft && <button type="button" onClick={() => onOpenDraft(msg.suggestedDraftType ?? undefined)}
                className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-[#805016] hover:underline"><FileEdit className="h-4 w-4" />{t.openDraftButton}</button>}
            </div>)}
            {isSending && <p role="status" className="text-sm text-slate-500">{t.thinking}</p>}
            <div ref={endRef} />
          </div>
        )}
        <form onSubmit={e => { e.preventDefault(); send(); }} className="border-t border-[#e8e1d5] bg-[#faf7f0] px-5 py-5 sm:px-9">
          <label htmlFor="ask-question" className="mb-2 block text-sm font-semibold">{copy.composer}</label>
          <div className="flex items-end gap-2 rounded-2xl border border-[#d9cebb] bg-white p-2 focus-within:border-[#a66a21] focus-within:ring-2 focus-within:ring-[#e8d5b3]">
            <textarea id="ask-question" ref={inputRef} value={input} onChange={e => setInput(e.target.value)}
              onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); } }}
              placeholder={copy.placeholder} maxLength={4000} rows={2}
              className="min-w-0 flex-1 resize-y bg-transparent px-2 py-1.5 text-sm leading-relaxed outline-none focus-visible:outline-none" />
            <button type="submit" aria-label={copy.send} disabled={!input.trim() || isSending}
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#17263a] text-white hover:bg-[#30465d] disabled:opacity-40"><ArrowUp className="h-5 w-5" /></button>
          </div>
          <div className="mt-3 flex items-start gap-2 text-xs leading-relaxed text-slate-600"><ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#805016]" />{copy.privacy}</div>
          <p className="mt-1 pl-6 text-[11px] text-slate-500">{copy.hint}</p>
        </form>
      </div>
    </section>
  );
}
