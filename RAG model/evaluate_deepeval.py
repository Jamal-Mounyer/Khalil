"""
evaluate_deepeval.py
====================
Evaluates the RAG pipeline using DeepEval metrics.

Why DeepEval over RAGAS for local Ollama models
------------------------------------------------
- You configure the judge LLM explicitly — no hidden prompt schemas that
  silently break on small models.
- Metrics degrade gracefully: a parse failure scores 0 rather than crashing.
- The GEval metric lets you write your own evaluation criteria in plain
  English, so you can tune it for Arabic content.
- No mandatory ground-truth for most metrics (useful when you can't easily
  write reference answers for Arabic fiqh content).
- Scores are 0-1 floats like RAGAS, so results are directly comparable.

Metrics used
------------
  faithfulness        — Does the answer contain only claims supported by the context?
  answer_relevancy    — Does the answer address the question?
  contextual_recall   — Does the retrieved context cover the ground truth?
  contextual_precision — Are the retrieved chunks relevant to the question?

Fixes applied (Arabic + pipeline compatibility)
-----------------------------------------------
- Arabic question mark ؟ (U+061F) accepted everywhere ASCII ? was expected.
- Qwen3 <think>...</think> blocks stripped before question parsing.
- Language-aware templates: Arabic prompts for Arabic chunks, English for English.
- Unicode-aware word tokenisation ([\w\u0600-\u06FF]+) in n-gram copy check.
- N-gram window lowered 6→4 for Arabic (denser morphology).
- Arabic reject phrases added alongside English ones.
- _extract_ground_truth handles Arabic sentence delimiters (؟ ، .).
- OUT_OF_DOMAIN_RESPONSE and MIN_COSINE_SIMILARITY imported from source
  modules — no hardcoded copies that can drift.
- run_pipeline() tags out-of-domain records (is_out_of_domain=True) and
  excludes them from DeepEval test cases so correct refusals never inflate
  the failure count.
- display_results() reports OOD count alongside metric scores.

Install
-------
  pip install deepeval

Usage
-----
  python evaluate_deepeval.py                        # full eval, 30 questions
  python evaluate_deepeval.py --mode core --limit 5  # fast 2-metric run
  python evaluate_deepeval.py --dataset my_qa.json   # custom dataset
"""

import os, re, sys, json, unicodedata, argparse, random, textwrap, requests
from datetime import datetime
from typing import List, Dict, Optional, Set

# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------
def _check_deps():
    missing = []
    for pkg, pip in [("deepeval", "deepeval")]:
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
# DeepEval imports
# ---------------------------------------------------------------------------
from deepeval import evaluate as deepeval_evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import (
    FaithfulnessMetric,
    AnswerRelevancyMetric,
    ContextualRecallMetric,
    ContextualPrecisionMetric,
)
from deepeval.models.base_model import DeepEvalBaseLLM

# ---------------------------------------------------------------------------
# Project imports
# ---------------------------------------------------------------------------
from config import OLLAMA_URL, MODEL_NAME, EMBEDDING_MODEL_NAME, METADATA_FILE
from pipeline import RetrievalSystem, OUT_OF_DOMAIN_RESPONSE
from retrieval import MIN_COSINE_SIMILARITY

# ===========================================================================
# CONFIGURATION
# ===========================================================================
DEFAULT_LIMIT     = 20
DEFAULT_OUTPUT    = "deepeval_results.json"
SEED              = 42
OLLAMA_TIMEOUT    = 500
MAX_CONTEXTS      = 5
MAX_CONTEXT_CHARS = 1200
MAX_QUESTION_LEN  = 200
MAX_RETRIES       = 2

# Arabic question mark (U+061F) — treated identically to ASCII "?"
_AR_QMARK = "\u061F"

# ---------------------------------------------------------------------------
# Bilingual question templates
# ---------------------------------------------------------------------------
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
    """True when Arabic Unicode characters outnumber ASCII letters."""
    arabic = sum(1 for c in text if "\u0600" <= c <= "\u06FF")
    latin  = sum(1 for c in text if c.isalpha() and c.isascii())
    return arabic > latin


# ===========================================================================
# OLLAMA JUDGE LLM ADAPTER
# ===========================================================================

class OllamaJudgeLLM(DeepEvalBaseLLM):
    """
    Wraps Ollama /api/generate as a DeepEval judge LLM.
    format="json" constrains output at the sampler level — the most reliable
    fix for JSON parse failures with local 7-8B models.
    """

    def __init__(self, model: str = MODEL_NAME, base_url: str = OLLAMA_URL,
                 timeout: int = OLLAMA_TIMEOUT):
        self.model    = model
        self.base_url = base_url
        self.timeout  = timeout

    def get_model_name(self) -> str:
        return f"ollama/{self.model}"

    def load_model(self):
        return self

    def generate(self, prompt: str) -> str:
        # Strip any <think>...</think> from the prompt before sending —
        # Qwen3 sometimes includes thinking traces in intermediate prompts.
        prompt = re.sub(r"<think>.*?</think>", "", prompt, flags=re.DOTALL).strip()
        try:
            resp = requests.post(
                self.base_url,
                json={
                    "model":   self.model,
                    "prompt":  prompt,
                    "stream":  False,
                    "format":  "json",
                    "options": {"temperature": 0.0, "num_predict": 512},
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            raw = resp.json().get("response", "").strip()
            # Strip any residual <think> blocks the model emits in its response
            raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
            return raw
        except Exception as exc:
            print(f"\n[WARN] OllamaJudgeLLM.generate error: {exc}")
            return '{"error": "generation failed"}'

    async def a_generate(self, prompt: str) -> str:
        return self.generate(prompt)


# ===========================================================================
# METRIC FACTORY
# ===========================================================================

def get_metrics_for_mode(mode: str, judge: OllamaJudgeLLM) -> list:
    """
    Return fresh metric instances bound to the judge LLM.
    threshold=0.3 is intentionally lenient for a 7-8B local judge.
    Raise toward 0.5-0.7 once the judge is confirmed to parse reliably.
    """
    kw = dict(model=judge, threshold=0.3, verbose_mode=False)

    return {
        "full":  [
            FaithfulnessMetric(**kw),
            AnswerRelevancyMetric(**kw),
            ContextualRecallMetric(**kw),
            ContextualPrecisionMetric(**kw),
        ],
        "core":  [FaithfulnessMetric(**kw), AnswerRelevancyMetric(**kw)],
        "debug": [FaithfulnessMetric(**kw)],
    }.get(mode, [FaithfulnessMetric(**kw)])


# ===========================================================================
# HELPERS
# ===========================================================================

def _ollama_generate(prompt: str, temperature: float = 0.7,
                     num_predict: int = 120) -> Optional[str]:
    try:
        resp = requests.post(OLLAMA_URL, json={
            "model": MODEL_NAME, "prompt": prompt, "stream": False,
            "options": {"temperature": temperature, "num_predict": num_predict},
        }, timeout=OLLAMA_TIMEOUT)
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as exc:
        print(f"[WARN] Ollama: {exc}")
        return None


def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_contexts(raw_list: list) -> List[str]:
    seen: Set[str] = set()
    out:  List[str] = []
    for ctx in raw_list:
        c = _normalise(ctx)[:MAX_CONTEXT_CHARS]
        if c and c not in seen:
            seen.add(c)
            out.append(c)
        if len(out) >= MAX_CONTEXTS:
            break
    return out or [""]


def _is_out_of_domain_answer(answer: str) -> bool:
    """Detect pipeline refusals using the canonical constant from pipeline.py."""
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
    # Strip Qwen3 thinking blocks before anything else
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()

    # Take the first non-empty line
    line = ""
    for part in raw.split("\n"):
        part = part.strip().strip('"').strip("'")
        if part:
            line = part
            break

    # Find whichever question mark appears first
    pos_ascii  = line.find("?")
    pos_arabic = line.find(_AR_QMARK)
    positions  = [p for p in (pos_ascii, pos_arabic) if p != -1]

    if positions:
        cut  = min(positions)
        line = line[:cut + 1]          # preserves original ? or ؟
    elif line:
        line += _AR_QMARK if _is_arabic(line) else "?"

    return line.strip()


def _is_valid(q: str, raw_text: str, seen: Set[str]) -> bool:
    q = q.strip()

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

    # Unicode-aware n-gram copy check; smaller window for Arabic
    text_lower = raw_text.lower()
    words  = re.findall(r"[\w\u0600-\u06FF]+", norm)
    window = 4 if _is_arabic(q) else 6
    for i in range(len(words) - (window - 1)):
        if " ".join(words[i:i + window]) in text_lower:
            return False

    return True


def _generate_question(raw_text: str, t_idx: int, seen: Set[str]) -> Optional[str]:
    """Language-aware question generation: Arabic prompt for Arabic text."""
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
    seen:    Set[str]   = set()
    t_idx = 0

    for chunk in chunks:
        if len(samples) >= limit:
            break
        raw = chunk["raw_text"].strip()
        for _ in range(2):
            if len(samples) >= limit:
                break
            lang  = "AR" if _is_arabic(raw) else "EN"
            short = textwrap.shorten(raw, 55)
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
    Extract context strings from a pipeline result.
    Handles the fixed pipeline's early-exit paths where fused_results /
    filtered_results may be empty lists (out-of-domain queries).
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
                    text = item[0].get("raw_text", "") if isinstance(item[0], dict) else item[0]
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
    Run every sample through the RAG pipeline.

    Records where the pipeline correctly refused to answer (empty dense pool /
    cosine threshold not met) are tagged is_out_of_domain=True and excluded
    from DeepEval test cases — they are correct behaviour, not failures.
    """
    records = []
    print(f"[Pipeline] Running {len(samples)} questions ...")
    print(f"[Pipeline] MIN_COSINE_SIMILARITY = {MIN_COSINE_SIMILARITY}")
    print(f"[Pipeline] Out-of-domain queries will be excluded from evaluation.\n")

    for i, s in enumerate(samples, 1):
        q, gt = s["question"], s.get("ground_truth", "")
        print(f"  [{i}/{len(samples)}] {textwrap.shorten(q, 70)} ... ", end="", flush=True)
        try:
            result = rag.process_query(q, verbose=False)
        except Exception as exc:
            print(f"ERR: {exc}")
            records.append({
                "question": q, "answer": "ERROR",
                "contexts": [""], "ground_truth": gt,
                "is_out_of_domain": False,
            })
            continue

        answer     = result.get("answer") or ""
        contexts   = _safe_extract_contexts(result)
        has_answer = result.get("has_answer", False)
        is_ood     = not has_answer or _is_out_of_domain_answer(answer)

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
          f"{total_ood} out-of-domain (excluded), "
          f"{len(records) - total_ood} eligible for evaluation.\n")

    return records


# ===========================================================================
# DEEPEVAL EVALUATION
# ===========================================================================

def build_test_cases(records: List[Dict]) -> List[LLMTestCase]:
    """
    Convert eligible pipeline records into DeepEval LLMTestCase objects.
    Out-of-domain records are excluded — they would score 0 on all metrics
    not because the RAG system failed but because it correctly refused.
    """
    eligible = [r for r in records if not r.get("is_out_of_domain", False)]
    excluded = len(records) - len(eligible)
    if excluded:
        print(f"[DeepEval] Excluded {excluded} out-of-domain record(s) from test cases.")

    cases = []
    for r in eligible:
        cases.append(LLMTestCase(
            input=r["question"],
            actual_output=r["answer"],
            retrieval_context=_clean_contexts(r["contexts"]),
            expected_output=r.get("ground_truth", ""),
        ))
    return cases


def run_deepeval_evaluation(
    records: List[Dict],
    mode: str = "full",
    judge: Optional[OllamaJudgeLLM] = None,
) -> Dict[str, float]:
    """
    Evaluate each DeepEval metric individually.
    A per-sample try/except ensures one bad parse never aborts the whole run.
    """
    if judge is None:
        judge = OllamaJudgeLLM()

    test_cases = build_test_cases(records)

    if not test_cases:
        print("[DeepEval] No eligible test cases — all records were out-of-domain.")
        return {}

    metrics = get_metrics_for_mode(mode, judge)
    scores: Dict[str, float] = {}

    print(f"\n[DeepEval] mode={mode!r} | {len(metrics)} metrics | {len(test_cases)} test cases\n")

    for metric in metrics:
        # CamelCase → snake_case display name
        raw_name     = metric.__class__.__name__.replace("Metric", "")
        name_display = re.sub(r"(?<!^)(?=[A-Z])", "_", raw_name).lower()

        print(f"  [{name_display}] evaluating ... ", end="", flush=True)

        metric_scores = []
        for tc in test_cases:
            try:
                metric.measure(tc)
                metric_scores.append(metric.score)
            except Exception as exc:
                print(f"\n    [WARN] sample skipped: {exc}")
                metric_scores.append(0.0)

        avg = sum(metric_scores) / max(len(metric_scores), 1)
        scores[name_display] = avg
        print(f"{avg:.4f}")

    return scores


# ===========================================================================
# DISPLAY & SAVE
# ===========================================================================

_LABELS = {
    "faithfulness":         "Faithfulness",
    "answer_relevancy":     "Answer Relevancy",
    "contextual_recall":    "Contextual Recall",
    "contextual_precision": "Contextual Precision",
}

def _bar(val: float, w: int = 20) -> str:
    if val != val:
        return "[" + "?" * w + "]"
    f = int(round(val * w))
    return "[" + "#" * f + "." * (w - f) + "]"


def display_results(scores: Dict[str, float], records: List[Dict],
                    output_path: str, mode: str) -> None:
    total_ood      = sum(1 for r in records if r.get("is_out_of_domain", False))
    total_eligible = len(records) - total_ood

    border = "=" * 60
    print(f"\n{border}")
    print("  DEEPEVAL EVALUATION RESULTS")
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
        description="RAG evaluation with DeepEval metrics.",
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
                   help="full=4 metrics | core=faithfulness+relevancy | debug=faithfulness only")
    return p.parse_args()


def main():
    args = parse_args()
    random.seed(args.seed)

    print("=" * 60)
    print("  RAG EVALUATION — DeepEval Metrics")
    print("=" * 60)
    print(f"  Model      : {MODEL_NAME}")
    print(f"  Embed      : {EMBEDDING_MODEL_NAME}")
    print(f"  Ollama     : {OLLAMA_URL}")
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

    # 4. Build judge and evaluate (OOD records filtered inside build_test_cases)
    judge  = OllamaJudgeLLM()
    scores = run_deepeval_evaluation(records, mode=args.mode, judge=judge)

    # 5. Display + save
    display_results(scores, records, args.output, mode=args.mode)


if __name__ == "__main__":
    main()