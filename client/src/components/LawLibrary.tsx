import { FormEvent, useEffect, useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  Database,
  FileText,
  Languages,
  Library,
  Loader2,
  RefreshCw,
  Scale,
  Search,
} from 'lucide-react';
import { UIStrings } from '../i18n/translations';
import { fetchCorpus, searchLaw } from '../services/api';
import { ActInfo, CorpusResponse, LanguageMode, Source } from '../types/legal';
import { SourceCard, statusLabel } from './SourceCard';

interface LawLibraryProps {
  t: UIStrings;
  language: LanguageMode;
}

type FilterId = 'all' | 'en' | 'hi' | 'current' | 'repealed';

const TRY_QUERIES = [
  'section 138 cheque dishonour',
  'BNS cheating section 318',
  'RTI first appeal time limit',
  'tenant eviction rent arrears',
];

function formatDate(value: string): string {
  if (!value) return '—';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString();
}

export function LawLibrary({ t, language }: LawLibraryProps) {
  const [corpus, setCorpus] = useState<CorpusResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Source[]>([]);
  const [searchedQuery, setSearchedQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [filter, setFilter] = useState<FilterId>('all');

  async function loadCorpus() {
    setIsLoading(true);
    setLoadError(null);
    try {
      const data = await fetchCorpus();
      setCorpus(data);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : t.errorGeneric);
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadCorpus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function runSearch(term?: string) {
    const q = (term ?? query).trim();
    if (q.length < 2) return;
    setIsSearching(true);
    setSearchError(null);
    setHasSearched(true);
    setSearchedQuery(q);
    try {
      const data = await searchLaw(q, language, 8);
      setResults(data.results);
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : t.errorGeneric);
      setResults([]);
    } finally {
      setIsSearching(false);
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    void runSearch();
  }

  function handleTry(term: string) {
    setQuery(term);
    void runSearch(term);
  }

  const filters: Array<{ id: FilterId; label: string }> = [
    { id: 'all', label: t.libraryFilterAll },
    { id: 'en', label: t.libraryFilterEnglish },
    { id: 'hi', label: t.libraryFilterHindi },
    { id: 'current', label: t.libraryFilterCurrent },
    { id: 'repealed', label: t.libraryFilterRepealed },
  ];

  const acts: ActInfo[] = (corpus?.acts ?? []).filter((act) => {
    if (filter === 'en') return act.language === 'en';
    if (filter === 'hi') return act.language === 'hi';
    if (filter === 'current') return act.status === 'current';
    if (filter === 'repealed') return act.status === 'repealed';
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#0F172A] text-[#D97706]">
            <Library className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-[#0F172A] sm:text-xl">{t.libraryTitle}</h2>
            <p className="mt-1 max-w-3xl text-xs leading-relaxed text-slate-600 sm:text-sm">
              {t.librarySubtitle}
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t.librarySearchPlaceholder}
              maxLength={500}
              className="w-full rounded-xl border border-slate-300 bg-[#FAFAF9] py-2.5 pl-9 pr-3 text-sm text-[#0F172A] placeholder:text-slate-400 focus:border-[#D97706] focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={query.trim().length < 2 || isSearching}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#0F172A] px-5 py-2.5 text-sm font-semibold text-[#FAFAF9] hover:bg-slate-800 disabled:opacity-40 transition cursor-pointer"
          >
            {isSearching ? (
              <Loader2 className="h-4 w-4 animate-spin text-[#D97706]" />
            ) : (
              <Search className="h-4 w-4 text-[#D97706]" />
            )}
            {t.librarySearchButton}
          </button>
        </form>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-medium text-slate-500">{t.libraryTry}</span>
          {TRY_QUERIES.map((term) => (
            <button
              key={term}
              type="button"
              disabled={isSearching}
              onClick={() => handleTry(term)}
              className="rounded-full border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium text-[#0F172A] hover:border-[#D97706] hover:bg-amber-50/50 disabled:opacity-50 transition cursor-pointer"
            >
              {term}
            </button>
          ))}
        </div>
      </div>

      {isSearching && (
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-600 shadow-sm">
          <Loader2 className="h-4 w-4 animate-spin text-[#D97706]" />
          {t.librarySearching}
        </div>
      )}

      {searchError && (
        <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{searchError}</span>
        </div>
      )}

      {hasSearched && !isSearching && !searchError && (
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-base font-bold text-[#0F172A]">{t.libraryResultsTitle}</h3>
            <span className="truncate text-xs text-slate-500">“{searchedQuery}”</span>
          </div>
          {results.length > 0 ? (
            <div className="space-y-2.5">
              {results.map((source, idx) => (
                <SourceCard key={`${source.id}-${idx}`} t={t} source={source} index={idx} />
              ))}
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-500">
              {t.libraryNoResults}
            </div>
          )}
        </div>
      )}

      {isLoading ? (
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600 shadow-sm">
          <Loader2 className="h-4 w-4 animate-spin text-[#D97706]" />
          {t.connecting}
        </div>
      ) : loadError ? (
        <div className="flex flex-col items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-800">
          <div className="flex items-start gap-2">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{loadError}</span>
          </div>
          <button
            type="button"
            onClick={() => void loadCorpus()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-semibold text-red-800 hover:bg-red-100 transition cursor-pointer"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            {t.retry}
          </button>
        </div>
      ) : corpus ? (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <Database className="h-3.5 w-3.5 text-[#D97706]" />
                {t.libraryStatsChunks}
              </div>
              <p className="mt-2 text-2xl font-bold text-[#0F172A]">
                {corpus.stats.chunks.toLocaleString()}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-500">
                {corpus.stats.retrieval.toUpperCase()} · {corpus.stats.statuteChunks.toLocaleString()} statute /{' '}
                {corpus.stats.qaChunks.toLocaleString()} Q&A
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <BookOpen className="h-3.5 w-3.5 text-[#D97706]" />
                {t.libraryStatsActs}
              </div>
              <p className="mt-2 text-2xl font-bold text-[#0F172A]">
                {corpus.stats.acts.toLocaleString()}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-500">
                {corpus.stats.languages.join(' · ')}
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <Scale className="h-3.5 w-3.5 text-[#D97706]" />
                {t.libraryStatsQa}
              </div>
              <p className="mt-2 text-2xl font-bold text-[#0F172A]">
                {corpus.stats.qaPairs.toLocaleString()}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-500">curated Q&A</p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <FileText className="h-3.5 w-3.5 text-[#D97706]" />
                {t.libraryStatsBuilt}
              </div>
              <p className="mt-2 text-sm font-semibold leading-snug text-[#0F172A]">
                {formatDate(corpus.stats.builtAt)}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-500">
                {corpus.stats.embeddingDim ? `Hybrid · ${corpus.stats.embeddingDim}d` : 'BM25 lexical'}
              </p>
            </div>
          </div>

          {corpus.stats.skippedFiles.length > 0 && (
            <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                Some files could not be indexed: {corpus.stats.skippedFiles.join(', ')}.
              </span>
            </div>
          )}

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Languages className="h-4 w-4 text-[#D97706]" />
                <h3 className="text-base font-bold text-[#0F172A]">{t.libraryActsTitle}</h3>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {filters.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setFilter(item.id)}
                    className={`rounded-full px-3 py-1 text-[11px] font-semibold transition cursor-pointer ${
                      filter === item.id
                        ? 'bg-[#0F172A] text-[#FAFAF9]'
                        : 'border border-slate-300 bg-white text-slate-600 hover:border-[#D97706] hover:text-[#0F172A]'
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </div>

            {acts.length > 0 ? (
              <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
                {acts.map((act) => (
                  <div
                    key={`${act.code}-${act.language}`}
                    className="rounded-xl border border-slate-200 bg-[#FAFAF9] p-4"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="text-sm font-semibold leading-snug text-[#0F172A]">
                          {act.name}
                        </p>
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          {act.shortName || act.code}
                        </p>
                      </div>
                      <span
                        className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${
                          act.status === 'current'
                            ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                            : act.status === 'repealed'
                              ? 'border-amber-200 bg-amber-50 text-amber-900'
                              : 'border-slate-200 bg-white text-slate-600'
                        }`}
                      >
                        {statusLabel(t, act.status)}
                      </span>
                    </div>
                    {act.description && (
                      <p className="mt-2 text-xs leading-relaxed text-slate-600">
                        {act.description}
                      </p>
                    )}
                    <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-500">
                      <span className="rounded bg-white px-1.5 py-0.5 font-semibold uppercase text-slate-600">
                        {act.language}
                      </span>
                      <span>{act.chunks.toLocaleString()} chunks</span>
                      <span>{act.pages.toLocaleString()} pages</span>
                      {act.replacedBy && <span>replaced by {act.replacedBy}</span>}
                      {act.replaces && <span>replaces {act.replaces}</span>}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-4 rounded-xl bg-[#FAFAF9] p-4 text-sm text-slate-500">
                {t.libraryNoActs}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600 shadow-sm">
            <ArrowRight className="h-4 w-4 text-[#D97706]" />
            <span>
              {t.disclaimerTitle} — {t.disclaimerBody}
            </span>
          </div>
        </>
      ) : null}
    </div>
  );
}
