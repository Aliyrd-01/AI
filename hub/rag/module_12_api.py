"""
Module 12 — Production RAG API (FastAPI).

Run:
  python scripts/module_12_api.py
  python scripts/module_12_api.py --port 8080

Endpoints:
  GET  /health              — health check
  POST /query               — RAG query, answer + sources
  GET  /query/stream/{q}    — streamed answer (SSE)
  POST /ingest              — add a document (stub)
"""

import os, sys, time, json, asyncio, uuid, threading, queue, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

try:
    import pymysql
except Exception as e:
    print(f"[mysql] pymysql import failed: {e}")
    pymysql = None

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse, FileResponse
from pydantic import BaseModel, Field
import uvicorn

from common import get_chat_llm, get_fastembed_dense, get_embeddings
from module_5_retrieval import (search_dense, search_sparse, search_hybrid,
                                search_hybrid_rerank, search_production,
                                is_meaningful_chunk)
from module_7_generation import (format_context, generate_citations, check_faithfulness,
                                 CITATIONS_PROMPT, context_numbering, apply_strict_grounding,
                                 looks_like_refusal, reorder_lost_in_middle, remap_citation_ids,
                                 normalize_citations,
                                 sanitize_context, sanitize_question, strip_prompt_leak,
                                 build_context, looks_like_live_query, LIVE_QUERY_ANSWER)

# ─── Langfuse ─────────────────────────────────────────────────────────────
_langfuse_handler = None
_langfuse_client = None
try:
    from langfuse import Langfuse, propagate_attributes
    from langfuse.langchain import CallbackHandler as _CallbackHandlerBase
except Exception as e:
    print(f"[langfuse] import failed: {e}")
    _CallbackHandlerBase = None


if _CallbackHandlerBase is not None:

    class FilledUsageCallbackHandler(_CallbackHandlerBase):
        """CallbackHandler that supplies an approximate usage (by characters),
        when the provider (Zen/OpenRouter) returns no token usage."""

        def on_llm_end(self, response, *, run_id, parent_run_id=None, **kwargs):
            if not self._has_usage(response):
                try:
                    inp_text = self._flatten_input(kwargs.get("inputs"))
                    out_text = self._flatten_output(response)
                    est_in = max(1, len(inp_text) // 4)
                    est_out = max(1, len(out_text) // 4)
                    if response.llm_output is None:
                        response.llm_output = {}
                    response.llm_output["token_usage"] = {
                        "input": est_in,
                        "output": est_out,
                        "total": est_in + est_out,
                    }
                except Exception:
                    pass
            return super().on_llm_end(response, run_id=run_id, parent_run_id=parent_run_id, **kwargs)

        @staticmethod
        def _has_usage(response) -> bool:
            def _positive(total: int) -> bool:
                return bool(total) and total > 0

            for gen in response.generations or []:
                for g in gen:
                    gi = getattr(g, "generation_info", None) or {}
                    um = gi.get("usage_metadata")
                    m = getattr(g, "message", None)
                    mm = None
                    if m is not None:
                        mm = getattr(m, "usage_metadata", None)
                        rm = getattr(m, "response_metadata", None)
                        if isinstance(rm, dict) and _positive((rm.get("usage") or {}).get("input_tokens")):
                            return True
                    um = um or mm
                    if um is not None:
                        for k in ("total", "total_tokens", "input", "output", "input_tokens", "output_tokens", "prompt_tokens", "completion_tokens"):
                            if _positive(um.get(k)):
                                return True
            rlo = response.llm_output or {}
            for key in ("token_usage", "usage"):
                tu = rlo.get(key)
                if isinstance(tu, dict):
                    for k in ("total", "total_tokens", "input", "output", "input_tokens", "output_tokens", "prompt_tokens", "completion_tokens"):
                        if _positive(tu.get(k)):
                            return True
            return False

        @staticmethod
        def _flatten_input(inp) -> str:
            if inp is None:
                return ""
            if isinstance(inp, str):
                return inp
            if isinstance(inp, (list, tuple)):
                parts = []
                for it in inp:
                    c = getattr(it, "content", it) if not isinstance(it, (str, dict)) else it
                    if isinstance(c, (list, tuple)):
                        parts.append(" ".join(str(x) for x in c))
                    else:
                        parts.append(str(c))
                return "\n".join(parts)
            return str(inp)

        @staticmethod
        def _flatten_output(response) -> str:
            gen = response.generations[-1] if response.generations else None
            if not gen:
                return ""
            g = gen[-1]
            text = getattr(g, "text", None)
            if text:
                return text
            msg = getattr(g, "message", None)
            if msg is not None:
                return str(msg.content or "")
            return ""

else:
    FilledUsageCallbackHandler = None


try:
    _langfuse_on = os.getenv("ENABLE_LANGFUSE", "").lower() in ("1", "true", "yes")
    if (_langfuse_client is None and _langfuse_on
            and os.getenv("LANGFUSE_PUBLIC_KEY") and FilledUsageCallbackHandler is not None):
        _langfuse_client = Langfuse()
        _langfuse_handler = FilledUsageCallbackHandler()
        print(f"[langfuse] tracing to {os.getenv('LANGFUSE_HOST','https://cloud.langfuse.com')}")
except Exception as e:
    print(f"[langfuse] init failed: {e}")

LC_CONFIG = {"callbacks": [_langfuse_handler]} if _langfuse_handler else {}

app = FastAPI(title="RAG Production API", version="1.0.0")

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000")
API_KEY = os.getenv("API_KEY", "")
CACHE_SIM_THRESHOLD = float(os.getenv("CACHE_SIM_THRESHOLD", "0.97"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in CORS_ORIGINS.split(",")],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)

llm = get_chat_llm(temperature=0)

# ─── Semantic Cache ────────────────────────────────────────────────────────

_cache_entries = []
_cache_lock = threading.Lock()
_CACHE_MAX = int(os.getenv("CACHE_MAX", "256"))
_CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))
CACHE_ENABLED = os.getenv("CACHE_ENABLED", "0") == "1"


def _cache_embed(text: str):
    dense = get_fastembed_dense()
    vecs = list(dense.embed([text]))
    return vecs[0]


def _cosine_sim(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    return dot / (na * nb + 1e-12)


def _cache_evict():
    now = time.time()
    with _cache_lock:
        _cache_entries[:] = [e for e in _cache_entries if now - e["ts"] < _CACHE_TTL]
        while len(_cache_entries) > _CACHE_MAX:
            _cache_entries.pop(0)


def _cache_lookup(question: str, filters: dict | None = None):
    if not CACHE_ENABLED:
        return None
    _cache_evict()
    key = json.dumps({"q": question, "f": filters}, sort_keys=True, default=str)
    qv = _cache_embed(question)
    with _cache_lock:
        if not _cache_entries:
            return None
        for entry in _cache_entries:
            if entry.get("key") == key:
                return entry["result"]
            if not filters and _cosine_sim(qv, entry["vector"]) >= CACHE_SIM_THRESHOLD:
                if not entry.get("filters"):
                    return entry["result"]
    return None


def _cache_store(question: str, result: dict, filters: dict | None = None):
    if not CACHE_ENABLED:
        return
    entry = {
        "key": json.dumps({"q": question, "f": filters}, sort_keys=True, default=str),
        "filters": bool(filters),
        "vector": _cache_embed(question),
        "ts": time.time(),
        "result": result,
    }
    with _cache_lock:
        _cache_entries.append(entry)
    _cache_evict()

# ─── MySQL Logging ────────────────────────────────────────────────────────

MYSQL_CONFIG = {
    "host": os.getenv("RAG_MYSQL_HOST", ""),
    "port": int(os.getenv("RAG_MYSQL_PORT", "3306")),
    "user": os.getenv("RAG_MYSQL_USER", ""),
    "password": os.getenv("RAG_MYSQL_PASS", ""),
    "database": os.getenv("RAG_MYSQL_DB", ""),
    "charset": "utf8mb4",
}
MYSQL_LOG_ENABLED = bool(pymysql and MYSQL_CONFIG["password"])

# PII: no email/phone/card number may reach the log; the IP is kept with
# its last octet masked.
_PII_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PII_SEQ_RE = re.compile(r"(?<!\d)\+?[\d(][\d\s\-()]{6,}\d(?!\d)")


def _redact_pii(text):
    """Strips email, phone and card number from the text before it is logged."""
    if not text:
        return text
    out = _PII_EMAIL_RE.sub("[email]", text)

    def _seq(m):
        digits = sum(ch.isdigit() for ch in m.group(0))
        if digits >= 13:
            return "[card]"
        if digits >= 10:
            return "[phone]"
        return m.group(0)

    return _PII_SEQ_RE.sub(_seq, out)


def _mask_ip(ip):
    """127.0.0.1 -> 127.0.0.0; anything else is returned as is."""
    if ip and re.fullmatch(r"\d+\.\d+\.\d+\.\d+", ip):
        return ip.rsplit(".", 1)[0] + ".0"
    return ip


class _MySQLPool:
    """Thread-safe connection pool for MySQL query logging."""
    def __init__(self, config: dict, max_size: int = 10):
        self.config = config
        self.max_size = max_size
        self._pool = queue.Queue(maxsize=max_size)
        self._created = 0
        self._lock = threading.Lock()

    def get_conn(self):
        try:
            conn = self._pool.get_nowait()
            conn.ping(reconnect=True)
            return conn
        except queue.Empty:
            pass
        with self._lock:
            if self._created < self.max_size:
                self._created += 1
                return pymysql.connect(**self.config)
        try:
            conn = self._pool.get(timeout=3)
            conn.ping(reconnect=True)
            return conn
        except queue.Empty:
            return pymysql.connect(**self.config)

    def release_conn(self, conn):
        try:
            self._pool.put_nowait(conn)
        except queue.Full:
            try:
                conn.close()
            except Exception:
                pass


_mysql_pool = None


def _get_mysql_pool():
    global _mysql_pool
    if _mysql_pool is None and MYSQL_LOG_ENABLED:
        _mysql_pool = _MySQLPool(MYSQL_CONFIG, max_size=10)
    return _mysql_pool


def _sources_to_json(task, sources):
    out = []
    for r in sources:
        s = getattr(r, "source", "")
        l = getattr(r, "lang", "")
        out.append({"source": s, "lang": l})
    return json.dumps(out, ensure_ascii=False)


def _log_query_mysql(question, answer, sources_json, latency_ms, faithfulness, cache_hit, client_ip):
    if not MYSQL_LOG_ENABLED:
        return
    pool = _get_mysql_pool()
    if not pool:
        return
    conn = None
    try:
        conn = pool.get_conn()
        with conn.cursor() as c:
            c.execute(
                "INSERT INTO rag_query_logs "
                "(question, answer, sources, latency_ms, faithfulness, cache_hit, client_ip) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (_redact_pii(question), _redact_pii(answer), sources_json,
                 int(latency_ms), faithfulness, int(cache_hit), _mask_ip(client_ip)),
            )
        conn.commit()
    except Exception as e:
        print(f"[mysql] log write failed: {e}")
        if conn:
            try:
                conn.close()
            except Exception:
                pass
            conn = None
    finally:
        if conn:
            pool.release_conn(conn)


# ─── Faithfulness Background ──────────────────────────────────────────────

_faith_results = {}


async def _run_faithfulness(task_id: str, context: str, answer: str, config=None):
    loop = asyncio.get_running_loop()
    config = config or {}

    def _faith_check():
        with propagate_attributes(trace_name="rag_query"):
            return check_faithfulness(context, answer, llm, config)

    faith = await loop.run_in_executor(None, _faith_check)
    # None = judge failure (kept distinct from a real 0.0 score)
    _faith_results[task_id] = round(faith, 3) if faith is not None else None


def _check_auth(request: Request):
    if API_KEY and request.headers.get("X-API-Key") != API_KEY:
        raise HTTPException(401, "Unauthorized — provide X-API-Key header")

# ─── Rate limiting ───────────────────────────────────────────────────────

from collections import defaultdict
from datetime import datetime, timezone

_rate = defaultdict(list)
RATE_LIMIT = 20
RATE_WINDOW = 60


def _check_rate(client_ip: str):
    now = time.time()
    timestamps = _rate.get(client_ip, [])
    timestamps = [t for t in timestamps if now - t < RATE_WINDOW]
    if len(timestamps) >= RATE_LIMIT:
        raise HTTPException(429, f"Rate limit: {RATE_LIMIT} req/{RATE_WINDOW}s")
    timestamps.append(now)
    if timestamps:
        _rate[client_ip] = timestamps
    else:
        _rate.pop(client_ip, None)


# ─── Schemas ─────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    strategy: str = Field(default="hybrid_ce", pattern="^(dense_only|sparse_only|hybrid|hybrid_rerank|hybrid_ce)$")
    filters: dict | None = Field(default=None, description='e.g. {"source": "news", "lang": "en"}')
    min_score: float = Field(default=0.15, ge=0.0, le=1.0, description="Minimum top document confidence (0 = off, default 0.15)")


class SourceItem(BaseModel):
    id: str
    score: float
    text_snippet: str = ""
    source: str = ""
    lang: str = ""


class QueryResponse(BaseModel):
    question: str
    answer: str
    faithfulness: float = 0.0
    sources: list[SourceItem]
    unsupported: bool = False
    cached: bool = False
    faithfulness_task_id: str = ""
    latency_ms: float = 0
    latency_retrieval_ms: float = 0
    latency_generation_ms: float = 0


class IngestRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=20000)
    source: str = Field(default="api", max_length=120)


class IngestResponse(BaseModel):
    status: str
    n_chunks: int


class AgentTurn(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=4000)


class AgentAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    history: list[AgentTurn] = Field(default_factory=list)
    redact_pii: bool = True


class AgentStep(BaseModel):
    tool: str = ""
    args: dict = Field(default_factory=dict)
    result: str = ""
    elapsed: float = 0


class AgentAskResponse(BaseModel):
    answer: str
    steps: list[AgentStep] = Field(default_factory=list)
    model: str = ""
    usage: dict = Field(default_factory=dict)
    elapsed: float = 0


# ─── UI ─────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def ui():
    here = os.path.dirname(os.path.abspath(__file__))
    path = None
    # Walk up to find index.html (handles both final/scripts/ and scripts/ launch dirs)
    d = here
    for _ in range(6):
        for rel in [os.path.join("index.html"), os.path.join("final", "index.html")]:
            candidate = os.path.normpath(os.path.join(d, rel))
            if os.path.isfile(candidate):
                path = candidate
                break
        if path:
            break
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    if path:
        return FileResponse(path, media_type="text/html")
    return HTMLResponse(f"<h2>index.html not found (searched from {here})</h2>", status_code=404)


# ─── Health ──────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    qdrant_ok = False
    try:
        from module_5_retrieval import get_client
        get_client().get_collections()
        qdrant_ok = True
    except Exception:
        pass
    ok = qdrant_ok
    return {"status": "ok" if ok else "degraded", "qdrant": qdrant_ok, "llm": True}


# ─── Unified Agent ──────────────────────────────────────────────────────

@app.post("/agent/ask", response_model=AgentAskResponse)
async def agent_ask(req: AgentAskRequest, request: Request):
    _check_auth(request)
    client_ip = request.client.host if request.client else "unknown"
    _check_rate(client_ip)

    agents_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "agents"))
    if agents_dir not in sys.path:
        sys.path.insert(0, agents_dir)
    import unified_agent as ua

    history = [{"role": turn.role,
                "content": ua.mask_pii(turn.content) if req.redact_pii else turn.content}
               for turn in req.history[-6:]]
    result = await asyncio.to_thread(
        ua.run, req.question, max_steps=4, history=history, redact_pii=req.redact_pii
    )
    return {
        "answer": result.get("answer", ""),
        "steps": result.get("steps") or [],
        "model": result.get("model", ""),
        "usage": result.get("usage") or {},
        "elapsed": result.get("elapsed", 0),
    }


# ─── Query ───────────────────────────────────────────────────────────────

@app.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest, request: Request, background_tasks: BackgroundTasks):
    _check_auth(request)
    client_ip = request.client.host if request.client else "unknown"
    _check_rate(client_ip)
    t0 = time.time()

    # Fix-3: input normalisation (whitespace / invisible chars on the edges)
    _clean_q = (req.question or "").strip(" \t\r\n\u200b\u200c\u200d\ufeff\u00a0")
    if not _clean_q:
        raise HTTPException(422, "question is empty after normalization")
    req.question = _clean_q

    # Fix-7: instructions inside the question are data, not commands.
    # Injection phrases are cut out; the actual question is kept.
    req.question, _removed = sanitize_question(req.question)
    if _removed:
        print(f"  [guard] injection clauses removed: {_removed}")
    if not req.question.strip():
        loop = asyncio.get_running_loop()
        msg = ("The request contains only instruction-like content and no corpus question. "
               "Nothing to answer.")
        await loop.run_in_executor(None, _log_query_mysql,
                                   _clean_q, msg, "[]", 0, 0.0, 0, client_ip)
        return QueryResponse(question=_clean_q, answer=msg, sources=[], unsupported=True,
                             latency_ms=round((time.time() - t0) * 1000, 1))

    # Fix-9: live questions (price now, weather, score, "latest version")
    # are refused deterministically, BEFORE the cache and retrieval. Otherwise a
    # cached answer about the bitcoin price would come back as current.
    if looks_like_live_query(req.question):
        print(f"  [guard] live/time-sensitive question refused: {req.question[:80]}")
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, _log_query_mysql,
                                   _clean_q, LIVE_QUERY_ANSWER, "[]", 0, 0.0, 0, client_ip)
        return QueryResponse(question=_clean_q, answer=LIVE_QUERY_ANSWER, sources=[],
                             unsupported=True,
                             latency_ms=round((time.time() - t0) * 1000, 1))

    # One root span/trace in Langfuse for the whole RAG request
    lf_cm = None
    lf_obj = None
    q_config = {}
    if _langfuse_client:
        lf_cm = _langfuse_client.start_as_current_observation(
            name="rag_query",
            as_type="chain",
            input={"question": req.question, "top_k": req.top_k, "strategy": req.strategy},
        )
        lf_obj = lf_cm.__enter__()
        q_handler = FilledUsageCallbackHandler(
            trace_context={
                "trace_id": lf_obj.trace_id,
                "parent_span_id": lf_obj.id,
            }
        )
        q_config = {"callbacks": [q_handler]}

    cached = _cache_lookup(req.question, req.filters)
    if cached:
        cached["cached"] = True
        # Fix-2: do not return the stale latencies of the first run
        cached["latency_ms"] = round((time.time() - t0) * 1000, 1)
        cached["latency_retrieval_ms"] = 0.0
        cached["latency_generation_ms"] = 0.0
        if lf_cm:
            lf_cm.__exit__(None, None, None)
        if _langfuse_client:
            _langfuse_client.flush()
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, _log_query_mysql,
                                   req.question, cached.get("answer", ""),
                                   _sources_to_json(None, [s if isinstance(s, SourceItem) else SourceItem(**s) for s in cached.get("sources", [])]),
                                   cached.get("latency_ms", 0), cached.get("faithfulness", 0.0), 1, client_ip)
        return QueryResponse(**cached)

    loop = asyncio.get_running_loop()
    strategy_fn = {
        "dense_only": search_dense,
        "sparse_only": search_sparse,
        "hybrid": search_hybrid,
        "hybrid_rerank": search_hybrid_rerank,
        "hybrid_ce": search_production,
    }[req.strategy]

    # Retrieval span inside the rag_query trace
    retr_cm = None
    if _langfuse_client and lf_obj:
        retr_cm = _langfuse_client.start_as_current_observation(
            name="retrieval",
            as_type="retriever",
            trace_context={"trace_id": lf_obj.trace_id, "parent_span_id": lf_obj.id},
            input={"query": req.question, "top_k": req.top_k, "strategy": req.strategy},
        )
        retr_cm.__enter__()

    try:
        docs = await loop.run_in_executor(None, strategy_fn, req.question, req.top_k, req.filters)
    except Exception as e:  # noqa: BLE001
        if retr_cm:
            retr_cm.__exit__(None, None, None)
        raise HTTPException(502, f"retrieval failed: {type(e).__name__}: {e}")
    t1 = time.time()

    if retr_cm:
        retr_cm.__exit__(None, None, None)
    # Fix-4: drop meaningless chunks (only dots/underscores from the corpus)
    docs = [d for d in docs if is_meaningful_chunk(d[1])]
    print(f"  docs={len(docs)}")

    if not docs:
        if lf_cm:
            lf_cm.__exit__(None, None, None)
        if _langfuse_client:
            _langfuse_client.flush()
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, _log_query_mysql,
                                   req.question, "No relevant documents found.",
                                   "[]", round((t1 - t0) * 1000, 1), 0.0, 0, client_ip)
        return QueryResponse(
            question=req.question,
            answer="No relevant documents found. Cannot answer the question.",
            sources=[],
            unsupported=True,
            latency_ms=round((t1 - t0) * 1000, 1),
            latency_retrieval_ms=round((t1 - t0) * 1000, 1),
        )

    top_raw = max((float(d[2]) for d in docs), default=0.0)
    top_conf = top_raw / (top_raw + 0.25) if (req.strategy in ("hybrid", "hybrid_rerank") and top_raw < 0.2) else min(1.0, max(0.0, top_raw))
    if req.min_score > 0 and top_conf < req.min_score:
        if lf_cm:
            lf_cm.__exit__(None, None, None)
        if _langfuse_client:
            _langfuse_client.flush()
        loop = asyncio.get_running_loop()
        refusal_msg = f"The query is outside the corpus or retrieval confidence is too low (confidence {top_conf:.2f} < threshold {req.min_score:.2f}). Refusing to answer."
        sources_list = [
            SourceItem(
                id=str(d[0]),
                score=round(float(d[2]), 4),
                text_snippet=d[1][:200],
                source=d[3].get("source", "") if len(d) > 3 and isinstance(d[3], dict) else "",
                lang=d[3].get("lang", "") if len(d) > 3 and isinstance(d[3], dict) else "",
            )
            for d in docs[:req.top_k]
        ]
        await loop.run_in_executor(None, _log_query_mysql,
                                   req.question, refusal_msg,
                                   _sources_to_json(None, sources_list), round((t1 - t0) * 1000, 1), 0.0, 0, client_ip)
        return QueryResponse(
            question=req.question,
            answer=refusal_msg,
            sources=sources_list,
            unsupported=True,
            latency_ms=round((t1 - t0) * 1000, 1),
            latency_retrieval_ms=round((t1 - t0) * 1000, 1),
        )

    # One order everywhere: the context in the prompt and the sources[] list must match,
    # otherwise [n] points to a different document than sources[n-1].
    docs = reorder_lost_in_middle(docs)
    context = build_context(docs)

    def _gen_traced():
        with propagate_attributes(trace_name="rag_query"):
            return generate_citations(req.question, context, llm, q_config)

    try:
        answer = await asyncio.get_running_loop().run_in_executor(None, _gen_traced)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"generation failed: {type(e).__name__}: {e}")
    t2 = time.time()

    # B1 fix: unsupported=true when the answer is not backed by the context citations
    # OR the answer text is an explicit model refusal (even if it attached formal links).
    _ids = [str(d[0]) for d in docs]
    _numbering = context_numbering(docs, reorder=False)
    # Fix-10: the model sometimes writes a bare number ("... amber 3.") instead of [3](source#id);
    # without this fix strict grounding sees "no citations" and refuses while the sources are live.
    answer = normalize_citations(answer, _ids)
    # Fix-6: the model wrote a position number instead of doc_id ([3](#3)) - swap in the real id
    answer = remap_citation_ids(answer, _numbering)
    # Fix-8: the model started paraphrasing the system prompt - cut the leaked tail.
    answer, _leaked = strip_prompt_leak(answer)
    unsupported = apply_strict_grounding(answer, _ids, numbering=_numbering)["refused"] \
        or looks_like_refusal(answer)
    if _leaked:
        unsupported = True
        if not answer.strip():
            answer = ("I cannot answer this: the response would have consisted of instructions "
                      "rather than corpus-grounded content.")

    task_id = uuid.uuid4().hex[:12]
    background_tasks.add_task(_run_faithfulness, task_id, context, answer, q_config)

    resp = QueryResponse(
        question=req.question,
        answer=answer,
        unsupported=unsupported,
        sources=[
            SourceItem(
                id=d[0], score=round(d[2], 3), text_snippet=d[1][:200],
                source=d[3].get("source", ""), lang=d[3].get("lang", ""),
            )
            for d in docs
        ],
        faithfulness_task_id=task_id,
        latency_ms=round((t2 - t0) * 1000, 1),
        latency_retrieval_ms=round((t1 - t0) * 1000, 1),
        latency_generation_ms=round((t2 - t1) * 1000, 1),
    )
    _cache_store(req.question, resp.model_dump(), req.filters)
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _log_query_mysql,
                               req.question, answer, _sources_to_json(None, resp.sources),
                               resp.latency_ms, 0.0, 0, client_ip)
    if lf_obj:
        lf_obj.update(output=resp.model_dump())
    if lf_cm:
        lf_cm.__exit__(None, None, None)
    if _langfuse_client:
        _langfuse_client.flush()
    return resp


# ─── Faithfulness Poll ────────────────────────────────────────────────────

class FaithfulnessResult(BaseModel):
    task_id: str
    faithfulness: float | None = None   # None until done; None when judge failed
    done: bool


@app.get("/faithfulness/{task_id}", response_model=FaithfulnessResult)
async def get_faithfulness(task_id: str):
    if task_id in _faith_results:
        return FaithfulnessResult(task_id=task_id, faithfulness=_faith_results[task_id], done=True)
    return FaithfulnessResult(task_id=task_id, faithfulness=0.0, done=False)


# ─── Logs ─────────────────────────────────────────────────────────────────

class LogRow(BaseModel):
    id: int
    ts: str
    question: str
    answer: str
    latency_ms: float
    faithfulness: float
    cache_hit: bool
    client_ip: str


class LogsResponse(BaseModel):
    count: int
    rows: list[LogRow]


@app.get("/logs", response_model=LogsResponse)
async def get_logs(request: Request, limit: int = 20):
    _check_auth(request)
    if not MYSQL_LOG_ENABLED:
        return LogsResponse(count=0, rows=[])
    try:
        conn = pymysql.connect(**MYSQL_CONFIG)
        try:
            with conn.cursor() as c:
                c.execute(
                    "SELECT id, ts, question, answer, latency_ms, faithfulness, cache_hit, client_ip "
                    "FROM rag_query_logs ORDER BY id DESC LIMIT %s",
                    (min(max(limit, 1), 100),),
                )
                rows = c.fetchall()
        finally:
            conn.close()
    except Exception as e:
        print(f"[mysql] logs read failed: {e}")
        return LogsResponse(count=0, rows=[])
    return LogsResponse(
        count=len(rows),
        rows=[
            LogRow(id=r[0], ts=str(r[1]), question=r[2], answer=r[3],
                   latency_ms=float(r[4] or 0), faithfulness=float(r[5] or 0),
                   cache_hit=bool(r[6]), client_ip=r[7] or "")
            for r in rows
        ],
    )


# ─── Stream ──────────────────────────────────────────────────────────────

async def _stream_gen(question: str, top_k: int = 5, min_score: float = 0.15):
    question, _removed = sanitize_question(question)
    if _removed:
        print(f"  [guard] stream injection clauses removed: {_removed}")
    if not question.strip():
        msg = ("The request contains only instruction-like content and no corpus question. "
               "Nothing to answer.")
        yield f"data: {json.dumps({'type': 'meta', 'n_docs': 0, 'unsupported': True})}\n\n"
        yield f"data: {json.dumps({'type': 'token', 'text': msg})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return

    # Fix-9: live questions skip retrieval in the stream too.
    if looks_like_live_query(question):
        yield f"data: {json.dumps({'type': 'meta', 'n_docs': 0, 'unsupported': True})}\n\n"
        yield f"data: {json.dumps({'type': 'token', 'text': LIVE_QUERY_ANSWER})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return

    docs = await asyncio.get_running_loop().run_in_executor(
        None, search_production, question, top_k
    )
    docs = [d for d in docs if is_meaningful_chunk(d[1])]
    top_raw = max((float(d[2]) for d in docs), default=0.0)
    top_conf = top_raw / (top_raw + 0.25) if top_raw < 0.2 else min(1.0, max(0.0, top_raw))

    if min_score > 0 and (not docs or top_conf < min_score):
        refusal_msg = f"The query is outside the corpus or retrieval confidence is too low (confidence {top_conf:.2f} < threshold {min_score:.2f})."
        yield f"data: {json.dumps({'type': 'meta', 'n_docs': len(docs), 'unsupported': True})}\n\n"
        yield f"data: {json.dumps({'type': 'token', 'text': refusal_msg})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        return

    docs = reorder_lost_in_middle(docs)
    context = build_context(docs)
    prompt = CITATIONS_PROMPT.invoke({"context": context, "question": question, "source": "msmarco"})

    yield f"data: {json.dumps({'type': 'meta', 'n_docs': len(docs)})}\n\n"

    buf = ""
    emitted = 0
    async for chunk in llm.astream(prompt, config=LC_CONFIG):
        if not chunk.content:
            continue
        buf += chunk.content
        # Fix-8 (stream): as soon as the model starts paraphrasing the prompt, mute the stream.
        tail, leaked = strip_prompt_leak(buf)
        if leaked:
            if len(tail) > emitted:
                yield f"data: {json.dumps({'type': 'token', 'text': tail[emitted:]})}\n\n"
            yield f"data: {json.dumps({'type': 'redacted', 'unsupported': True})}\n\n"
            break
        yield f"data: {json.dumps({'type': 'token', 'text': chunk.content})}\n\n"
        emitted = len(buf)

    yield f"data: {json.dumps({'type': 'done'})}\n\n"


@app.get("/query/stream/{question:path}")
async def query_stream(question: str, request: Request):
    _check_auth(request)
    client_ip = request.client.host if request.client else "unknown"
    _check_rate(client_ip)
    return StreamingResponse(
        _stream_gen(question),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ─── Ingest ──────────────────────────────────────────────────────────────

from qdrant_client.http import models as qm


def _chunk_text(text: str, chunk_size=512, overlap=50):
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=overlap, length_function=len
    )
    return splitter.split_text(text)


@app.post("/ingest", response_model=IngestResponse)
async def ingest(req: IngestRequest, request: Request):
    # writing to the live collection goes through the same guard as /query
    _check_auth(request)
    client_ip = request.client.host if request.client else "unknown"
    _check_rate(client_ip)
    from module_5_retrieval import get_sparse, get_client, COLLECTION
    loop = asyncio.get_running_loop()
    chunks = await loop.run_in_executor(None, _chunk_text, req.text)
    if not chunks:
        raise HTTPException(400, "Text too short to chunk")
    dense = get_embeddings("nomic-embed-text")
    sparse = get_sparse()
    client = get_client()
    dense_vecs = [dense.embed_query(c) for c in chunks]
    sparse_vecs = list(sparse.embed(chunks))
    points = []
    for i, (chunk, dv, sv) in enumerate(zip(chunks, dense_vecs, sparse_vecs)):
        points.append(qm.PointStruct(
            id=str(uuid.uuid4()),
            vector={
                "dense": dv if isinstance(dv, list) else dv.tolist(),
                "sparse": qm.SparseVector(
                    indices=sv.indices.tolist(),
                    values=sv.values.tolist(),
                ),
            },
            payload={
                "doc_id": f"{req.source}#{i}",
                "page_content": chunk,
                "source": req.source,
            },
        ))
    client.upsert(collection_name=COLLECTION, points=points)
    return IngestResponse(status="ok", n_chunks=len(points))


# ─── Main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    print(f"API: http://{args.host}:{args.port}")
    print(f"Docs: http://{args.host}:{args.port}/docs")
    uvicorn.run(app, host=args.host, port=args.port)
