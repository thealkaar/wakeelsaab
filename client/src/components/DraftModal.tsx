import { useEffect, useState } from 'react';
import {
  Check,
  Copy,
  Download,
  FileEdit,
  Loader2,
  RefreshCw,
  X,
} from 'lucide-react';
import { UIStrings } from '../i18n/translations';
import { DraftResponse } from '../types/legal';

interface DraftModalProps {
  t: UIStrings;
  isOpen: boolean;
  draftTypes: string[];
  draftType: string;
  onDraftTypeChange: (value: string) => void;
  instructions: string;
  onInstructionsChange: (value: string) => void;
  onGenerate: () => void;
  isGenerating: boolean;
  draft: DraftResponse | null;
  onClose: () => void;
}

export function DraftModal({
  t,
  isOpen,
  draftTypes,
  draftType,
  onDraftTypeChange,
  instructions,
  onInstructionsChange,
  onGenerate,
  isGenerating,
  draft,
  onClose,
}: DraftModalProps) {
  const [editedText, setEditedText] = useState('');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (draft) {
      setEditedText(draft.content);
      setCopied(false);
    }
  }, [draft]);

  if (!isOpen) return null;

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(editedText);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }

  function handleDownload() {
    const safeName = draftType
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '');
    const blob = new Blob([editedText], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `wakeelsaab-${safeName || 'draft'}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/60 p-0 backdrop-blur-xs sm:items-center sm:p-4">
      <div className="flex max-h-[92vh] w-full max-w-2xl flex-col rounded-t-2xl bg-white shadow-2xl sm:rounded-2xl">
        <div className="flex items-center justify-between rounded-t-2xl border-b border-slate-200 bg-[#0F172A] px-5 py-4 text-[#FAFAF9]">
          <div className="flex min-w-0 items-center gap-2">
            <FileEdit className="h-5 w-5 shrink-0 text-[#D97706]" />
            <div className="min-w-0">
              <h3 className="text-sm font-bold sm:text-base">{t.draftModalTitle}</h3>
              <p className="truncate text-xs text-slate-300">
                {draft ? draft.title : t.draftEmpty}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white cursor-pointer"
            aria-label={t.close}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          <div className="rounded-xl border border-slate-200 bg-[#FAFAF9] p-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="draft-type"
                  className="mb-1.5 block text-xs font-semibold text-[#0F172A]"
                >
                  {t.draftTypeLabel}
                </label>
                <select
                  id="draft-type"
                  value={draftType}
                  onChange={(e) => onDraftTypeChange(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm text-[#0F172A] focus:border-[#D97706] focus:outline-none"
                >
                  {draftTypes.length === 0 && (
                    <option value={draftType}>{draftType}</option>
                  )}
                  {draftTypes.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label
                  htmlFor="draft-instructions"
                  className="mb-1.5 block text-xs font-semibold text-[#0F172A]"
                >
                  {t.draftInstructionsLabel}
                </label>
                <textarea
                  id="draft-instructions"
                  value={instructions}
                  onChange={(e) => onInstructionsChange(e.target.value)}
                  rows={2}
                  maxLength={2000}
                  placeholder={t.draftInstructionsPlaceholder}
                  className="w-full resize-none rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-[#0F172A] placeholder:text-slate-400 focus:border-[#D97706] focus:outline-none"
                />
              </div>
            </div>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
              <p className="text-[11px] text-slate-500">{t.draftEmpty}</p>
              <button
                type="button"
                onClick={onGenerate}
                disabled={isGenerating || !draftType}
                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-[#D97706] px-4 py-2 text-xs font-semibold text-white hover:bg-amber-600 disabled:opacity-50 transition cursor-pointer"
              >
                {isGenerating ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : draft ? (
                  <RefreshCw className="h-3.5 w-3.5" />
                ) : (
                  <FileEdit className="h-3.5 w-3.5" />
                )}
                {isGenerating ? t.draftGenerating : t.draftGenerate}
              </button>
            </div>
          </div>

          {draft ? (
            <>
              {draft.placeholders.length > 0 && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5">
                  <p className="text-xs font-semibold text-amber-900">
                    Fill in the bracketed placeholders before sending:
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {draft.placeholders.map((ph) => (
                      <span
                        key={ph}
                        className="rounded-md border border-amber-300 bg-white px-2 py-0.5 font-mono text-[11px] text-[#0F172A]"
                      >
                        {ph}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    {t.draftReady}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                      draft.mode === 'live'
                        ? 'bg-emerald-100 text-emerald-800'
                        : 'bg-amber-100 text-amber-900'
                    }`}
                  >
                    {draft.mode === 'live' ? t.liveMode : t.mockMode}
                  </span>
                </div>
                <textarea
                  value={editedText}
                  onChange={(e) => setEditedText(e.target.value)}
                  rows={14}
                  className="w-full rounded-xl border border-slate-300 bg-[#FAFAF9] p-4 font-mono text-xs leading-relaxed text-[#0F172A] focus:border-[#D97706] focus:outline-none sm:text-sm"
                />
                <p className="mt-2 text-[11px] text-slate-500">{draft.disclaimer}</p>
              </div>
            </>
          ) : (
            !isGenerating && (
              <div className="rounded-xl border border-dashed border-slate-300 bg-[#FAFAF9] p-6 text-center text-xs leading-relaxed text-slate-500">
                {t.draftEmpty}
              </div>
            )
          )}
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2.5 rounded-b-2xl border-t border-slate-200 bg-slate-50 px-5 py-3.5">
          {draft && (
            <>
              <button
                type="button"
                onClick={handleCopy}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-[#0F172A] hover:bg-slate-100 transition cursor-pointer sm:text-sm"
              >
                {copied ? (
                  <Check className="h-4 w-4 text-emerald-600" />
                ) : (
                  <Copy className="h-4 w-4 text-[#D97706]" />
                )}
                {copied ? t.copiedText : t.copyText}
              </button>
              <button
                type="button"
                onClick={handleDownload}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#0F172A] px-4 py-2 text-xs font-semibold text-[#FAFAF9] hover:bg-slate-800 transition cursor-pointer sm:text-sm"
              >
                <Download className="h-4 w-4 text-[#D97706]" />
                {t.downloadTxt}
              </button>
            </>
          )}
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-[#0F172A] hover:bg-slate-100 transition cursor-pointer sm:text-sm"
          >
            {t.close}
          </button>
        </div>
      </div>
    </div>
  );
}
