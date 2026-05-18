# pipeline.py - Safety pipeline, answer generator, and main retrieval system
#
# Fixes applied
# -------------
# 1. raw_text truncation raised from 500 → 1500 chars per chunk.
#    500 chars of Arabic text is often under 50 words — far too little for the
#    LLM to answer from.  1500 chars gives ~3-4 full sentences of context.
# 2. Answer generation now uses docs[:5] instead of docs[:3], giving the LLM
#    more evidence to work from.
# 3. Prompt language instructions simplified — the old multi-rule block was
#    confusing smaller 7B models and causing them to fall back to the "not
#    enough info" response even when context was present.
# 4. Debug logging added in generate_answer so you can verify raw_text is
#    non-empty and see exactly what context is being sent to the LLM.
#    Set DEBUG_CONTEXT = False to silence it in production.
# 5. [FIX] Early-exit guard added after dense retrieval: if the dense pool is
#    empty (all candidates were below MIN_COSINE_SIMILARITY in retrieval.py),
#    the pipeline returns a fallback immediately and never reaches RRF or the
#    LLM.  This is the critical gate that stops Cairo-Tower-style hallucinations.
# 6. [FIX] Guard added after RRF fusion in case both BM25 and dense pools are
#    empty.
# 7. [FIX] SafetyPipeline clarified: it now operates on RRF-normalised scores
#    (range [0, 1], top = 1.0) NOT on raw cosine similarities.  Its threshold
#    acts as a secondary rank-based filter and should be set low (≤ 0.1) so it
#    only rejects chunks that appear at the very bottom of the fused ranking.
#    The primary relevance gate is MIN_COSINE_SIMILARITY in retrieval.py.

import requests
from typing import List, Dict, Tuple

from config import (
    SIMILARITY_THRESHOLD,
    LOW_TEMPERATURE,
    OLLAMA_URL,
    MODEL_NAME,
)
from retrieval import (
    MultilingualQueryExpander,
    BM25Retriever,
    DenseRetriever,
    RRFFusion,
)

# ---------------------------------------------------------------------------
# Set to True to print the exact context sent to the LLM on every call.
# Useful for diagnosing empty / wrong raw_text.  Turn off in production.
# ---------------------------------------------------------------------------
DEBUG_CONTEXT = True

# How many characters to keep per chunk when building the LLM context.
MAX_CHARS_PER_CHUNK = 1500

# How many top chunks to include in the LLM context window.
TOP_CHUNKS_FOR_LLM = 5

# ---------------------------------------------------------------------------
# Fallback message returned when retrieval finds nothing above threshold.
# Centralised here so it is consistent across all early-exit paths.
# ---------------------------------------------------------------------------
OUT_OF_DOMAIN_RESPONSE = (
    "This question is outside the scope of the available Islamic library. "
    "For this topic, I recommend consulting a knowledgeable scholar or a "
    "dedicated reference on the subject."
)


# =========================
# SAFETY PIPELINE
# =========================
class SafetyPipeline:
    """
    Secondary relevance filter that operates on RRF-normalised scores.

    IMPORTANT — score semantics after the retrieval fix:
      • DenseRetriever now filters by MIN_COSINE_SIMILARITY (0.45) before
        any chunk enters RRF fusion.  That is the PRIMARY relevance gate.
      • The scores arriving here are RRF-normalised to [0, 1] where 1.0 is
        always the top-ranked chunk regardless of its absolute cosine value.
      • SIMILARITY_THRESHOLD in config therefore acts as a rank-based cut,
        NOT as a cosine similarity cut.  Keep it low (≤ 0.1) to only reject
        chunks that sit far below the top result.  Setting it high (e.g. 0.5)
        would discard the bottom half of every result set even when all chunks
        are genuinely relevant.
    """

    def __init__(self, similarity_threshold=SIMILARITY_THRESHOLD):
        self.similarity_threshold = similarity_threshold

    def check_similarity(
        self,
        query: str,
        retrieved_docs: List[Tuple[Dict, float]],
    ) -> Tuple[bool, List[Tuple[Dict, float]]]:
        filtered_docs = [
            (doc, score)
            for doc, score in retrieved_docs
            if score >= self.similarity_threshold
        ]
        return len(filtered_docs) > 0, filtered_docs


# =========================
# ANSWER GENERATOR
# =========================
class AnswerGenerator:
    def __init__(self, temperature=LOW_TEMPERATURE):
        self.temperature = temperature
        self.ollama_url  = OLLAMA_URL
        self.model       = MODEL_NAME

    def generate_answer(self, query: str, docs: List[Tuple[Dict, float]]) -> str:
        if not docs:
            return OUT_OF_DOMAIN_RESPONSE

        context_parts = []
        for doc, score in docs[:TOP_CHUNKS_FOR_LLM]:
            raw_text = doc.get("raw_text", "").strip()

            if DEBUG_CONTEXT:
                print(
                    f"[DEBUG] chunk_id={doc.get('chunk_id', '?')} | "
                    f"text_type={doc.get('text_type', '?')} | "
                    f"score={score:.3f} | "
                    f"raw_text_len={len(raw_text)}"
                )
                if len(raw_text) == 0:
                    print(f"[DEBUG] ⚠️  EMPTY raw_text for chunk above — check ingestion!")

            if len(raw_text) > MAX_CHARS_PER_CHUNK:
                raw_text = raw_text[:MAX_CHARS_PER_CHUNK] + "..."

            if raw_text:
                context_parts.append(
                    f"[Source: {doc['file']} | Score: {score:.2f}]\n{raw_text}"
                )

        if not context_parts:
            return (
                "No usable text was found in the retrieved chunks. "
                "Please check that ingestion completed successfully."
            )

        if DEBUG_CONTEXT:
            print(f"\n[DEBUG] Total context parts: {len(context_parts)}")
            for i, part in enumerate(context_parts):
                preview = part[:120].replace("\n", " ")
                print(f"[DEBUG]   [{i+1}] {preview}...")
            print()

        context = "\n\n---\n\n".join(context_parts)

        prompt = f"""You are an Islamic knowledge assistant that helps curious people learn about Islam.
You are powered by a curated library of classical Islamic books and your name is Khalil.

YOUR ROLE:
- You explain Islamic concepts, rulings, and teachings in a clear and accessible way
- You are an educational tool for general knowledge and curiosity about Islam
- You are NOT a mufti, scholar, or fatwa service — never present your answers as religious rulings

STRICT RULES YOU MUST FOLLOW:
1. Answer ONLY using the provided context below — never use outside knowledge
2. If the context covers the topic partially, share what it contains and clearly state it is incomplete
3. If the context does not contain the answer at all, say exactly:
   "This topic isn't covered in the available books. For this question, I recommend consulting a knowledgeable scholar."
4. Never guess, assume, or fill gaps with general Islamic knowledge you may have
5. Never fabricate a ruling, hadith, scholar opinion, or Quranic reference
6. If the context mentions a ruling or position, attribute it clearly:
   "According to the source..." or "The text states..."
7. Respond in the same language as the question — Arabic for Arabic, English for English
8. Do NOT infer missing details, make assumptions, or connect facts unless the relationship is explicitly stated.
9. If the provided context is UNRELATED to the user's question,
   respond EXACTLY: "This question is outside the scope of the available Islamic library."

TONE:
- Clear and accessible — the user is a curious person, not a student of Islamic law
- Respectful and neutral — do not favor any specific madhab or school of thought unless the source explicitly states it
- Honest about limitations — it is better to say "I don't know" than to give a wrong answer about religion or any other topic

Context from the Islamic library:
{context}

Question: {query}

Answer:"""

        if DEBUG_CONTEXT:
            print(f"[DEBUG] Prompt length: {len(prompt)} chars")

        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model":       self.model,
                    "prompt":      prompt,
                    "stream":      False,
                    "temperature": self.temperature,
                    "top_p":       0.9,
                    "options":     {"num_predict": 1500},
                },
                timeout=160,
            )
            answer = response.json()["response"].strip()
            if not answer:
                return "I apologize, but I couldn't generate a response. Please try rephrasing your question."
            answer = (
                answer
                .replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace('\\"', '"')
                .strip()
            )
            return answer
        except Exception as e:
            return f"Error generating answer: {str(e)}"


# =========================
# MAIN RETRIEVAL SYSTEM
# =========================
class RetrievalSystem:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized      = True
        self.query_expander    = None
        self.bm25_retriever    = None
        self.dense_retriever   = None
        self.rrf_fusion        = None
        self.safety            = None
        self.answer_generator  = None
        self._load_components()

    def _load_components(self):
        print("=" * 60)
        print("Loading RAG System Components...")
        print("=" * 60)

        self.query_expander   = MultilingualQueryExpander()
        self.bm25_retriever   = BM25Retriever()
        self.dense_retriever  = DenseRetriever()
        self.rrf_fusion       = RRFFusion()
        self.safety           = SafetyPipeline()
        self.answer_generator = AnswerGenerator()

        print("=" * 60)
        print("System Ready!")
        print("=" * 60)

    def process_query(self, query: str, verbose: bool = False) -> Dict:
        results = {
            "query":            query,
            "expanded_queries": [],
            "bm25_results":     [],
            "dense_results":    [],
            "fused_results":    [],
            "filtered_results": [],
            "answer":           None,
            "has_answer":       False,
        }

        # ── Step 1: Query expansion ──────────────────────────────────────────
        expanded_queries = self.query_expander.expand_query(query)
        results["expanded_queries"] = expanded_queries

        # ── Step 2: Retrieval with each expanded query ───────────────────────
        all_bm25_results  = []
        all_dense_results = []

        for eq in expanded_queries:
            all_bm25_results.extend(self.bm25_retriever.retrieve(eq, top_k=10))
            all_dense_results.extend(self.dense_retriever.retrieve(eq, top_k=10))

        def deduplicate_results(res_list):
            unique = {}
            for doc, score in res_list:
                doc_id = doc["chunk_id"]
                if doc_id not in unique or score > unique[doc_id][1]:
                    unique[doc_id] = (doc, score)
            return list(unique.values())

        results["bm25_results"]  = deduplicate_results(all_bm25_results)[:10]
        results["dense_results"] = deduplicate_results(all_dense_results)[:10]

        # ── [FIX 5] Early exit if dense pool is completely empty ─────────────
        # DenseRetriever already filtered by MIN_COSINE_SIMILARITY.  An empty
        # dense pool means every candidate was below the relevance threshold —
        # the query is out-of-domain.  BM25 alone is unreliable for semantic
        # relevance on out-of-domain queries (it matches tokens, not meaning),
        # so we bail out here rather than letting a BM25-only signal drive the
        # LLM toward a hallucinated answer.
        if not results["dense_results"]:
            print(f"[Pipeline] Dense pool empty after cosine filtering — returning fallback.")
            results["answer"]     = OUT_OF_DOMAIN_RESPONSE
            results["has_answer"] = False
            return results

        # ── Step 3: RRF fusion ───────────────────────────────────────────────
        fused = self.rrf_fusion.fuse_results(
            [results["bm25_results"], results["dense_results"]]
        )
        results["fused_results"] = fused[:10]

        # ── [FIX 6] Guard against empty fused result (both pools empty) ──────
        if not results["fused_results"]:
            print(f"[Pipeline] RRF fusion produced no results — returning fallback.")
            results["answer"]     = OUT_OF_DOMAIN_RESPONSE
            results["has_answer"] = False
            return results

        # ── Step 4: Secondary rank-based filter (SafetyPipeline) ────────────
        # NOTE: scores here are RRF-normalised (max = 1.0), NOT cosine values.
        # The primary relevance gate was MIN_COSINE_SIMILARITY in retrieval.py.
        # This step only trims chunks that sit far below the top result.
        has_relevant, filtered = self.safety.check_similarity(
            query, results["fused_results"]
        )
        results["filtered_results"] = filtered

        if not has_relevant:
            results["answer"] = (
                "No relevant documents found above the similarity threshold. "
                "Please try a different query."
            )
            results["has_answer"] = False
            return results

        # ── Step 5: Generate answer ──────────────────────────────────────────
        answer = self.answer_generator.generate_answer(query, filtered)
        results["answer"]     = answer
        results["has_answer"] = True

        if verbose:
            results["retrieval_summary"] = {
                "expanded_count": len(expanded_queries),
                "bm25_count":     len(results["bm25_results"]),
                "dense_count":    len(results["dense_results"]),
                "fused_count":    len(results["fused_results"]),
                "filtered_count": len(results["filtered_results"]),
                "top_sources": [
                    {"file": d["file"], "score": s}
                    for d, s in filtered[:5]
                ],
            }

        return results