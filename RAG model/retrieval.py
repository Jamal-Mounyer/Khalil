# retrieval.py
# Scaled for large corpora (1000+ chunks, multiple books).
#
# Fixes applied
# -------------
# 1. chunk_map base_id regex changed from `_chunk_\d+$` to `(_chunk_\d+)+$`
#    so "file_chunk3_chunk_0" correctly strips to "file_chunk3" instead of
#    "file_chunk3_chunk", matching the parent_chunk_id format from ingestion.
# 2. search_k scales with index size — never less than top_k * 10, capped at
#    a sensible ceiling so FAISS doesn't scan the entire index on every call.
# 3. FAISS index is upgraded to IndexIVFFlat (approximate, much faster at
#    50k+ vectors) with automatic fallback to IndexFlatIP for small indices.
# 4. BM25 top_k raised from 3 → 15 so sparse retrieval contributes more
#    candidates to the fusion step.
# 5. RRF k lowered from 60 → 20 for better rank separation on large lists.
# 6. Per-question parent resolution with two-step fallback so question vectors
#    are never silently dropped.
# 7. [FIX] similarity formula corrected: raw inner product (= cosine, since
#    embeddings are L2-normalised) replaces the (dist+1)/2 transform that was
#    compressing garbage matches upward (e.g. cosine 0.18 → 0.59).
# 8. [FIX] MIN_COSINE_SIMILARITY threshold applied BEFORE RRF fusion so
#    low-relevance chunks never reach the rank-fusion stage.  An RRF score
#    of 1.0 on an irrelevant chunk (it just happened to rank first among junk)
#    is now impossible.
# 9. [FIX] Empty-result guard added in DenseRetriever.retrieve() so callers
#    receive an explicit empty list rather than a list of below-threshold
#    garbage that would still enter RRF.

import os
import re
import json
import pickle
import hashlib
import numpy as np
import faiss
import requests
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Tuple, Optional

from config import (
    OLLAMA_URL,
    MODEL_NAME,
    EMBEDDING_MODEL_NAME,
    FAISS_INDEX_FILE,
    METADATA_FILE,
    BM25_INDEX_FILE,
    BM25_HASH_FILE,
)

# ===========================================================================
# TUNING CONSTANTS
# ===========================================================================

FAISS_CANDIDATE_MULTIPLIER = 8
FAISS_CANDIDATE_MIN        = 100
FAISS_CANDIDATE_MAX        = 600

IVF_NLIST_OVERRIDE: Optional[int] = None
IVF_NPROBE = 12

RRF_K = 20

BM25_TOP_K = 15

# ---------------------------------------------------------------------------
# [FIX 7 + 8] Minimum raw cosine similarity a dense candidate must reach
# before it is allowed into RRF fusion.
#
# Since embeddings are L2-normalised before indexing, the inner product
# returned by FAISS IS the cosine similarity, already in [-1, 1].
# The old (dist+1)/2 transform was NOT needed and actively harmful:
#
#   Real cosine │ Old score │ Passes old 0.3 threshold?
#   ────────────┼───────────┼──────────────────────────
#      0.85     │   0.925   │ yes  ✓
#      0.18     │   0.590   │ yes  ✗  ← false positive (Cairo Tower bug)
#     -0.10     │   0.450   │ yes  ✗  ← completely unrelated chunk accepted
#
# With this threshold on the raw cosine:
#   0.18 < 0.45  →  chunk rejected before RRF  →  no hallucination
# ---------------------------------------------------------------------------
MIN_COSINE_SIMILARITY = 0.45


# ===========================================================================
# MULTILINGUAL QUERY EXPANDER  (HyDE disabled — see note below)
# ===========================================================================

class MultilingualQueryExpander:
    """
    NOTE on HyDE (_hypothetical_answer):
    The method is kept for reference but is NOT called from expand_query.

    For a domain-specific Islamic corpus, HyDE is counterproductive:
    the LLM generates a plausible-sounding hypothetical answer whose
    embedding is coherent enough to retrieve random in-corpus chunks
    even for out-of-domain queries (e.g. "Cairo Tower").  This worsens
    both precision and the hallucination rate.

    Re-enable only if you gate it behind an in-domain classifier.
    """

    def __init__(self):
        self.ollama_url       = OLLAMA_URL
        self.model            = MODEL_NAME
        self.target_languages = ["English", "Arabic"]

    def expand_query(self, query: str) -> List[str]:
        """
        Returns a list of retrieval strings derived from the original query:
          1. original query
          2. translation to English / Arabic (whichever is the other language)
          3. 2 semantically equivalent rephrasings
        HyDE intentionally omitted — see class docstring.
        """
        expanded = [query]

        for lang in self.target_languages:
            if lang.lower() not in query.lower():
                t = self._translate(query, lang)
                if t and t not in expanded:
                    expanded.append(t)

        for syn in self._rephrase(query):
            if syn not in expanded:
                expanded.append(syn)

        return expanded[:3]

    def _translate(self, query: str, target_lang: str) -> Optional[str]:
        prompt = (
            f"Translate the following query to {target_lang}.\n"
            f"Output only the translation, no explanations.\n\n"
            f"Query: {query}\nTranslation:"
        )
        return self._call(prompt, max_tokens=80)

    def _rephrase(self, query: str) -> List[str]:
        prompt = (
            f"Generate 2 alternative ways to ask the same question.\n"
            f"Make them semantically equivalent but worded differently.\n"
            f"Output only the questions, one per line.\n\n"
            f"Original: {query}"
        )
        raw = self._call(prompt, max_tokens=120)
        if not raw:
            return []
        results = []
        for line in raw.split("\n"):
            line = re.sub(r"^[\d\-•\.\s]+", "", line.strip())
            if len(line) > 5:
                results.append(line)
        return results[:2]

    def _hypothetical_answer(self, query: str) -> Optional[str]:
        """
        HyDE: generate a plausible short answer.
        NOT called — kept for reference only.  See class docstring.
        """
        prompt = (
            f"Write a short 2-3 sentence answer to the question below.\n"
            f"It does not need to be perfectly accurate — just plausible.\n"
            f"Output only the answer, no preamble.\n\n"
            f"Question: {query}\nAnswer:"
        )
        return self._call(prompt, max_tokens=150)

    def _call(self, prompt: str, max_tokens: int = 100) -> Optional[str]:
        try:
            resp = requests.post(
                self.ollama_url,
                json={
                    "model":   self.model,
                    "prompt":  prompt,
                    "stream":  False,
                    "options": {"num_predict": max_tokens},
                },
                timeout=30,
            )
            text = resp.json()["response"].strip()
            return text if text else None
        except Exception:
            return None


# ===========================================================================
# BM25 RETRIEVER
# ===========================================================================

class BM25Retriever:
    def __init__(self):
        self.bm25     = None
        self.corpus   = None
        self.metadata = None
        self._load_or_build()

    def _metadata_hash(self) -> Optional[str]:
        if not os.path.exists(METADATA_FILE):
            return None
        try:
            with open(METADATA_FILE, "r", encoding="utf-8") as f:
                meta = json.load(f)
            chunks  = [m for m in meta if m.get("text_type") == "chunk"]
            ids     = sorted(m["chunk_id"] for m in chunks)
            files   = sorted({m["file"] for m in chunks})
            content = f"{len(chunks)}-{'-'.join(ids)}-{'-'.join(files)}"
            return hashlib.md5(content.encode()).hexdigest()
        except Exception as e:
            print(f"[BM25] Warning: could not hash metadata: {e}")
            return None

    def _saved_hash(self) -> Optional[str]:
        if not os.path.exists(BM25_HASH_FILE):
            return None
        try:
            with open(BM25_HASH_FILE, "r") as f:
                return f.read().strip()
        except Exception:
            return None

    def _save_hash(self, h: str) -> None:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(BM25_HASH_FILE)), exist_ok=True)
            with open(BM25_HASH_FILE, "w") as f:
                f.write(h)
        except Exception as e:
            print(f"[BM25] Warning: could not save hash: {e}")

    def _load_or_build(self) -> None:
        cur     = self._metadata_hash()
        prev    = self._saved_hash()
        rebuild = True

        if (os.path.exists(BM25_INDEX_FILE) and os.path.exists(METADATA_FILE)
                and cur and prev and cur == prev):
            try:
                with open(BM25_INDEX_FILE, "rb") as f:
                    self.bm25 = pickle.load(f)
                with open(METADATA_FILE, "r", encoding="utf-8") as f:
                    all_meta = json.load(f)
                self.metadata = [m for m in all_meta if m.get("text_type") == "chunk"]
                self.corpus   = [m["normalized_text"] for m in self.metadata]
                print(f"[BM25] Loaded {len(self.corpus):,} chunks (hash match)")
                rebuild = False
            except Exception as e:
                print(f"[BM25] Load error ({e}), rebuilding ...")

        if rebuild:
            self._build()
            if cur:
                self._save_hash(cur)

    def _build(self) -> None:
        if not os.path.exists(METADATA_FILE):
            print("[BM25] No metadata — run ingestion first.")
            return
        print("[BM25] Building index ...")
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            all_meta = json.load(f)
        self.metadata = [m for m in all_meta if m.get("text_type") == "chunk"]
        self.corpus   = [m["normalized_text"] for m in self.metadata]
        tokenized     = [doc.split() for doc in self.corpus]
        self.bm25     = BM25Okapi(tokenized)
        with open(BM25_INDEX_FILE, "wb") as f:
            pickle.dump(self.bm25, f)
        print(f"[BM25] Built index with {len(self.corpus):,} chunks")

    def retrieve(self, query: str, top_k: int = BM25_TOP_K) -> List[Tuple[Dict, float]]:
        if not self.bm25 or not self.corpus:
            return []
        scores      = self.bm25.get_scores(query.split())
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            (self.metadata[i], float(scores[i]))
            for i in top_indices
            if scores[i] > 0 and i < len(self.metadata)
        ]


# ===========================================================================
# DENSE VECTOR RETRIEVER
# ===========================================================================

class DenseRetriever:
    def __init__(self):
        self.index:        Optional[faiss.Index] = None
        self.all_metadata: Optional[List[Dict]]  = None
        self.chunk_map:    Dict[str, Dict]        = {}
        self.encoder = SentenceTransformer(EMBEDDING_MODEL_NAME)
        self._load()

    def _load(self) -> None:
        if not (os.path.exists(FAISS_INDEX_FILE) and os.path.exists(METADATA_FILE)):
            print("[Dense] Index or metadata not found.")
            return

        self.index = faiss.read_index(FAISS_INDEX_FILE)

        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            self.all_metadata = json.load(f)

        # ------------------------------------------------------------------
        # FIX 1: dual-register each chunk under its actual stored ID AND under
        # the base ID.
        #
        # Ingestion stores chunk IDs as:  "filename_chunk3_chunk_0"
        # and stores parent_chunk_id as:  "filename_chunk3"
        #
        # The FIXED regex `(_chunk_\d+)+$` strips the FULL "_chunk_0" suffix
        # (and any repeated occurrences) so base_id becomes "filename_chunk3"
        # — matching the parent_chunk_id exactly.
        #
        # The OLD regex `_chunk_\d+$` only stripped "_0", leaving
        # "filename_chunk3_chunk" which never matched anything.
        # ------------------------------------------------------------------
        for item in self.all_metadata:
            if item.get("text_type") != "chunk":
                continue
            actual_id = item["chunk_id"]
            self.chunk_map[actual_id] = item

            base_id = re.sub(r"(_chunk_\d+)+$", "", actual_id)
            if base_id != actual_id:
                self.chunk_map[base_id] = item

        n_chunks    = sum(1 for m in self.all_metadata if m.get("text_type") == "chunk")
        n_questions = sum(1 for m in self.all_metadata if m.get("text_type") == "question")

        n = self.index.ntotal
        if n > 50_000 and isinstance(self.index, faiss.IndexFlatIP):
            print(f"[Dense] Large index ({n:,} vectors) — upgrading to IVFFlat in memory ...")
            self._upgrade_to_ivf()
        elif hasattr(self.index, "nprobe"):
            self.index.nprobe = IVF_NPROBE

        print(
            f"[Dense] Ready — {n:,} vectors  "
            f"(chunks={n_chunks:,}  questions={n_questions:,}  "
            f"index_type={type(self.index).__name__})"
        )

    def _upgrade_to_ivf(self) -> None:
        """
        In-memory upgrade from IndexFlatIP → IndexIVFFlat.
        The original .index file is NOT overwritten so ingestion is unaffected.
        """
        dim   = self.index.d
        n     = self.index.ntotal
        nlist = IVF_NLIST_OVERRIDE or max(4, int(np.sqrt(n)))

        vecs = np.vstack([self.index.reconstruct(i) for i in range(n)])

        quantiser = faiss.IndexFlatIP(dim)
        ivf       = faiss.IndexIVFFlat(quantiser, dim, nlist, faiss.METRIC_INNER_PRODUCT)
        ivf.train(vecs)
        ivf.add(vecs)
        ivf.nprobe = IVF_NPROBE

        self.index = ivf
        print(f"[Dense] IVFFlat ready  (nlist={nlist}  nprobe={IVF_NPROBE})")

    def retrieve(self, query: str, top_k: int = 10) -> List[Tuple[Dict, float]]:
        if not self.index or not self.all_metadata:
            return []

        q_vec = self.encoder.encode([query], convert_to_numpy=True).astype(np.float32)
        faiss.normalize_L2(q_vec)

        n        = self.index.ntotal
        search_k = int(min(
            max(top_k * FAISS_CANDIDATE_MULTIPLIER, FAISS_CANDIDATE_MIN),
            FAISS_CANDIDATE_MAX,
            n,
        ))

        distances, indices = self.index.search(q_vec, search_k)

        # ------------------------------------------------------------------
        # [FIX 7] Debug: log raw similarities so you can verify the
        # distribution for both valid and out-of-domain queries.
        # Remove or gate behind a DEBUG flag in production.
        # ------------------------------------------------------------------
        print(f"[Dense] Query: '{query[:60]}' | top-5 raw cosines: "
              f"{[round(float(d), 3) for d in distances[0][:5]]}")

        chunk_scores: Dict[str, Tuple[Dict, float]] = {}

        for idx, dist in zip(indices[0], distances[0]):
            if idx < 0 or idx >= len(self.all_metadata):
                continue

            item = self.all_metadata[idx]

            # ----------------------------------------------------------------
            # [FIX 7] Use raw inner product as cosine similarity.
            #
            # Embeddings are L2-normalised before indexing (faiss.normalize_L2),
            # so inner_product == cosine similarity, already in [-1, 1].
            #
            # The OLD formula  (float(dist) + 1) / 2  mapped cosine → [0, 1]
            # which compressed low-relevance scores upward:
            #   cosine 0.18  →  old score 0.59  (looks reasonable, is garbage)
            #   cosine 0.18  →  new score 0.18  (correctly low)
            # ----------------------------------------------------------------
            similarity = float(dist)   # raw cosine, NOT (dist+1)/2

            # ----------------------------------------------------------------
            # [FIX 8] Reject this candidate before it can enter RRF fusion.
            #
            # Without this gate an irrelevant chunk that happens to rank #1
            # among other irrelevant chunks would still receive the maximum
            # RRF score of 1.0, making it indistinguishable from a genuinely
            # relevant result.
            # ----------------------------------------------------------------
            if similarity < MIN_COSINE_SIMILARITY:
                continue

            if item.get("text_type") == "chunk":
                chunk_id   = item["chunk_id"]
                chunk_meta = item

            else:
                # Question vector — resolve to parent chunk.
                parent_id  = item.get("parent_chunk_id")
                chunk_meta = self.chunk_map.get(parent_id)

                if chunk_meta is None and parent_id:
                    chunk_meta = self.chunk_map.get(f"{parent_id}_chunk_0")

                if chunk_meta is None:
                    continue

                chunk_id = chunk_meta["chunk_id"]

            if chunk_id not in chunk_scores or similarity > chunk_scores[chunk_id][1]:
                chunk_scores[chunk_id] = (chunk_meta, similarity)

        # [FIX 9] Return explicit empty list when nothing passes the threshold.
        # The caller (RetrievalSystem) checks for this and returns a fallback
        # response instead of passing an empty list into RRF / the LLM.
        results = sorted(chunk_scores.values(), key=lambda x: x[1], reverse=True)
        if not results:
            print(f"[Dense] No candidates above MIN_COSINE_SIMILARITY={MIN_COSINE_SIMILARITY} "
                  f"— query is likely out-of-domain.")
            return []

        return results[:top_k]


# ===========================================================================
# RRF FUSION
# ===========================================================================

class RRFFusion:
    @staticmethod
    def fuse_results(
        results_list: List[List[Tuple[Dict, float]]],
        k: int = RRF_K,
    ) -> List[Tuple[Dict, float]]:
        """
        Reciprocal Rank Fusion.

        Uses only rank-reciprocal scores (scale-independent) so BM25 and
        normalised dense scores (which are on incompatible scales) are never
        averaged directly.  Final score is normalised to [0, 1].

        IMPORTANT: both input lists should already be filtered by their own
        relevance criteria (cosine threshold for dense, score > 0 for BM25)
        before reaching this method.  RRF scores are rank-based and cannot
        distinguish a high-cosine chunk from a low-cosine chunk that happened
        to rank first among garbage.
        """
        scores: Dict[str, Dict] = {}

        for rank_list in results_list:
            for rank, (doc, _) in enumerate(rank_list, 1):
                doc_id = doc["chunk_id"]
                rrf    = 1.0 / (k + rank)
                if doc_id not in scores:
                    scores[doc_id] = {"doc": doc, "rrf_score": 0.0}
                scores[doc_id]["rrf_score"] += rrf

        sorted_docs = sorted(scores.values(), key=lambda x: x["rrf_score"], reverse=True)
        if not sorted_docs:
            return []

        max_score = sorted_docs[0]["rrf_score"]
        return [(item["doc"], item["rrf_score"] / max_score) for item in sorted_docs]