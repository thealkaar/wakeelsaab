from __future__ import annotations

import logging
import math
import pickle
import re
import threading
from array import array
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from app.rag.corpus import build_corpus
from app.utils import now_iso, tokenize

logger = logging.getLogger("wakeelsaab.index")

INDEX_VERSION = 2
INDEX_FILE = "index.pkl"

K1 = 1.5
B = 0.75

QUERY_EXPANSIONS: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (("ipc", "indian penal code"), ("bharatiya nyaya sanhita", "bns", "criminal")),
    (("crpc", "criminal procedure code"), ("bharatiya nagarik suraksha sanhita", "bnss", "criminal procedure")),
    (("evidence act", "indian evidence act"), ("bharatiya sakshya adhiniyam", "bsa", "evidence")),
    (("cheque", "check", "cheque bounce", "dishonour", "dishonor"), ("negotiable instruments", "138", "cheque")),
    (("divorce", "talaq"), ("hindu marriage", "judicial separation", "maintenance")),
    (("rent", "tenant", "landlord", "eviction"), ("transfer of property", "lease", "tenancy", "eviction", "rent control")),
    (("consumer", "defective product", "refund"), ("consumer protection", "consumer complaint", "unfair trade")),
    (("rti", "right to information"), ("public information officer", "first appeal", "information")),
    (("cyber", "online fraud", "hacking", "phishing"), ("information technology", "electronic record", "computer")),
    (("domestic violence", "abuse at home"), ("protection of women from domestic violence", "residence order", "protection order")),
    (("sexual harassment", "workplace harassment"), ("posh", "internal committee", "workplace")),
    (("cheating", "fraud"), ("cheating", "dishonestly", "induce")),
    (("maintenance", "alimony"), ("maintenance", "wife", "child", "parents")),
    (("inheritance", "property share", "ancestral"), ("hindu succession", "succession", "coparcenary")),
    (("contract", "agreement", "breach"), ("indian contract act", "breach", "damages", "agreement")),
    (("arrest", "police custody", "bail"), ("bnss", "bail", "arrest", "custody")),
    (("fir", "police complaint"), ("bnss", "first information report", "cognizable")),
    (("limitation", "time barred", "deadline"), ("limitation act", "period", "time limit")),
    (("property", "sale deed", "registry"), ("transfer of property", "registration", "sale")),
]

NUMBER_WORDS: dict[int, str] = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight",
    9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
    15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen",
    20: "twenty", 21: "twenty one", 30: "thirty", 40: "forty", 45: "forty five",
    50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety", 100: "hundred",
}
WORD_NUMBERS: dict[str, str] = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
    "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12",
    "thirteen": "13", "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
    "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30", "forty": "40",
    "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90",
}


def _number_expansions(query: str) -> list[str]:
    additions: list[str] = []
    for token in query.lower().split():
        cleaned = token.strip(".,;:()?!'\"")
        if cleaned.isdigit():
            value = int(cleaned)
            if value in NUMBER_WORDS:
                additions.append(NUMBER_WORDS[value])
        elif cleaned in WORD_NUMBERS:
            additions.append(WORD_NUMBERS[cleaned])
    return additions


def expand_query(query: str) -> str:
    lower = f" {query.lower()} "
    additions: list[str] = _number_expansions(query)
    for triggers, expansions in QUERY_EXPANSIONS:
        if any(trigger in lower for trigger in triggers):
            additions.extend(expansions)
    if additions:
        return query + " " + " ".join(additions)
    return query


def _normalize_scores(scores: dict[int, float]) -> dict[int, float]:
    if not scores:
        return {}
    top = max(scores.values())
    if top <= 0:
        return {}
    return {doc_id: value / top for doc_id, value in scores.items()}


class BM25Index:
    """Compact in-memory BM25 inverted index over corpus chunks."""

    def __init__(
        self,
        chunks: list[dict],
        postings: dict[str, array],
        doc_lens: np.ndarray,
        idf: dict[str, float],
        avgdl: float,
        stats: dict[str, Any],
        acts: list[dict],
        embeddings: np.ndarray | None = None,
        embedding_dim: int | None = None,
    ) -> None:
        self.chunks = chunks
        self.postings = postings
        self.doc_lens = doc_lens
        self.idf = idf
        self.avgdl = avgdl or 1.0
        self.stats = stats
        self.acts = acts
        self.embeddings = embeddings
        self.embedding_dim = embedding_dim
        self.n_docs = len(chunks)

    @property
    def retrieval_mode(self) -> str:
        return "hybrid" if self.embeddings is not None else "bm25"

    def search(
        self,
        query: str,
        k: int = 6,
        language: str | None = None,
        min_score: float = 0.0,
        query_vector: list[float] | None = None,
    ) -> list[dict]:
        if not query.strip() or self.n_docs == 0:
            return []
        expanded = expand_query(query)
        tokens = tokenize(expanded)
        if not tokens:
            return []
        lower_query = f" {query.lower()} "
        section_mentions = {
            match.lower()
            for match in re.findall(
                r"\b(?:section|sec\.?|s\.|article|art\.?|rule)\s*([0-9]+[a-z]?)\b",
                lower_query,
            )
        }

        raw_scores: dict[int, float] = defaultdict(float)
        for term in set(tokens):
            idf = self.idf.get(term)
            postings = self.postings.get(term)
            if idf is None or postings is None:
                continue
            for pos in range(0, len(postings), 2):
                doc_id = postings[pos]
                tf = postings[pos + 1]
                dl = self.doc_lens[doc_id]
                denom = tf + K1 * (1.0 - B + B * dl / self.avgdl)
                raw_scores[doc_id] += idf * (tf * (K1 + 1.0)) / denom

        if not raw_scores:
            return []

        # Keep a generous candidate set, then apply metadata boosts.
        candidates = sorted(raw_scores.items(), key=lambda kv: kv[1], reverse=True)[: max(k * 12, 60)]
        boosted: dict[int, float] = {}
        asking_old_law = any(
            token in lower_query
            for token in (" ipc ", " crpc ", " indian penal code", " criminal procedure code", " evidence act", " 1860", " 1973", " 1872")
        )
        for doc_id, score in candidates:
            chunk = self.chunks[doc_id]
            status = chunk.get("status", "current")
            if status == "current":
                score *= 1.12
            elif status == "repealed":
                score *= 1.0 if asking_old_law else 0.78
            if language:
                chunk_lang = chunk.get("language", "en")
                if chunk_lang == language:
                    score *= 1.15
                elif language == "hi" and chunk_lang != "hi":
                    score *= 0.9
            section = chunk.get("section")
            if section and section.lower() in section_mentions:
                score *= 1.35
                if re.match(rf"^\s*{re.escape(section)}\.", chunk.get("text", "")):
                    score *= 1.08
            title_lower = chunk.get("title", "").lower()
            if title_lower and title_lower in lower_query:
                score *= 1.25
            boosted[doc_id] = score

        normalized = _normalize_scores(boosted)

        lexical_ranked = sorted(boosted.items(), key=lambda kv: kv[1], reverse=True)
        if query_vector is not None and self.embeddings is not None:
            dense_ids = self._dense_rank(query_vector, max(k * 6, 40))
            lexical_order = [doc_id for doc_id, _ in lexical_ranked[: max(k * 6, 40)]]
            fused: dict[int, float] = {}
            for rank, doc_id in enumerate(lexical_order):
                fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (60 + rank + 1)
            for rank, doc_id in enumerate(dense_ids):
                fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (60 + rank + 1)
            top_fused = max(fused.values()) if fused else 1.0
            ranked = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)
            normalized = {doc_id: val / top_fused for doc_id, val in fused.items()}
        else:
            ranked = lexical_ranked

        results: list[dict] = []
        for doc_id, score in ranked:
            norm = normalized.get(doc_id, 0.0)
            if norm < min_score:
                continue
            results.append({"chunk": self.chunks[doc_id], "score": round(norm, 4), "doc_id": doc_id})
            if len(results) >= k:
                break
        return results

    def _dense_rank(self, query_vector: list[float], k: int) -> list[int]:
        if self.embeddings is None:
            return []
        query = np.asarray(query_vector, dtype=np.float32)
        if query.shape[0] != self.embeddings.shape[1]:
            return []
        norms = np.linalg.norm(self.embeddings, axis=1) * (np.linalg.norm(query) or 1.0)
        similarities = (self.embeddings @ query) / np.maximum(norms, 1e-8)
        top = np.argsort(-similarities)[:k]
        return [int(i) for i in top]

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": INDEX_VERSION,
            "built_at": self.stats.get("built_at", now_iso()),
            "chunks": self.chunks,
            "postings": self.postings,
            "doc_lens": self.doc_lens,
            "idf": self.idf,
            "avgdl": self.avgdl,
            "stats": self.stats,
            "acts": self.acts,
            "embeddings": self.embeddings,
            "embedding_dim": self.embedding_dim,
        }


def build_bm25_index(
    chunks: list[dict],
    stats: dict[str, Any],
    acts: list[dict],
    embeddings: np.ndarray | None = None,
    embedding_dim: int | None = None,
) -> BM25Index:
    postings: dict[str, array] = {}
    doc_lens = np.zeros(len(chunks), dtype=np.int32)
    doc_freq: dict[str, int] = defaultdict(int)

    for doc_id, chunk in enumerate(chunks):
        aliases = " ".join(chunk.get("aliases") or [])
        searchable = " ".join(
            part
            for part in (
                chunk.get("title", ""),
                chunk.get("act_name", ""),
                aliases,
                chunk.get("text", ""),
            )
            if part
        )
        tokens = tokenize(searchable)
        doc_lens[doc_id] = len(tokens)
        counts: dict[str, int] = {}
        for token in tokens:
            counts[token] = counts.get(token, 0) + 1
        for token, tf in counts.items():
            posting = postings.get(token)
            if posting is None:
                posting = array("I")
                postings[token] = posting
            posting.append(doc_id)
            posting.append(min(tf, 65000))
            doc_freq[token] += 1

    n_docs = max(len(chunks), 1)
    avgdl = float(doc_lens.mean()) if len(doc_lens) else 1.0
    idf: dict[str, float] = {}
    for token, df in doc_freq.items():
        idf[token] = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))

    stats = dict(stats)
    stats["retrieval"] = "hybrid" if embeddings is not None else "bm25"
    stats["embedding_dim"] = embedding_dim
    return BM25Index(
        chunks=chunks,
        postings=postings,
        doc_lens=doc_lens,
        idf=idf,
        avgdl=avgdl,
        stats=stats,
        acts=acts,
        embeddings=embeddings,
        embedding_dim=embedding_dim,
    )


def save_index(index: BM25Index, index_dir: Path) -> Path:
    index_dir = Path(index_dir)
    index_dir.mkdir(parents=True, exist_ok=True)
    target = index_dir / INDEX_FILE
    tmp = index_dir / (INDEX_FILE + ".tmp")
    with tmp.open("wb") as handle:
        pickle.dump(index.to_dict(), handle, protocol=pickle.HIGHEST_PROTOCOL)
    tmp.replace(target)
    return target


def load_index(index_dir: Path) -> BM25Index | None:
    path = Path(index_dir) / INDEX_FILE
    if not path.exists():
        return None
    try:
        with path.open("rb") as handle:
            payload = pickle.load(handle)
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not load index (%s); rebuilding required.", exc)
        return None
    if not isinstance(payload, dict) or payload.get("version") != INDEX_VERSION:
        return None
    return BM25Index(
        chunks=payload["chunks"],
        postings=payload["postings"],
        doc_lens=payload["doc_lens"],
        idf=payload["idf"],
        avgdl=payload["avgdl"],
        stats=payload["stats"],
        acts=payload["acts"],
        embeddings=payload.get("embeddings"),
        embedding_dim=payload.get("embedding_dim"),
    )


def build_index(
    corpus_dir: Path,
    index_dir: Path,
    log=print,
    embeddings: np.ndarray | None = None,
    embedding_dim: int | None = None,
) -> BM25Index:
    log("Building WakeelSaab corpus index...")
    chunks, stats, acts = build_corpus(corpus_dir, log=log)
    if not chunks:
        raise RuntimeError(
            f"No corpus content found in '{corpus_dir}'. Add PDFs and train.jsonl first."
        )
    log(f"  indexing {len(chunks)} chunks with BM25 ...")
    index = build_bm25_index(chunks, stats, acts, embeddings=embeddings, embedding_dim=embedding_dim)
    target = save_index(index, index_dir)
    log(
        f"Index ready: {len(chunks)} chunks, {stats['acts']} act files, "
        f"{stats['qa_pairs']} Q&A pairs -> {target}"
    )
    return index


class CorpusManager:
    """Loads the index once and rebuilds lazily if it is missing or stale."""

    def __init__(self, corpus_dir: Path, index_dir: Path, auto_build: bool = True) -> None:
        self.corpus_dir = Path(corpus_dir)
        self.index_dir = Path(index_dir)
        self.auto_build = auto_build
        self._index: BM25Index | None = None
        self._lock = threading.Lock()

    @property
    def index(self) -> BM25Index:
        if self._index is not None:
            return self._index
        with self._lock:
            if self._index is None:
                loaded = load_index(self.index_dir)
                if loaded is None:
                    if not self.auto_build:
                        raise RuntimeError(
                            "Corpus index not built. Run: python scripts/build_index.py"
                        )
                    loaded = build_index(self.corpus_dir, self.index_dir, log=logger.info)
                self._index = loaded
        return self._index

    def reload(self) -> BM25Index:
        with self._lock:
            self._index = None
        return self.index

    def search(
        self,
        query: str,
        k: int = 6,
        language: str | None = None,
        min_score: float = 0.0,
        query_vector: list[float] | None = None,
    ) -> list[dict]:
        return self.index.search(
            query,
            k=k,
            language=language,
            min_score=min_score,
            query_vector=query_vector,
        )

    @property
    def stats(self) -> dict:
        return self.index.stats

    @property
    def acts(self) -> list[dict]:
        return self.index.acts

    @property
    def retrieval_mode(self) -> str:
        return self.index.retrieval_mode
