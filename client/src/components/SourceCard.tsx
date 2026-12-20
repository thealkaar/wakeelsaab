import { BookOpen, FileText, MessageSquare, Scale } from 'lucide-react';
import { UIStrings } from '../i18n/translations';
import { ActStatus, Source, SourceType } from '../types/legal';

interface SourceCardProps {
  t: UIStrings;
  source: Source;
  index?: number;
  compact?: boolean;
}

export function sourceTypeLabel(t: UIStrings, type: SourceType): string {
  if (type === 'qa') return t.sourceQa;
  if (type === 'user_document') return t.sourceDocument;
  return t.sourceStatute;
}

export function statusLabel(t: UIStrings, status: ActStatus): string {
  if (status === 'current') return t.statusCurrent;
  if (status === 'repealed') return t.statusRepealed;
  return t.statusReference;
}

function statusClasses(status: ActStatus): string {
  if (status === 'current') return 'border-emerald-200 bg-emerald-50 text-emerald-800';
  if (status === 'repealed') return 'border-amber-200 bg-amber-50 text-amber-900';
  return 'border-slate-200 bg-slate-50 text-slate-600';
}

export function SourceCard({ t, source, index, compact = false }: SourceCardProps) {
  const Icon =
    source.sourceType === 'qa'
      ? MessageSquare
      : source.sourceType === 'user_document'
        ? FileText
        : Scale;
  const sectionText = source.section ? `Section ${source.section}` : '';
  const meta = [source.actName || source.act || '', sectionText, source.page ? `${t.pageLabel} ${source.page}` : '']
    .filter(Boolean)
    .join(' · ');

  return (
    <div
      className={`rounded-xl border border-slate-200 bg-white ${
        compact ? 'p-3' : 'p-4'
      } shadow-sm`}
    >
      <div className="flex items-start gap-2.5">
        {index !== undefined && (
          <span className="mt-0.5 shrink-0 rounded-md bg-[#0F172A] px-2 py-0.5 text-[10px] font-bold text-[#D97706]">
            S{index + 1}
          </span>
        )}
        <Icon className="mt-0.5 h-4 w-4 shrink-0 text-[#D97706]" />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <p className="text-sm font-semibold leading-snug text-[#0F172A]">
              {source.title}
            </p>
            {!compact && (
              <span
                className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${statusClasses(
                  source.status
                )}`}
              >
                {statusLabel(t, source.status)}
              </span>
            )}
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-slate-500">
            <span className="font-medium text-[#D97706]">
              {sourceTypeLabel(t, source.sourceType)}
            </span>
            {meta && <span>{meta}</span>}
            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-600">
              {source.language}
            </span>
            {!compact && source.score > 0 && (
              <span className="text-slate-400">relevance {source.score.toFixed(2)}</span>
            )}
          </div>
          {source.snippet && (
            <p
              className={`mt-2 text-xs leading-relaxed text-slate-700 ${
                compact ? 'line-clamp-3' : ''
              }`}
            >
              {source.snippet}
            </p>
          )}
          {!compact && source.text && source.text !== source.snippet && (
            <details className="mt-2 text-xs text-slate-600">
              <summary className="inline-flex cursor-pointer items-center gap-1 font-medium text-[#0F172A] hover:text-[#D97706]">
                <BookOpen className="h-3.5 w-3.5" />
                View extracted text
              </summary>
              <p className="mt-2 whitespace-pre-wrap rounded-lg bg-[#FAFAF9] p-3 leading-relaxed">
                {source.text}
              </p>
            </details>
          )}
        </div>
      </div>
    </div>
  );
}
