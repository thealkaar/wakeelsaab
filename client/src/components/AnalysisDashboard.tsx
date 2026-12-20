import { useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  CalendarClock,
  CheckSquare,
  ChevronDown,
  ChevronUp,
  Database,
  FileCheck2,
  FileEdit,
  Loader2,
  Scale,
  Square,
  Users,
} from 'lucide-react';
import { UIStrings } from '../i18n/translations';
import { AnalyzeResponse, UrgencyLevel } from '../types/legal';
import { SourceCard } from './SourceCard';

interface AnalysisDashboardProps {
  t: UIStrings;
  session: AnalyzeResponse;
  onOpenDraft?: () => void;
  isGeneratingDraft?: boolean;
}

const URGENCY_STYLES: Record<UrgencyLevel, string> = {
  HIGH: 'bg-red-100 text-red-800 border-red-300',
  MEDIUM: 'bg-amber-100 text-amber-900 border-amber-300',
  LOW: 'bg-emerald-100 text-emerald-800 border-emerald-300',
};

export function AnalysisDashboard({
  t,
  session,
  onOpenDraft,
  isGeneratingDraft = false,
}: AnalysisDashboardProps) {
  const { analysis, sources, extraction } = session;
  const [openLawIndex, setOpenLawIndex] = useState<number | null>(null);
  const [checkedSteps, setCheckedSteps] = useState<Record<number, boolean>>({});

  function toggleStep(idx: number) {
    setCheckedSteps((prev) => ({ ...prev, [idx]: !prev[idx] }));
  }

  const modeLabel = session.mode === 'live' ? t.liveMode : t.mockMode;

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
              <FileCheck2 className="h-3.5 w-3.5 text-[#D97706]" />
              <span className="max-w-[220px] truncate font-medium sm:max-w-xs">
                {session.fileName}
              </span>
              <span
                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                  session.mode === 'live'
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-100 text-amber-900'
                }`}
              >
                {modeLabel}
              </span>

            </div>
            <h2 className="mt-1.5 text-lg font-bold text-[#0F172A] sm:text-xl">
              {analysis.documentType}
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold tracking-wide ${
                URGENCY_STYLES[analysis.urgencyLevel]
              }`}
            >
              <span className="h-2 w-2 rounded-full bg-current" />
              URGENCY: {analysis.urgencyLevel}
            </span>
            {onOpenDraft && (
              <button
                type="button"
                onClick={onOpenDraft}
                disabled={isGeneratingDraft}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#D97706] px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-600 disabled:opacity-50 transition cursor-pointer"
              >
                {isGeneratingDraft ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <FileEdit className="h-3.5 w-3.5" />
                )}
                {t.openDraftButton}
              </button>
            )}
          </div>
        </div>

        <div className="mt-4 rounded-xl border border-slate-200/80 bg-[#FAFAF9] p-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[#D97706]">
            {t.summaryTitle}
          </h3>
          <p className="mt-1.5 text-sm leading-relaxed text-[#0F172A]">
            {analysis.plainSummary}
          </p>
        </div>

        <div className="mt-4">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <Users className="h-3.5 w-3.5 text-[#D97706]" />
            <span>{t.partiesTitle}</span>
          </div>
          <div className="mt-2 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
              <p className="text-[11px] font-medium text-slate-500">{t.senderLabel}</p>
              <p className="mt-0.5 text-sm font-semibold text-[#0F172A]">
                {analysis.partiesInvolved.sender}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
              <p className="text-[11px] font-medium text-slate-500">{t.recipientLabel}</p>
              <p className="mt-0.5 text-sm font-semibold text-[#0F172A]">
                {analysis.partiesInvolved.recipient}
              </p>
            </div>
          </div>
        </div>
      </div>

      {analysis.criticalDeadlines.length > 0 && (
        <div className="rounded-2xl border border-amber-300/70 bg-amber-50/50 p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <CalendarClock className="h-5 w-5 text-[#D97706]" />
            <h3 className="text-base font-bold text-[#0F172A]">{t.deadlinesTitle}</h3>
          </div>
          <div className="mt-3 space-y-3 border-l-2 border-[#D97706] pl-4">
            {analysis.criticalDeadlines.map((item, idx) => (
              <div key={idx} className="relative">
                <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-[#D97706]" />
                <p className="text-xs font-bold uppercase tracking-wide text-[#D97706]">
                  {item.dateOrTimeframe}
                </p>
                <p className="mt-0.5 text-sm leading-relaxed text-[#0F172A]">
                  {item.actionRequired}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {analysis.redFlags.length > 0 && (
        <div className="rounded-2xl border border-red-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-red-600" />
            <h3 className="text-base font-bold text-[#0F172A]">{t.redFlagsTitle}</h3>
          </div>
          <div className="mt-3 space-y-3">
            {analysis.redFlags.map((flag, idx) => (
              <div
                key={idx}
                className={`rounded-xl border p-3.5 ${
                  flag.severity === 'HIGH'
                    ? 'border-red-200 bg-red-50/70'
                    : 'border-amber-200 bg-amber-50/60'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-[#0F172A]">
                    {flag.clauseOrIssue}
                  </p>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                      flag.severity === 'HIGH'
                        ? 'bg-red-600 text-white'
                        : 'bg-amber-600 text-white'
                    }`}
                  >
                    {flag.severity}
                  </span>
                </div>
                <p className="mt-1 text-xs leading-relaxed text-slate-700 sm:text-sm">
                  {flag.explanation}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {analysis.relevantIndianLaws.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <Scale className="h-5 w-5 text-[#D97706]" />
            <h3 className="text-base font-bold text-[#0F172A]">{t.lawsTitle}</h3>
          </div>
          <div className="mt-3 divide-y divide-slate-200 rounded-xl border border-slate-200">
            {analysis.relevantIndianLaws.map((law, idx) => {
              const isOpen = openLawIndex === idx;
              return (
                <div key={idx}>
                  <button
                    type="button"
                    onClick={() => setOpenLawIndex(isOpen ? null : idx)}
                    className="flex w-full items-center justify-between gap-3 p-3.5 text-left hover:bg-slate-50 transition cursor-pointer"
                  >
                    <span className="flex items-center gap-2 text-sm font-semibold text-[#0F172A]">
                      <BookOpen className="h-4 w-4 shrink-0 text-[#D97706]" />
                      {law.actAndSection}
                    </span>
                    {isOpen ? (
                      <ChevronUp className="h-4 w-4 shrink-0 text-slate-500" />
                    ) : (
                      <ChevronDown className="h-4 w-4 shrink-0 text-slate-500" />
                    )}
                  </button>
                  {isOpen && (
                    <div className="border-t border-slate-100 bg-[#FAFAF9] px-4 py-3 text-xs leading-relaxed text-slate-700 sm:text-sm">
                      {law.context}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {analysis.nextStepsChecklist.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <CheckSquare className="h-5 w-5 text-[#D97706]" />
            <h3 className="text-base font-bold text-[#0F172A]">{t.checklistTitle}</h3>
          </div>
          <ul className="mt-3 space-y-2">
            {analysis.nextStepsChecklist.map((step, idx) => {
              const checked = Boolean(checkedSteps[idx]);
              return (
                <li key={idx}>
                  <button
                    type="button"
                    onClick={() => toggleStep(idx)}
                    className="flex w-full items-start gap-2.5 rounded-xl p-2 text-left hover:bg-slate-50 transition cursor-pointer"
                  >
                    {checked ? (
                      <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                    ) : (
                      <Square className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                    )}
                    <span
                      className={`text-sm leading-relaxed ${
                        checked ? 'text-slate-400 line-through' : 'text-[#0F172A]'
                      }`}
                    >
                      {step}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      )}

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2">
          <Database className="h-5 w-5 text-[#D97706]" />
          <div>
            <h3 className="text-base font-bold text-[#0F172A]">{t.sourcesTitle}</h3>
            <p className="mt-0.5 text-xs text-slate-500">{t.sourcesSubtitle}</p>
          </div>
        </div>
        {sources.length > 0 ? (
          <div className="mt-3 space-y-2.5">
            {sources.map((source, idx) => (
              <SourceCard key={`${source.id}-${idx}`} t={t} source={source} index={idx} />
            ))}
          </div>
        ) : (
          <p className="mt-3 rounded-xl bg-[#FAFAF9] p-3 text-xs text-slate-500">
            {t.noSources}
          </p>
        )}
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          {t.extractionTitle}
        </h3>
        <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-600">
          <span className="rounded-lg bg-slate-100 px-2 py-1">
            method: <strong className="text-[#0F172A]">{extraction.method}</strong>
          </span>
          {extraction.pages !== null && extraction.pages !== undefined && (
            <span className="rounded-lg bg-slate-100 px-2 py-1">
              pages: <strong className="text-[#0F172A]">{extraction.pages}</strong>
            </span>
          )}
          <span className="rounded-lg bg-slate-100 px-2 py-1">
            chars: <strong className="text-[#0F172A]">{extraction.chars}</strong>
          </span>
          {extraction.truncated && (
            <span className="rounded-lg bg-amber-100 px-2 py-1 font-semibold text-amber-900">
              truncated
            </span>
          )}
        </div>
        {extraction.warnings.length > 0 && (
          <ul className="mt-3 space-y-1.5">
            {extraction.warnings.map((warning, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900"
              >
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                <span>{warning}</span>
              </li>
            ))}
          </ul>
        )}
        <p className="mt-4 border-t border-slate-100 pt-3 text-[11px] text-slate-500">
          {analysis.disclaimer}
        </p>
      </div>
    </div>
  );
}
