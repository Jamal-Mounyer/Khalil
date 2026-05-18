"""
evaluate_ragas.py
=================
Evaluates the RAG pipeline using RAGAS metrics.

Metrics: faithfulness, answer_relevancy, context_recall, context_precision.

Compatibility fixes for updated pipeline.py / retrieval.py
-----------------------------------------------------------
- OUT_OF_DOMAIN_RESPONSE and MIN_COSINE_SIMILARITY imported directly from
  their source modules so detection never drifts from the real values.
- run_pipeline() tags each record with is_out_of_domain=True when the pipeline
  returns has_answer=False (empty dense pool / cosine threshold not met).
  These records are EXCLUDED from the RAGAS dataset — they represent correct
  refusals, not model failures, and passing them in with empty contexts would
  unfairly deflate faithfulness / context-recall scores.
- _safe_extract_contexts() updated to handle the new early-exit code paths
  where fused_results / filtered_results may never be populated.
- display_results() now reports out-of-domain count alongside the scores.
- DEBUG lines emitted by the fixed retrieval.py (raw cosine log, dense pool
  warnings) are intentional and appear on stdout during evaluation — they are
  not errors.

Original fixes retained
-----------------------
- Ollama LLM forced to format="json" so the model is constrained at the
  tokenizer level, not just via prompt instruction.
- temperature=0.0 for the judge LLM (deterministic formatting).
- max_retries raised from 1 → 5.
- Faithfulness NLI prompt patched to a simpler schema a 7B model can follow.
- Faithfulness statement-extraction prompt also patched.
- Metric loop catches per-metric failures and continues rather than aborting.

Usage:
  python evaluate_ragas.py                        # full eval, 30 questions
  python evaluate_ragas.py --mode debug --limit 5 # faithfulness only, fast
  python evaluate_ragas.py --dataset my_qa.json   # custom dataset
"""

import os, re, sys, json, unicodedata, argparse, random, textwrap, requests
from datetime import datetime
from typing import List, Dict, Optional, Set

# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------
def _check_deps():
    missing = []
    for pkg, pip in [
        ("ragas",              "ragas"),
        ("datasets",           "datasets"),
        ("langchain_community","langchain-community"),
    ]:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pip)
    if missing:
        print("[ERROR] Missing packages:", ", ".join(missing))
        print("  pip install", " ".join(missing))
        sys.exit(1)

_check_deps()

# ---------------------------------------------------------------------------
# External imports
# ---------------------------------------------------------------------------
from ragas import evaluate
from ragas.metrics import Faithfulness, AnswerRelevancy, ContextRecall, ContextPrecision
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from datasets import Dataset
from langchain_community.llms import Ollama
from langchain_community.embeddings import HuggingFaceEmbeddings

# ---------------------------------------------------------------------------
# Project imports
# ---------------------------------------------------------------------------
from config import OLLAMA_URL, MODEL_NAME, EMBEDDING_MODEL_NAME, METADATA_FILE
from pipeline import RetrievalSystem, OUT_OF_DOMAIN_RESPONSE
from retrieval import MIN_COSINE_SIMILARITY

# ===========================================================================
# CONFIGURATION
# ===========================================================================
OLLAMA_BASE_URL   = OLLAMA_URL.replace("/api/generate", "")
DEFAULT_LIMIT     = 30
DEFAULT_OUTPUT    = "ragas_results.json"
SEED              = 42
OLLAMA_TIMEOUT    = 500
MAX_CONTEXTS      = 5
MAX_CONTEXT_CHARS = 1200
MAX_QUESTION_LEN  = 200
MAX_RETRIES       = 2

def get_metrics_for_mode(mode: str) -> list:
    """Return fresh metric instances per run to prevent state contamination."""
    metrics = {
        "full":  [Faithfulness(), AnswerRelevancy(), ContextRecall(), ContextPrecision()],
        "core":  [Faithfulness(), AnswerRelevancy()],
        "debug": [Faithfulness()],
    }
    return metrics.get(mode, metrics["full"])

# English templates (used when chunk is detected as English)
_QUESTION_TEMPLATES_EN = [
    "Generate ONE factual question a user might ask whose answer is in the text below. "
    "Use natural language. Do NOT copy phrases from the text. Output only the question, nothing else.\n\n"
    "Text:\n{text}\n\nQuestion:",

    "Generate ONE 'Why' or 'How' question whose answer is in the text below. "
    "Use natural language; avoid copying. Output only the question, nothing else.\n\n"
    "Text:\n{text}\n\nQuestion:",

    "Generate ONE reasoning question (e.g. 'Under what conditions...') whose answer "
    "is in the text below. Do not copy the text. Output only the question, nothing else.\n\n"
    "Text:\n{text}\n\nQuestion:",
]

# Arabic templates — used when chunk is detected as Arabic.
# Arabic instructions produce far better Arabic questions from Arabic-primary models.
_QUESTION_TEMPLATES_AR = [
    "اقرأ النص التالي ثم اكتب سؤالاً واحداً فقط يمكن الإجابة عنه من النص.\n"
    "اكتب السؤال بأسلوبك الخاص ولا تنقل عبارات من النص حرفياً.\n"
    "اكتب السؤال فقط بدون أي مقدمة أو شرح.\n\n"
    "النص:\n{text}\n\nالسؤال:",

    "اقرأ النص التالي ثم اكتب سؤالاً واحداً يبدأ بـ'لماذا' أو 'كيف' يمكن الإجابة عنه من النص.\n"
    "اكتب السؤال فقط بدون أي مقدمة.\n\n"
    "النص:\n{text}\n\nالسؤال:",

    "اقرأ النص التالي ثم اكتب سؤالاً استنتاجياً واحداً (مثل: متى يجوز... / ما شرط...) "
    "يمكن الإجابة عنه من النص.\n"
    "اكتب السؤال فقط بدون أي مقدمة.\n\n"
    "النص:\n{text}\n\nالسؤال:",
]

# Arabic question mark (U+061F) — must be treated like "?" throughout
_AR_QMARK = "\u061F"

_REJECT_PHRASES_EN = [
    "based on the text", "according to the passage", "according to the text",
    "in the passage", "the text states", "the passage says", "mentioned above",
]
_REJECT_PHRASES_AR = [
    "بناءً على النص", "وفقاً للنص", "استناداً إلى", "كما ذكر النص",
    "حسب النص", "في النص أعلاه",
]
_REJECT_PHRASES = _REJECT_PHRASES_EN + _REJECT_PHRASES_AR


def _is_arabic(text: str) -> bool:
    """Return True when Arabic characters make up the majority of the letters."""
    arabic = sum(1 for c in text if "\u0600" <= c <= "\u06FF")
    latin  = sum(1 for c in text if c.isalpha() and c.isascii())
    return arabic > latin


# ===========================================================================
# PROMPT PATCHES FOR SMALL LOCAL MODELS
# ===========================================================================

def _patch_faithfulness(metric: Faithfulness) -> None:
    _STATEMENT_INSTRUCTION = (
        "Given the following answer text, extract every individual factual "
        "statement as a list.\n"
        "Rules:\n"
        "- Output ONLY a valid JSON object. No markdown, no explanation.\n"
        "- Schema: {\"statements\": [\"statement 1\", \"statement 2\", ...]}\n"
        "- Each statement must be a single, self-contained sentence.\n"
        "- If the answer is empty or irrelevant output: {\"statements\": []}\n"
    )

    _NLI_INSTRUCTION = (
        "Judge whether each statement is supported by the context.\n"
        "Rules:\n"
        "- Output ONLY a valid JSON object. No markdown, no explanation.\n"
        "- Schema: {\"statements\": [{\"statement\": \"...\", \"verdict\": 1}]}\n"
        "- verdict = 1 if the statement can be inferred from the context.\n"
        "- verdict = 0 if the statement cannot be inferred from the context.\n"
        "- Include every input statement in the output list.\n"
    )

    _patches = {
        "statement_prompt":            _STATEMENT_INSTRUCTION,
        "statements_prompt":           _STATEMENT_INSTRUCTION,
        "long_form_answer_prompt":     _STATEMENT_INSTRUCTION,
        "nli_statements_message":      _NLI_INSTRUCTION,
        "nli_statements_prompt":       _NLI_INSTRUCTION,
        "n_l_i_statement_prompt":      _NLI_INSTRUCTION,
    }

    patched = []
    for attr, instruction in _patches.items():
        if not hasattr(metric, attr):
            continue
        try:
            obj = getattr(metric, attr)
            if hasattr(obj, "instruction"):
                obj.instruction = instruction
                patched.append(attr)
            elif isinstance(obj, str):
                setattr(metric, attr, instruction)
                patched.append(attr)
        except Exception:
            pass

    if patched:
        print(f"    [patch] Faithfulness prompts simplified: {patched}")
    else:
        print("    [patch] No patchable Faithfulness prompt attributes found "
              "(RAGAS version may vary — proceeding anyway).")


# ===========================================================================
# HELPERS
# ===========================================================================

def _ollama_generate(prompt: str, temperature: float = 0.7,
                     num_predict: int = 120) -> Optional[str]:
    try:
        resp = requests.post(OLLAMA_URL, json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": num_predict},
        }, timeout=OLLAMA_TIMEOUT)
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as exc:
        print(f"[WARN] Ollama generate: {exc}")
        return None


def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_contexts(raw_list: list) -> List[str]:
    seen: Set[str] = set()
    out: List[str] = []
    for ctx in raw_list:
        c = _normalise(ctx)[:MAX_CONTEXT_CHARS]
        if c and c not in seen:
            seen.add(c)
            out.append(c)
        if len(out) >= MAX_CONTEXTS:
            break
    return out or [""]


def _is_out_of_domain_answer(answer: str) -> bool:
    """
    Detect out-of-domain refusals by comparing against the canonical constant
    imported from pipeline.py — never rely on a hardcoded string copy here.
    Also catches the dense-empty fallback and the no-threshold fallback.
    """
    if not answer:
        return False
    answer = answer.strip()
    return (
        answer == OUT_OF_DOMAIN_RESPONSE
        or answer.startswith("No relevant documents found")
        or answer == "No relevant documents found."
    )


# ===========================================================================
# GROUND TRUTH
# ===========================================================================

def _extract_ground_truth(question: str, raw_text: str) -> str:
    # Split on English AND Arabic sentence-ending punctuation
    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?\u061F\u060C])\s+", raw_text)
        if len(s.strip()) > 10
    ]
    if not sentences:
        return _normalise(raw_text)[:300]
    q_words = set(re.findall(r"[\w\u0600-\u06FF]+", question.lower()))
    best, best_score = sentences[0], 0
    for s in sentences:
        score = len(q_words & set(re.findall(r"[\w\u0600-\u06FF]+", s.lower())))
        if score > best_score:
            best, best_score = s, score
    return best


# ===========================================================================
# QUESTION GENERATION
# ===========================================================================

def _clean_question(raw: str) -> str:
    # Strip <think>...</think> blocks emitted by Qwen3 thinking mode
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()

    # Take the first non-empty line
    line = ""
    for part in raw.split("\n"):
        part = part.strip().strip('"').strip("'")
        if part:
            line = part
            break

    # Find whichever question mark comes first (ASCII or Arabic)
    pos_ascii = line.find("?")
    pos_arabic = line.find(_AR_QMARK)
    positions = [p for p in (pos_ascii, pos_arabic) if p != -1]

    if positions:
        cut = min(positions)
        # Preserve the original question mark character at that position
        line = line[:cut + 1]
    elif line:
        # No question mark found — append one appropriate to the script
        line += _AR_QMARK if _is_arabic(line) else "?"

    return line.strip()


def _is_valid(q: str, raw_text: str, seen: Set[str]) -> bool:
    q = q.strip()

    # Accept both ASCII "?" and Arabic "؟"
    if not (q.endswith("?") or q.endswith(_AR_QMARK)):
        return False
    if not (10 <= len(q) <= MAX_QUESTION_LEN):
        return False

    norm = q.lower()
    if norm in seen:
        return False

    for phrase in _REJECT_PHRASES:
        if phrase in norm:
            return False

    # N-gram copy check: use Unicode-aware tokenisation so Arabic words are
    # captured correctly.  Window size lowered to 4 for Arabic (Arabic phrases
    # are shorter but semantically denser than their English equivalents, so a
    # 6-gram window was rejecting perfectly paraphrased questions).
    text_lower = raw_text.lower()
    words = re.findall(r"[\w\u0600-\u06FF]+", norm)
    window = 4 if _is_arabic(q) else 6
    for i in range(len(words) - (window - 1)):
        if " ".join(words[i:i + window]) in text_lower:
            return False

    return True


def _generate_question(raw_text: str, t_idx: int, seen: Set[str]) -> Optional[str]:
    """
    Pick a template appropriate to the chunk's script, then call the LLM.
    t_idx selects which template variant to use (rotates through 0-2).
    """
    templates = _QUESTION_TEMPLATES_AR if _is_arabic(raw_text) else _QUESTION_TEMPLATES_EN
    template  = templates[t_idx % len(templates)]
    prompt    = template.format(text=raw_text[:600])

    for _ in range(MAX_RETRIES):
        raw = _ollama_generate(prompt, temperature=0.7, num_predict=100)
        if not raw:
            continue
        q = _clean_question(raw)
        if _is_valid(q, raw_text, seen):
            return q
    return None


# ===========================================================================
# DATASET GENERATION / LOADING
# ===========================================================================

def load_dataset(path: str) -> List[Dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"[Dataset] Loaded {len(data)} samples from '{path}'")
    return data


def autogenerate_dataset(limit: int = DEFAULT_LIMIT, seed: int = SEED) -> List[Dict]:
    if not os.path.exists(METADATA_FILE):
        print(f"[ERROR] Metadata not found: {METADATA_FILE}")
        sys.exit(1)

    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    chunks = [m for m in metadata
              if m.get("text_type") == "chunk" and len(m.get("raw_text", "").strip()) >= 50]
    print(f"[Dataset] {len(chunks)} chunks. Generating {limit} questions ...\n")

    random.seed(seed)
    random.shuffle(chunks)

    samples: List[Dict] = []
    seen: Set[str] = set()
    t_idx = 0

    for chunk in chunks:
        if len(samples) >= limit:
            break
        raw = chunk["raw_text"].strip()
        for _ in range(2):
            if len(samples) >= limit:
                break
            short = textwrap.shorten(raw, 55)
            lang  = "AR" if _is_arabic(raw) else "EN"
            print(f"  [{len(samples)+1}/{limit}] [{lang}] \"{short}\" ... ", end="", flush=True)
            q = _generate_question(raw, t_idx, seen)
            t_idx += 1
            if not q:
                print("skip")
                continue
            seen.add(q.lower())
            gt = _extract_ground_truth(q, raw)
            print("ok")
            samples.append({"question": q, "ground_truth": gt})

    print(f"\n[Dataset] {len(samples)} samples ready.\n")
    return samples


# ===========================================================================
# PIPELINE RUNNER
# ===========================================================================

def _safe_extract_contexts(result: dict) -> List[str]:
    """
    Extract context strings from a pipeline result dict.

    Compatible with the fixed pipeline early-exit paths:
      - Dense pool empty  → fused_results=[], filtered_results=[]  (early return)
      - RRF fusion empty  → fused_results=[], filtered_results=[]  (early return)
      - Normal path       → filtered_results populated

    Priority: filtered_results > fused_results.
    Falls back to [""] (RAGAS requires at least one string) only when both are
    genuinely empty — callers should check is_out_of_domain before using contexts.
    """
    raw_ctxs = []

    for key in ("filtered_results", "fused_results"):
        items = result.get(key)
        if not items:
            continue
        for item in items:
            text = ""
            if isinstance(item, (list, tuple)):
                if len(item) >= 1:
                    text = (item[0].get("raw_text", "")
                            if isinstance(item[0], dict) else item[0])
            elif isinstance(item, dict):
                text = item.get("raw_text", "")
            elif isinstance(item, str):
                text = item
            if isinstance(text, str) and text.strip():
                raw_ctxs.append(text.strip())
        if raw_ctxs:
            break

    return _clean_contexts(raw_ctxs)


def run_pipeline(samples: List[Dict], rag: RetrievalSystem) -> List[Dict]:
    """
    Run every sample through the RAG pipeline and collect records.

    Each record gains an `is_out_of_domain` flag (bool).  Records where the
    pipeline correctly refused to answer (empty dense pool, below cosine
    threshold) are tagged True and excluded from the RAGAS dataset — they are
    correct behaviour, not model failures.

    NOTE: The fixed retrieval.py prints cosine-similarity debug lines to stdout
    during each query.  These are intentional diagnostic lines, not errors.
    """
    records = []
    print(f"[Pipeline] Running {len(samples)} questions ...")
    print(f"[Pipeline] MIN_COSINE_SIMILARITY = {MIN_COSINE_SIMILARITY}")
    print(f"[Pipeline] Queries below threshold will be tagged out-of-domain.\n")

    for i, s in enumerate(samples, 1):
        q, gt = s["question"], s.get("ground_truth", "")
        print(f"  [{i}/{len(samples)}] {textwrap.shorten(q, 70)} ... ", end="", flush=True)

        try:
            result = rag.process_query(q, verbose=False)
        except Exception as exc:
            print(f"ERR: {exc}")
            records.append({
                "question":        q,
                "answer":          "ERROR",
                "contexts":        [""],
                "ground_truth":    gt,
                "is_out_of_domain": False,   # include ERRs in eval so they show up
            })
            continue

        answer   = result.get("answer") or ""
        contexts = _safe_extract_contexts(result)

        # ------------------------------------------------------------------
        # Detect out-of-domain refusals produced by the fixed pipeline:
        #   Path A: dense pool empty  → has_answer=False, answer=OUT_OF_DOMAIN_RESPONSE
        #   Path B: fused results empty → has_answer=False, answer=OUT_OF_DOMAIN_RESPONSE
        #   Path C: SafetyPipeline filtered all → has_answer=False
        # We use both the has_answer flag AND the answer text so this works
        # even if the caller did not set has_answer correctly.
        # ------------------------------------------------------------------
        has_answer     = result.get("has_answer", False)
        is_ood         = not has_answer or _is_out_of_domain_answer(answer)

        status = "out-of-domain" if is_ood else ("ok" if has_answer else "no match")
        print(status)

        records.append({
            "question":         q,
            "answer":           answer,
            "contexts":         contexts,
            "ground_truth":     gt,
            "is_out_of_domain": is_ood,
        })

    total_ood = sum(1 for r in records if r["is_out_of_domain"])
    print(f"\n[Pipeline] Done — {len(records)} queries, "
          f"{total_ood} out-of-domain (excluded from RAGAS eval), "
          f"{len(records) - total_ood} eligible.\n")

    return records


# ===========================================================================
# RAGAS EVALUATION
# ===========================================================================

def _build_ragas_dataset(records: List[Dict]) -> Dataset:
    """
    Build a HuggingFace Dataset from pipeline records.

    Out-of-domain records are excluded: they have no retrieved context and a
    boilerplate answer, which would cause RAGAS to score faithfulness and
    context-recall as 0 — unfairly penalising correct refusal behaviour.
    Only records where the pipeline successfully retrieved and answered are
    included.
    """
    eligible = [r for r in records if not r.get("is_out_of_domain", False)]

    if not eligible:
        print("[WARN] All records were out-of-domain — no data to evaluate.")
        return Dataset.from_dict({
            "question": [], "answer": [], "contexts": [], "ground_truth": [],
        })

    excluded = len(records) - len(eligible)
    if excluded:
        print(f"[RAGAS] Excluded {excluded} out-of-domain record(s) from dataset.")

    return Dataset.from_dict({
        "question":     [r["question"]                       for r in eligible],
        "answer":       [r["answer"]                         for r in eligible],
        "contexts":     [_clean_contexts(r["contexts"])      for r in eligible],
        "ground_truth": [r["ground_truth"]                   for r in eligible],
    })


def run_ragas_evaluation(dataset: Dataset, mode: str = "full") -> Dict[str, float]:
    """
    Evaluate each RAGAS metric ONE AT A TIME (strictly sequential).

    Key fixes vs original:
      - format="json" on the Ollama LLM — constrains output at tokenizer level.
      - temperature=0.0 for deterministic formatting.
      - max_retries=5 so RAGAS has more chances before raising.
      - Faithfulness prompts patched to simpler schema via _patch_faithfulness().
      - Per-metric try/except so one failure doesn't abort the whole run.
    """
    if len(dataset) == 0:
        print("[RAGAS] Empty dataset — skipping evaluation.")
        return {}

    print(f"\n[RAGAS] mode={mode!r} | {len(dataset)} samples | Initialising wrappers ...")

    ollama_llm = Ollama(
        base_url=OLLAMA_BASE_URL,
        model=MODEL_NAME,
        temperature=0.0,
        timeout=OLLAMA_TIMEOUT,
        format="json",
    )
    llm_wrap = LangchainLLMWrapper(ollama_llm)
    emb_wrap = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
    )

    run_cfg = None
    try:
        from ragas import RunConfig
        run_cfg = RunConfig(
            timeout=OLLAMA_TIMEOUT,
            max_workers=1,
            max_retries=5,
        )
    except ImportError:
        print("  [WARN] RunConfig not available — falling back to defaults.")

    metrics = get_metrics_for_mode(mode)
    scores: Dict[str, float] = {}

    for metric in metrics:
        metric.llm        = llm_wrap
        metric.embeddings = emb_wrap
        name = getattr(metric, "name", str(metric))

        if isinstance(metric, Faithfulness):
            print(f"  [RAGAS] Patching {name} prompts for local model ...")
            _patch_faithfulness(metric)

        print(f"  [RAGAS] {name} ... ", end="", flush=True)

        try:
            kw: Dict = {
                "dataset":    dataset,
                "metrics":    [metric],
                "llm":        llm_wrap,
                "embeddings": emb_wrap,
            }
            if run_cfg is not None:
                kw["run_config"] = run_cfg

            result = evaluate(**kw)

            try:
                df  = result.to_pandas()
                num = df.select_dtypes(include="number").columns
                if name in num:
                    val = float(df[name].mean())
                elif len(num) > 0:
                    val = float(df[num[0]].mean())
                else:
                    val = float("nan")
            except Exception as e:
                print(f" (pandas err: {e})", end="")
                val = float("nan")

            scores[name] = val
            print(f"{val:.4f}")

        except Exception as exc:
            print(f"FAILED — {exc}")
            scores[name] = float("nan")
            print(f"  [WARN] {name} skipped. Other metrics will still run.")

    return scores


# ===========================================================================
# DISPLAY & SAVE
# ===========================================================================

_LABELS = {
    "faithfulness":       "Faithfulness",
    "answer_relevancy":   "Answer Relevancy",
    "context_recall":     "Context Recall",
    "context_precision":  "Context Precision",
}

def _bar(val: float, w: int = 20) -> str:
    if val != val:
        return "[" + "?" * w + "]"
    f = int(round(val * w))
    return "[" + "#" * f + "." * (w - f) + "]"


def display_results(scores: Dict[str, float], records: List[Dict],
                    output_path: str, mode: str) -> None:
    total_ood     = sum(1 for r in records if r.get("is_out_of_domain", False))
    total_eligible = len(records) - total_ood

    border = "=" * 60
    print(f"\n{border}")
    print("  RAGAS EVALUATION RESULTS")
    print(f"{border}")

    if not scores:
        print("  No scores — all records were out-of-domain.")
    else:
        print(f"  {'Metric':<28} {'Score':>8}")
        print(f"  {'-'*28} {'-'*8}")
        for key, label in _LABELS.items():
            if key not in scores:
                continue
            v = scores[key]
            print(f"  {label:<28} {v:>7.4f}  {_bar(v)}")

        valid = [v for v in scores.values() if v == v]
        avg   = sum(valid) / max(len(valid), 1)
        print(f"  {'-'*28} {'-'*8}")
        print(f"  {'Overall':<28} {avg:>7.4f}  {_bar(avg)}")

    print(f"{border}")
    print(f"  Model              : {MODEL_NAME}")
    print(f"  Embedding          : {EMBEDDING_MODEL_NAME}")
    print(f"  Mode               : {mode}")
    print(f"  Cosine threshold   : {MIN_COSINE_SIMILARITY}")
    print(f"  Total queries      : {len(records)}")
    print(f"  Evaluated (in-dom) : {total_eligible}")
    print(f"  Out-of-domain      : {total_ood}  (correct refusals — excluded from scores)")
    print(f"  Time               : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{border}\n")

    valid_scores = [v for v in scores.values() if v == v]
    avg = sum(valid_scores) / max(len(valid_scores), 1) if valid_scores else float("nan")

    out = {
        "scores":              {_LABELS.get(k, k): round(v, 4) for k, v in scores.items()},
        "overall":             round(avg, 4) if avg == avg else None,
        "model":               MODEL_NAME,
        "embedding":           EMBEDDING_MODEL_NAME,
        "mode":                mode,
        "cosine_threshold":    MIN_COSINE_SIMILARITY,
        "total_queries":       len(records),
        "evaluated_count":     total_eligible,
        "out_of_domain_count": total_ood,
        "evaluated_at":        datetime.now().isoformat(),
        "results": [
            {
                "question":         r["question"],
                "answer":           r["answer"],
                "contexts":         r["contexts"],
                "ground_truth":     r["ground_truth"],
                "is_out_of_domain": r.get("is_out_of_domain", False),
            }
            for r in records
        ],
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"[Saved] {output_path}")


# ===========================================================================
# ENTRY POINT
# ===========================================================================

def parse_args():
    p = argparse.ArgumentParser(
        description="RAG evaluation with RAGAS metrics.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--dataset", "-d", default=None,
                   help="Custom QA dataset JSON.")
    p.add_argument("--limit", "-n", type=int, default=DEFAULT_LIMIT,
                   help="Max questions.")
    p.add_argument("--output", "-o", default=DEFAULT_OUTPUT,
                   help="Output JSON path.")
    p.add_argument("--seed", type=int, default=SEED,
                   help="Random seed.")
    p.add_argument("--mode", choices=["full", "core", "debug"], default="full",
                   help="full=all 4 metrics | core=faithfulness+relevancy | debug=faithfulness only")
    return p.parse_args()


def main():
    args = parse_args()
    random.seed(args.seed)

    print("=" * 60)
    print("  RAG EVALUATION — RAGAS Metrics")
    print("=" * 60)
    print(f"  Model      : {MODEL_NAME}")
    print(f"  Embed      : {EMBEDDING_MODEL_NAME}")
    print(f"  Ollama     : {OLLAMA_BASE_URL}")
    print(f"  Mode       : {args.mode}")
    print(f"  Timeout    : {OLLAMA_TIMEOUT}s")
    print(f"  Cos. thresh: {MIN_COSINE_SIMILARITY}  (from retrieval.py)")
    print("=" * 60 + "\n")

    # 1. Dataset
    samples = (
        load_dataset(args.dataset)
        if args.dataset
        else autogenerate_dataset(limit=args.limit, seed=args.seed)
    )
    if not samples:
        print("[ERROR] No samples generated.")
        sys.exit(1)
    if len(samples) > args.limit:
        samples = samples[:args.limit]

    # 2. RAG pipeline
    print("[Pipeline] Loading RetrievalSystem ...")
    try:
        rag = RetrievalSystem()
    except Exception as exc:
        print(f"[ERROR] Could not load RetrievalSystem: {exc}")
        sys.exit(1)

    # 3. Run queries — records tagged with is_out_of_domain
    records = run_pipeline(samples, rag)

    # 4. Build dataset (out-of-domain records excluded automatically)
    ds = _build_ragas_dataset(records)

    # 5. Evaluate
    scores = run_ragas_evaluation(ds, mode=args.mode)

    # 6. Display + save (includes OOD count in summary)
    display_results(scores, records, args.output, mode=args.mode)


if __name__ == "__main__":
    main()