"""
common.py — single LLM access point for every script.
Backends: Qubax (primary) + OpenCode Zen + Mistral + OpenRouter.
Model pool: Qubax (qwen3-235b-a22b, minimax-m2.5) -> Zen (big-pickle) -> Mistral.
On a model error or rate limit the next one takes over.
Judge (get_judge_llm) — a separate Qubax model (qwen3-32b), never the answering one.

IMPORTANT: load_dotenv(override=True) — otherwise the global Windows
OPENAI_API_KEY (sk-proj-...) overrides .env and scripts silently hit the wrong backend.
"""

import os, time, threading, logging
from dotenv import load_dotenv

logger = logging.getLogger("rag.common")
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    logger.addHandler(_h)
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())

from langchain_openai import ChatOpenAI
from langchain_core.runnables import Runnable
from openai import APIError, RateLimitError, AuthenticationError, InternalServerError, Timeout

# Cap BLAS/OMP threads before onnxruntime is imported. The cloud box has 1 vCPU and 1 GB RAM,
# and the default onnxruntime arena eats hundreds of megabytes. The side effect is positive:
# on one core the single-threaded mode is faster and the cold start is shorter.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "TOKENIZERS_PARALLELISM"):
    os.environ.setdefault(_v, "false" if _v == "TOKENIZERS_PARALLELISM" else "1")

load_dotenv(override=True)

ZEN_BASE = os.getenv("OPENAI_API_BASE", "https://opencode.ai/zen/v1")
ZEN_KEY = os.getenv("OPENAI_API_KEY")
ZEN_MODELS = ["big-pickle"]

MISTRAL_KEY = os.getenv("MISTRAL_API_KEY")
MISTRAL_BASE = "https://api.mistral.ai/v1"

OR_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
OR_KEY = os.getenv("OPENROUTER_API_KEY")
OR_BASE = "https://openrouter.ai/api/v1"

QUBAX_BASE = os.getenv("QUBAX_API_BASE", "https://api.qubax.ai/v1")
QUBAX_KEY = os.getenv("QUBAX_API_KEY")
QUBAX_MODELS = [m.strip() for m in
                os.getenv("QUBAX_MODELS", "qwen3-235b-a22b-2507,minimax-m2.5").split(",")
                if m.strip()]

_KEYS_WARNED = False


def _check_api_keys(need_zen: bool = False):
    global _KEYS_WARNED
    if not ZEN_KEY and not OR_KEY and not MISTRAL_KEY and not QUBAX_KEY:
        raise RuntimeError(
            "No API keys configured. Set API keys in .env"
            ""
        )
    if need_zen and not ZEN_KEY:
        raise RuntimeError("LLM API key required for evaluation")
    if not _KEYS_WARNED:
        if not QUBAX_KEY:
            logger.warning("QUBAX_API_KEY not set - Qubax models skipped")
        if not ZEN_KEY:
            logger.warning("OPENAI_API_KEY not set - Zen models skipped")
        if not MISTRAL_KEY:
            logger.warning("MISTRAL_API_KEY not set - Mistral fallback unavailable")
        if not OR_KEY:
            logger.warning("OPENROUTER_API_KEY not set - OpenRouter fallback unavailable")
        _KEYS_WARNED = True


def _make(temperature: float, model: str, base: str, key: str, timeout: int = 60) -> ChatOpenAI:
    return ChatOpenAI(
        model=model,
        openai_api_key=key,
        openai_api_base=base,
        temperature=temperature,
        timeout=timeout,
        max_retries=2,
    )


def _build_pool(temperature: float):
    """LLM list: Qubax -> Zen -> Mistral -> OpenRouter. On an error or rate limit, fall through."""
    _check_api_keys()
    pool = []
    if QUBAX_KEY:
        pool.extend(_make(temperature, m, QUBAX_BASE, QUBAX_KEY) for m in QUBAX_MODELS)
    if ZEN_KEY:
        pool.extend(_make(temperature, m, ZEN_BASE, ZEN_KEY) for m in ZEN_MODELS)
    if MISTRAL_KEY:
        pool.append(_make(temperature, "mistral-medium-3.5", MISTRAL_BASE, MISTRAL_KEY))
    if OR_KEY and os.getenv("ALLOW_OPENROUTER", "").lower() in ("1", "true", "yes"):
        pool.append(_make(temperature, OR_MODEL, OR_BASE, OR_KEY))
    if not pool:
        raise RuntimeError(
            "LLM pool is empty: no valid API keys configured"
        )
    return pool


def _is_retryable(err: Exception) -> bool:
    """Only transient network/rate-limit errors should move to the next model.
    401/Auth is not retryable (the key is invalid); otherwise the pool would silently
    move to another model and answer through the wrong backend."""
    if isinstance(err, AuthenticationError):
        return False
    return isinstance(err, (RateLimitError, Timeout, InternalServerError, APIError))


class _PooledLLM(Runnable):
    """LLM pool with invoke + stream + async variants.
    After the first successful call the working model is remembered
    and tried first, so the pool does not fail again."""

    def __init__(self, pool):
        self._pool = pool
        self._working_idx = 0
        self._served_model = None
        self._lock = threading.Lock()

    def _capture(self, out):
        meta = getattr(out, "response_metadata", None) or {}
        served = meta.get("model_name") or meta.get("model")
        if served:
            self._served_model = served

    def _ordered(self):
        with self._lock:
            idx = self._working_idx
        pool = self._pool
        return list(range(idx, len(pool))) + list(range(0, idx))

    def _mark_working(self, idx):
        with self._lock:
            self._working_idx = idx

    def invoke(self, input, config=None, **kwargs):
        last_err = None
        for idx in self._ordered():
            llm = self._pool[idx]
            try:
                out = llm.invoke(input, config=config, **kwargs)
                self._capture(out)
                self._mark_working(idx)
                return out
            except Exception as e:
                if not _is_retryable(e):
                    raise
                last_err = e
                if isinstance(e, RateLimitError):
                    time.sleep(2)
                continue
        raise last_err or RuntimeError("all models failed")

    def stream(self, input, config=None, **kwargs):
        yielded_any = False
        for idx in self._ordered():
            llm = self._pool[idx]
            try:
                for chunk in llm.stream(input, config=config, **kwargs):
                    self._capture(chunk)
                    yielded_any = True
                    yield chunk
                self._mark_working(idx)
                return
            except Exception:
                if yielded_any:
                    raise
                continue
        raise RuntimeError("all models failed for stream")

    async def ainvoke(self, input, config=None, **kwargs):
        import asyncio
        last_err = None
        for idx in self._ordered():
            llm = self._pool[idx]
            try:
                out = await llm.ainvoke(input, config=config, **kwargs)
                self._capture(out)
                self._mark_working(idx)
                return out
            except Exception as e:
                if not _is_retryable(e):
                    raise
                last_err = e
                if isinstance(e, RateLimitError):
                    await asyncio.sleep(2)
                continue
        raise last_err or RuntimeError("all models failed")

    async def astream(self, input, config=None, **kwargs):
        yielded_any = False
        for idx in self._ordered():
            llm = self._pool[idx]
            try:
                async for chunk in llm.astream(input, config=config, **kwargs):
                    self._capture(chunk)
                    yielded_any = True
                    yield chunk
                self._mark_working(idx)
                return
            except Exception:
                if yielded_any:
                    raise
                continue
        raise RuntimeError("all models failed for astream")

    def generate(self, prompts, stop=None, callbacks=None, **kwargs):
        """RAGAS-compatible generate: accepts a list[str] of prompts."""
        results = []
        for p in prompts:
            ai_msg = self.invoke(p)
            results.append(ai_msg)
        return results


def get_chat_llm(temperature: float = 0.7):
    """Main chat LLM: the Zen model pool with Mistral/OpenRouter fallback."""
    return _PooledLLM(_build_pool(temperature))


_PROVIDERS = (
    ("api.qubax.ai", "LLM Gateway"),
    ("opencode.ai", "Cloud LLM"),
    ("api.mistral.ai", "Mistral"),
    ("openrouter.ai", "OpenRouter"),
)


def _provider_of(base_url: str) -> str:
    for needle, name in _PROVIDERS:
        if needle in (base_url or ""):
            return name
    return "unknown"


def describe_llm(llm) -> dict:
    """Who actually answered: provider, requested model and served model."""
    pool = getattr(llm, "_pool", None) or []
    if not pool:
        return {"provider": "?", "requested": "?", "served": "?", "pool": []}
    active = pool[getattr(llm, "_working_idx", 0)]
    requested = getattr(active, "model_name", "?")
    return {
        "provider": _provider_of(getattr(active, "openai_api_base", "")),
        "requested": requested,
        "served": getattr(llm, "_served_model", None) or requested,
        "pool": [getattr(m, "model_name", "?") for m in pool],
    }


PUBLIC_LLM_LABEL = {"provider": "Managed LLM gateway", "served": "dynamic (auto-failover)"}


def describe_llm_public(llm) -> dict:
    """describe_llm for the public demo page: hides the upstream provider and
    the exact served model id. Full details stay in describe_llm (logs/debug)."""
    info = dict(describe_llm(llm))
    info.update(PUBLIC_LLM_LABEL)
    info["pool"] = []
    return info


JUDGE_MODEL = os.getenv("JUDGE_MODEL", "qwen3-32b")
_JUDGE_FALLBACKS = ["qwen3-32b", "glm-4.5-air", "minimax-m2.5"]


def get_judge_llm():
    """Independent judge for faithfulness/relevancy scoring.

    Must NOT be the answering model (avoids self-evaluation bias). Default
    `qwen3-32b` on Qubax: ~$1.2 / $4.2 per 1M tokens (blend ~$1.95 - cheaper than
    minimax-m2.5 and faster than glm-4.5-air) and a different size from the
    qwen3-235b answerer. Falls back through _JUDGE_FALLBACKS, then to the main pool.
    """
    fallbacks = [JUDGE_MODEL] + [m for m in _JUDGE_FALLBACKS if m != JUDGE_MODEL]
    if QUBAX_KEY:
        pool = [_make(0, m, QUBAX_BASE, QUBAX_KEY, timeout=180) for m in fallbacks]
        return _PooledLLM(pool)
    return get_chat_llm(temperature=0)


def get_struct_llm():
    return get_chat_llm(temperature=0)


def get_fallback_struct_llm():
    _check_api_keys()
    if not OR_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set — get_fallback_struct_llm is unavailable")
    return _make(0, OR_MODEL, OR_BASE, OR_KEY)


# ---------------------------------------------------------------------------
# Embeddings: a wrapper around ollama.Client
# ---------------------------------------------------------------------------
_OLLAMA_HOST = os.getenv("OLLAMA_EMBED_HOST", "http://127.0.0.1:11434")

EMBEDDING_MODELS = {
    "nomic-embed-text":     {"dim": 768,  "size_mb": 274, "description": "Current baseline"},
    "bge-m3":               {"dim": 1024, "size_mb": 1200, "description": "Multilingual, planned primary"},
    "qwen3-embedding:0.6b": {"dim": 1024, "size_mb": 639,  "description": "Top multilingual MTEB (64.3)"},
    "mxbai-embed-large":    {"dim": 1024, "size_mb": 669,  "description": "General purpose"},
    "snowflake-arctic-embed": {"dim": 768, "size_mb": 669, "description": "Lightweight"},
    "all-minilm":           {"dim": 384,  "size_mb": 45,   "description": "Tiny baseline"},
    "qwen3-embedding:4b":   {"dim": 2560, "size_mb": 2500, "description": "Strongest multilingual MTEB (69.5)"},
}


def get_embeddings(model: str = "nomic-embed-text"):
    # Cloud deploy: dense embeddings come from FastEmbed (Python, no Ollama).
    from langchain_core.embeddings import Embeddings

    class _FastEmbedEmb(Embeddings):
        def __init__(self):
            self._fe = get_fastembed_dense()

        def embed_documents(self, texts, batch_size=64):
            return [v.tolist() for v in self._fe.embed(texts, batch_size=batch_size)]

        def embed_query(self, text):
            return list(self._fe.embed([text]))[0].tolist()

    return _FastEmbedEmb()


# ---------------------------------------------------------------------------
# FastEmbed models (for Qdrant search)
# ---------------------------------------------------------------------------

_FASTEMBED_DENSE_MODEL = os.getenv("FASTEMBED_DENSE_MODEL", "nomic-ai/nomic-embed-text-v1.5")
_FASTEMBED_SPARSE_MODEL = os.getenv("FASTEMBED_SPARSE_MODEL", "Qdrant/bm25")
# Lightweight ONNX reranker. bge-reranker-base = 1040 MB fp32 plus the PyTorch runtime;
# together with nomic (523 MB) that is ~2 GB RAM and does not fit into 1 GB of Streamlit Cloud
# (the container dies on OOM and the client sees an endless loader).
# ms-marco-MiniLM-L-6-v2 = 80 MB, no torch, and trained on MS MARCO —
# exactly the qrels we measure Hit@5 on.
_FASTEMBED_RERANKER_MODEL = os.getenv(
    "FASTEMBED_RERANKER_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2"
)

_fast_dense = None
_fast_sparse = None
_fast_reranker = None


def get_fastembed_dense():
    global _fast_dense
    if _fast_dense is None:
        from fastembed import TextEmbedding
        _fast_dense = TextEmbedding(_FASTEMBED_DENSE_MODEL)
    return _fast_dense


def get_fastembed_sparse():
    global _fast_sparse
    if _fast_sparse is None:
        from fastembed import SparseTextEmbedding
        _fast_sparse = SparseTextEmbedding(_FASTEMBED_SPARSE_MODEL)
    return _fast_sparse


class _FastEmbedCrossEncoder:
    """Wrapper over fastembed TextCrossEncoder with a sentence_transformers.CrossEncoder API.

    ONNX runtime without PyTorch. We use rerank_pairs(): it batches all pairs
    in one call and returns scores in the original order. (rerank() in fastembed
    0.8 отдаёт генератор отсортированных float — порядок там потерян.)
    """

    def __init__(self, model_name: str):
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self._model = TextCrossEncoder(model_name=model_name)

    def predict(self, pairs):
        return [float(s) for s in self._model.rerank_pairs(pairs)]


def get_fastembed_reranker():
    global _fast_reranker
    if _fast_reranker is None:
        _fast_reranker = _FastEmbedCrossEncoder(_FASTEMBED_RERANKER_MODEL)
    return _fast_reranker
