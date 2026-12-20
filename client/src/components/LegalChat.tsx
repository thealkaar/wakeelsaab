import { FormEvent, useEffect, useRef, useState } from 'react';
import {
  FileEdit,
  Loader2,
  MessageSquare,
  Plus,
  Send,
  Sparkles,
} from 'lucide-react';
import { UIStrings } from '../i18n/translations';
import { ChatTurn } from '../types/legal';
import { MarkdownContent } from './MarkdownContent';

interface LegalChatProps {
  t: UIStrings;
  messages: ChatTurn[];
  isSending: boolean;
  placeholder: string;
  emptyText: string;
  quickChips: string[];
  onSendMessage: (text: string) => void;
  onOpenDraft?: (draftType?: string) => void;
  onNewChat?: () => void;
  title?: string;
  subtitle?: string;
}

export function LegalChat({
  t,
  messages,
  isSending,
  placeholder,
  emptyText,
  quickChips,
  onSendMessage,
  onOpenDraft,
  onNewChat,
  title,
  subtitle,
}: LegalChatProps) {
  const [input, setInput] = useState('');
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [messages, isSending]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isSending) return;
    setInput('');
    onSendMessage(trimmed);
  }

  function handleQuickChip(chip: string) {
    if (isSending) return;
    onSendMessage(chip);
  }

  return (
    <div className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-sm lg:sticky lg:top-6 lg:max-h-[calc(100vh-3rem)]">
      <div className="flex items-center justify-between gap-2 rounded-t-2xl border-b border-slate-200 bg-[#fffefa] px-4 py-3.5 text-[#17263a]">
        <div className="flex min-w-0 items-center gap-2">
          <MessageSquare className="h-4 w-4 shrink-0 text-[#D97706]" />
          <div className="min-w-0">
            <h3 className="truncate text-sm font-semibold">
              {title ?? t.chatTitle}
            </h3>
            {subtitle && (
              <p className="mt-0.5 truncate text-[11px] text-slate-600">{subtitle}</p>
            )}
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          {onNewChat && messages.length > 0 && (
            <button
              type="button"
              onClick={onNewChat}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition cursor-pointer"
            >
              <Plus className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">{t.newChat}</span>
            </button>
          )}
          {onOpenDraft && (
            <button
              type="button"
              onClick={() => onOpenDraft()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#D97706] px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-600 transition cursor-pointer"
            >
              <FileEdit className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">{t.openDraftButton}</span>
              <span className="sm:hidden">Draft</span>
            </button>
          )}
        </div>
      </div>

      {quickChips.length > 0 && messages.length === 0 && (
        <div className="border-b border-slate-100 bg-[#FAFAF9] px-4 py-3">
          <div className="flex flex-wrap gap-1.5">
            {quickChips.map((chip) => (
              <button
                key={chip}
                type="button"
                disabled={isSending}
                onClick={() => handleQuickChip(chip)}
                className="inline-flex items-start gap-1 rounded-full border border-slate-300 bg-white px-3 py-1 text-left text-xs font-medium text-[#0F172A] hover:border-[#D97706] hover:bg-amber-50/50 disabled:opacity-50 transition cursor-pointer"
              >
                <Sparkles className="mt-0.5 h-3 w-3 shrink-0 text-[#D97706]" />
                <span>{chip}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="min-h-[280px] flex-1 space-y-3 overflow-y-auto p-4 max-h-[460px] lg:max-h-none">
        {messages.length === 0 ? (
          <div className="px-3 py-10 text-center text-xs leading-relaxed text-slate-500 sm:text-sm">
            {emptyText}
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex flex-col ${
                msg.role === 'user' ? 'items-end' : 'items-start'
              }`}
            >
              <div
                className={`max-w-[90%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed sm:text-sm ${
                  msg.role === 'user'
                    ? 'whitespace-pre-wrap rounded-br-sm bg-[#0F172A] text-[#FAFAF9]'
                    : msg.isError
                      ? 'whitespace-pre-wrap rounded-bl-sm border border-red-200 bg-red-50 text-red-800'
                      : 'rounded-bl-sm border border-slate-200 bg-slate-100 text-[#0F172A]'
                }`}
              >
                {msg.role === 'assistant' && !msg.isError ? (
                  <MarkdownContent content={msg.content} />
                ) : (
                  msg.content
                )}
              </div>
              {msg.role === 'assistant' && msg.suggestDraft && onOpenDraft && (
                <button
                  type="button"
                  onClick={() => onOpenDraft(msg.suggestedDraftType ?? undefined)}
                  className="mt-1.5 inline-flex items-center gap-1.5 rounded-lg border border-[#D97706]/40 bg-amber-50 px-3 py-1 text-xs font-semibold text-[#D97706] hover:bg-amber-100 transition cursor-pointer"
                >
                  <FileEdit className="h-3.5 w-3.5" />
                  {t.openDraftButton}
                </button>
              )}
            </div>
          ))
        )}
        {isSending && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-[#D97706]" />
            <span>{t.thinking}</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 rounded-b-2xl border-t border-slate-200 bg-white p-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={placeholder}
          maxLength={4000}
          className="flex-1 rounded-xl border border-slate-300 bg-[#FAFAF9] px-3.5 py-2 text-sm text-[#0F172A] placeholder:text-slate-400 focus:border-[#D97706] focus:outline-none"
        />
        <button
          type="submit"
          disabled={!input.trim() || isSending}
          className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-[#0F172A] text-[#FAFAF9] hover:bg-slate-800 disabled:opacity-40 transition cursor-pointer"
          aria-label="Send message"
        >
          <Send className="h-4 w-4 text-[#D97706]" />
        </button>
      </form>
    </div>
  );
}
