from __future__ import annotations

import argparse
import asyncio
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import numpy as np  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.rag.corpus import build_corpus  # noqa: E402
from app.rag.index import build_bm25_index, save_index  # noqa: E402
from app.services.gemini import GeminiClient  # noqa: E402


def log(message: str) -> None:
    print(message, flush=True)


async def embed_chunks(chunks: list[dict], client: GeminiClient, batch_size: int = 50) -> np.ndarray:
    if not client.live:
        raise SystemExit(
            "GEMINI_API_KEY is required for --embeddings. Remove the flag to build a BM25 index."
        )
    texts = [
        f"{chunk.get('title', '')}\n{chunk.get('text', '')}"[:6000]
        for chunk in chunks
    ]
    vectors: list[list[float]] = []
    total = len(texts)
    started = time.time()
    for start in range(0, total, batch_size):
        batch = texts[start : start + batch_size]
        batch_vectors = await client.embed_texts(batch, task_type="RETRIEVAL_DOCUMENT", batch_size=batch_size)
        vectors.extend(batch_vectors)
        done = min(start + batch_size, total)
        elapsed = time.time() - started
        log(f"  embedded {done}/{total} chunks ({elapsed:.0f}s)")
    matrix = np.asarray(vectors, dtype=np.float32)
    if matrix.ndim != 2 or matrix.shape[0] != total:
        raise SystemExit("Embedding provider returned an unexpected shape.")
    return matrix


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the WakeelSaab RAG corpus index.")
    parser.add_argument("--corpus", type=Path, default=None, help="Folder with PDFs and train.jsonl")
    parser.add_argument("--out", type=Path, default=None, help="Index output folder")
    parser.add_argument(
        "--embeddings",
        action="store_true",
        help="Also build Gemini dense embeddings for hybrid retrieval (requires GEMINI_API_KEY).",
    )
    parser.add_argument("--batch-size", type=int, default=50, help="Embedding batch size")
    args = parser.parse_args()

    settings = get_settings()
    corpus_dir = args.corpus or settings.corpus_dir
    index_dir = args.out or settings.index_dir
    if not corpus_dir.exists():
        raise SystemExit(f"Corpus folder not found: {corpus_dir}")

    started = time.time()
    log(f"Corpus folder : {corpus_dir}")
    log(f"Index folder  : {index_dir}")
    chunks, stats, acts = build_corpus(corpus_dir, log=log)
    if not chunks:
        raise SystemExit("No corpus chunks were created. Check that PDFs and train.jsonl exist.")
    log(f"Corpus built: {len(chunks)} chunks from {stats['acts']} act files and {stats['qa_pairs']} Q&A pairs.")

    embeddings = None
    embedding_dim = None
    if args.embeddings:
        log("Building dense embeddings with Gemini (this can take several minutes)...")
        client = GeminiClient(settings)
        embeddings = asyncio.run(embed_chunks(chunks, client, batch_size=args.batch_size))
        embedding_dim = int(embeddings.shape[1])
        log(f"Embeddings ready: shape={embeddings.shape}")

    log("Building BM25 inverted index ...")
    index = build_bm25_index(chunks, stats, acts, embeddings=embeddings, embedding_dim=embedding_dim)
    target = save_index(index, index_dir)
    elapsed = time.time() - started
    log(f"Done in {elapsed:.1f}s -> {target}")
    log(f"Retrieval mode: {index.retrieval_mode}")
    log(f"Skipped/unreadable files: {', '.join(stats.get('skipped_files') or []) or 'none'}")


if __name__ == "__main__":
    main()
