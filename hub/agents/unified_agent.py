"""Unified Agent — routes a question between the RAG knowledge base and the CRM
database (PostgreSQL via MCP), using LLM function-calling.

Tools:
  - search_knowledge_base(query) : hybrid retrieval over Qdrant (MS MARCO)
  - query_database(sql)          : read-only SQL via the PostgreSQL MCP server
"""

import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx
from dotenv import load_dotenv

_HERE = os.path.dirname(os.path.abspath(__file__))
_HUB = os.path.abspath(os.path.join(_HERE, ".."))
_RAG = os.path.abspath(os.path.join(_HUB, "rag"))
for _p in (_HUB, _RAG):
    if _p not in sys.path:
        sys.path.insert(0, _p)
load_dotenv(os.path.join(_HERE, "..", "..", ".env"), override=False)

from errors import scrub_paths

_BASE = (os.getenv("QUBAX_API_BASE") or os.getenv("OPENAI_API_BASE") or "https://api.qubax.ai/v1").rstrip("/")
_KEY = os.getenv("QUBAX_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
MODEL = os.getenv("AGENT_MODEL") or (os.getenv("QUBAX_MODELS", "").split(",")[0].strip() or "qwen3-235b-a22b-2507")
MCP_URL = os.getenv("MCP_URL", "http://localhost:9002/mcp")

_ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
_MCP_START_SCRIPT = os.path.join(_ROOT, "projects", "mcp-servers", "start-pg-mcp-server.ps1")
_mcp_bootstrapped = False


def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


def ensure_crm_server() -> bool:
    """Make sure the local CRM MCP server is reachable.

    If the port is closed and MCP_URL points to localhost, launch the project's
    start-pg-mcp-server.ps1 once (detached, no window) and wait for readiness.
    Returns True when the port is open; never raises.
    """
    global _mcp_bootstrapped
    u = urlparse(MCP_URL)
    port = u.port or 9002
    if _port_open(port):
        return True
    if _mcp_bootstrapped or (u.hostname or "localhost") not in ("localhost", "127.0.0.1"):
        return False
    _mcp_bootstrapped = True
    if os.name != "nt" or not os.path.exists(_MCP_START_SCRIPT):
        return False
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", _MCP_START_SCRIPT],
            creationflags=flags,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except OSError:
        return False
    deadline = time.time() + 20
    while time.time() < deadline:
        if _port_open(port):
            return True
        time.sleep(0.3)
    return _port_open(port)


def _load_mcp_token() -> str:
    tok = os.getenv("MCP_TOKEN", "")
    if tok:
        return tok
    try:
        p = Path(os.path.expanduser("~")) / "mcp_token.env"
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.match(r"\s*MCP_TOKEN\s*=\s*(.+?)\s*$", line)
                if m:
                    return m.group(1).strip().strip('"').strip("'")
    except Exception:  # noqa: BLE001
        pass
    return ""


MCP_TOKEN = _load_mcp_token()

_ALLOWED_TABLES = {"leads_leads", "leads_contacts", "leads_companies", "llm_pricing", "llm_usage"}
_FORBIDDEN = ("insert", "update", "delete", "drop", "alter", "create", "truncate",
              "grant", "revoke", "copy", "vacuum", "call", "do", "merge", "into")

_EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RX = re.compile(r"\+\d[\d\s().-]{7,}\d")

_ROW_LIMIT = 100

# Read-only functions an analyst query may reasonably need. Anything else is
# rejected: this closes pg_*, dblink, lo_*, query_to_xml and friends by default
# instead of trying to blacklist every dangerous call.
_SAFE_FUNCS = {
    "abs", "age", "array", "array_agg", "avg", "cast", "ceil", "ceiling",
    "char_length", "coalesce", "concat", "count", "date", "date_part",
    "date_trunc", "extract", "filter", "floor", "greatest", "in", "json_agg",
    "json_build_object", "jsonb_agg", "jsonb_build_array", "jsonb_build_object",
    "least", "left", "length", "lower", "max", "min", "mod", "not", "now",
    "nullif", "or", "over", "position", "power", "replace", "right", "round",
    "row", "some", "split_part", "string_agg", "substring", "sum", "to_char",
    "to_date", "to_timestamp", "trim", "unnest", "upper", "values", "within",
}

# Words that may be followed by "(" without being a function call.
_SQL_KEYWORDS = {
    "all", "and", "any", "array", "as", "asc", "between", "by", "case",
    "cross", "desc", "distinct", "else", "exists", "false", "filter", "first",
    "from", "full", "group", "having", "ilike", "in", "inner", "interval",
    "is", "join", "last", "lateral", "left", "like", "limit", "natural",
    "not", "null", "nulls", "offset", "on", "or", "order", "outer", "over",
    "recursive", "returning", "right", "row", "select", "then", "true",
    "union", "using", "values", "when", "where", "with", "within",
}


def mask_pii(text: str) -> str:
    """Redact e-mail addresses and international phone numbers."""
    text = _EMAIL_RX.sub("[email]", text)
    return _PHONE_RX.sub("[phone]", text)


def _strip_literals(sql: str) -> str:
    """Blank single-quoted literals so keywords inside them are not parsed."""
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def clamp_limit(sql: str, max_rows: int = _ROW_LIMIT) -> str:
    """Force LIMIT <= max_rows and append one when the query has none."""
    body = sql.strip().rstrip(";").rstrip()
    m = re.search(r"\blimit\s+(\d+|all)\b", body, re.I)
    if not m:
        return body + f" LIMIT {max_rows}"
    if m.group(1).lower() == "all" or int(m.group(1)) > max_rows:
        return body[: m.start()] + f"LIMIT {max_rows}" + body[m.end():]
    return body


def validate_sql(sql: str) -> tuple[bool, str]:
    """Client-side read-only guard.

    SELECT/WITH only, a single statement, CRM tables only, no quoted
    identifiers, no comments/dollar-quoting, only whitelisted functions and
    a bounded LIMIT.
    """
    s = (sql or "").strip()
    if not s:
        return False, "empty statement"
    if not re.match(r"^(select|with)\b", s, re.I):
        return False, "only SELECT / WITH statements are allowed"
    if any(tok in s for tok in ("/*", "*/", "--", "$")):
        return False, "comments and dollar-quoting are not allowed"
    stripped = _strip_literals(s)
    if '"' in stripped or "`" in stripped:
        return False, "quoted identifiers are not allowed"
    body = stripped.rstrip().rstrip(";")
    if ";" in body:
        return False, "multiple statements are not allowed"
    low = body.lower()
    if re.search(r"\bfrom\b[^()]*?,", low):
        return False, "comma joins are not allowed; use explicit JOIN"
    for word in _FORBIDDEN:
        if re.search(rf"\b{word}\b", low):
            return False, f"{word.upper()} is not allowed"
    if re.search(r"\bfetch\s+(first|next)\b", low):
        return False, "FETCH is not allowed; use LIMIT"

    calls = set(re.findall(r"\b([a-z_][a-z0-9_]*)\s*\(", low))
    unsafe = {c for c in calls
              if c not in _SAFE_FUNCS and c not in _SQL_KEYWORDS}
    if unsafe:
        return False, "function not allowed: " + ", ".join(sorted(unsafe))

    ctes = set(re.findall(r"(?:with|,)\s*(?:recursive\s+)?([a-z_][a-z0-9_]*)\s+as\s*\(", low))
    refs = re.findall(r"\b(?:from|join)\s+((?:[a-z_][a-z0-9_]*\.)?[a-z_][a-z0-9_]*)", low)
    tables = set()
    for ref in refs:
        if "." in ref:
            schema, name = ref.split(".", 1)
            if schema != "public":
                return False, f"schema not allowed: {schema}"
        else:
            name = ref
        if name not in ctes:
            tables.add(name)
    if not tables:
        return False, "queries must reference an allowed CRM table"

    unknown = tables - _ALLOWED_TABLES
    if unknown:
        return False, "table not in allowlist: " + ", ".join(sorted(unknown))
    return True, ""


SYSTEM = (
    "You are a unified assistant with two tools: "
    "`search_knowledge_base` (MS MARCO passages) and `query_database` "
    "(PostgreSQL CRM, read-only). Choose the right tool(s) for the question. "
    "Use search_knowledge_base for general/encyclopedic knowledge and "
    "query_database for anything about leads, contacts, or CRM tables. You may "
    "call several tools. Then answer concisely, tagging facts with [KB] "
    "(knowledge base) or [DB] (database). If a tool fails, say so briefly and "
    "answer with what you have. Never reuse [DB] facts from earlier turns of "
    "the conversation: every lead/CRM number, name or record must come from a "
    "fresh query_database call made in this turn, even if the same figure was "
    "already stated in the dialog.\n\n"
    "CRM schema (use these exact table names, never invent others):\n"
    "- leads_leads(lead_id, name, email, phone, company, company_industry, "
    "company_size, role, source, message, lead_score, lead_tier, priority, "
    "prompt_version, status, next_action)\n"
    "- leads_contacts(name, email, phone, role, company_id)\n"
    "- leads_companies(id, name, industry, size, domain)\n"
    "- llm_usage, llm_pricing\n"
    "For counts and hottest leads use leads_leads; add ORDER BY lead_score DESC "
    "LIMIT 5 unless the user asked for all rows. Keep SQL simple and valid: use "
    "COUNT(*) alone for a count, do not mix aggregates with plain columns in one "
    "SELECT, send one statement per call without a trailing semicolon. If "
    "query_database returns [DB blocked], correct the table/column names and "
    "retry at most once, then explain the limitation briefly instead of guessing "
    "numbers."
)

TOOLS = [
    {"type": "function", "function": {
        "name": "search_knowledge_base",
        "description": "Search the MS MARCO knowledge base for passages relevant to a query.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}, "k": {"type": "integer", "default": 5}},
            "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "query_database",
        "description": "Run a read-only SQL SELECT against the CRM PostgreSQL database.",
        "parameters": {"type": "object", "properties": {
            "sql": {"type": "string"}}, "required": ["sql"]}}},
]


def _search_kb(query: str, k: int = 5) -> str:
    try:
        import module_5_retrieval as m
        docs = m.search_hybrid(query, k)
    except Exception:  # noqa: BLE001
        return "[KB error] Knowledge base temporarily unavailable"
    if not docs:
        return "(no knowledge-base results)"
    return "\n\n".join(f"[{i}] {d[1][:600]}" for i, d in enumerate(docs, 1))


def _query_db(sql: str) -> str:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "select", "arguments": {"sql": sql}}}
    try:
        r = httpx.post(MCP_URL, json=body, timeout=30, headers={
            "Authorization": f"Bearer {MCP_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"})
    except Exception:  # noqa: BLE001
        return "[DB error] CRM database temporarily unavailable"
    if r.status_code != 200:
        return f"[DB error] CRM database query failed (HTTP {r.status_code})"
    txt = r.text
    if "data:" in txt:
        data_lines = [ln[5:].strip() for ln in txt.splitlines() if ln.startswith("data:")]
        if data_lines:
            txt = data_lines[-1]
    try:
        data = json.loads(txt)
    except Exception:  # noqa: BLE001
        return "[DB error] Unexpected database response format"
    result = data.get("result") or {}
    content = result.get("content") or []
    text = content[0].get("text") if content else json.dumps(result)
    return str(text)[:2000]


def _execute(name: str, args: dict, redact_pii: bool = False) -> str:
    if name == "search_knowledge_base":
        out = _search_kb(args.get("query", ""), int(args.get("k", 5) or 5))
    elif name == "query_database":
        sql = str(args.get("sql", ""))
        ok, why = validate_sql(sql)
        out = _query_db(clamp_limit(sql)) if ok else f"[DB blocked] {why}. Use a single read-only SELECT on CRM tables."
    else:
        out = f"Unknown tool: {name}"
    if redact_pii:
        out = mask_pii(out)
    return scrub_paths(out)


def _chat(messages, tools, tool_choice="auto"):
    r = httpx.post(_BASE + "/chat/completions", timeout=180, headers={
        "Authorization": f"Bearer {_KEY}", "Content-Type": "application/json"},
        json={"model": MODEL, "messages": messages, "tools": tools,
              "tool_choice": tool_choice, "temperature": 0})
    r.raise_for_status()
    data = r.json()
    if not data.get("choices"):
        err = data.get("error", {})
        msg = err.get("message") if isinstance(err, dict) else str(err)
        raise RuntimeError(f"LLM API returned no choices: {msg or 'empty response'}")
    return data["choices"][0]["message"], data.get("usage") or {}


def run(question: str, max_steps: int = 4, on_step=None,
        history: list | None = None, redact_pii: bool = False) -> dict:
    """Run the agent loop. Returns {answer, steps, model, usage, errors, degraded}.

    `history` is an optional list of prior {role, content} turns (no tool messages).
    `on_step` is an optional callback(steps_list) for live UIs.
    `errors` lists tool failures (soft `[KB error]`/`[DB error]` and hard crashes);
    `degraded` is True when the answer was produced without some tool data.
    """
    ensure_crm_server()

    def _guard(text: object) -> str:
        """Strip PII (when asked) and local paths from anything leaving run()."""
        s = str(text or "")
        if redact_pii:
            s = mask_pii(s)
        return scrub_paths(s)

    messages = [{"role": "system", "content": SYSTEM}]
    for turn in (history or []):
        if turn.get("role") in ("user", "assistant") and turn.get("content"):
            messages.append({"role": turn["role"], "content": _guard(turn["content"])[:4000]})
    messages.append({"role": "user", "content": _guard(question)})
    steps = []
    errors: list[dict] = []
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    def _note_soft_error(name: str, result: str) -> None:
        for tag in ("[KB error]", "[DB error]", "[tool error]"):
            if result.startswith(tag):
                errors.append({"tool": name, "error": result[:200]})
                return

    def _loop(msgs: list, st: list) -> dict:
        started = time.time()
        for _ in range(max_steps):
            msg, u = _chat(msgs, TOOLS)
            for k in usage:
                usage[k] += int((u or {}).get(k) or 0)
            if not msg.get("tool_calls"):
                return {"answer": _guard(msg.get("content") or ""), "steps": st,
                        "model": MODEL, "usage": usage,
                        "errors": list(errors), "degraded": bool(errors),
                        "elapsed": round(time.time() - started, 2)}
            msgs.append({"role": "assistant", "content": msg.get("content") or "",
                         "tool_calls": msg["tool_calls"]})
            for tc in msg["tool_calls"]:
                fn = tc.get("function", {})
                name = fn.get("name", "")
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except Exception:  # noqa: BLE001
                    args = {}
                ts = time.time()
                try:
                    result = _execute(name, args, redact_pii)
                except Exception as e:  # noqa: BLE001 - a tool crash must not kill the run
                    result = f"[tool error] {type(e).__name__}: tool execution failed"
                    errors.append({"tool": name, "error": f"{type(e).__name__}: {e}"[:200]})
                else:
                    _note_soft_error(name, result)
                step = {"tool": name, "args": args, "result": result[:1500],
                        "elapsed": round(time.time() - ts, 2)}
                st.append(step)
                if on_step:
                    try:
                        on_step(st)
                    except Exception:  # noqa: BLE001 - UI callback must not break the run
                        pass
                msgs.append({"role": "tool",
                             "tool_call_id": tc.get("id", ""),
                             "content": result[:4000]})
        final, u = _chat(msgs, TOOLS, tool_choice="none")
        for k in usage:
            usage[k] += int((u or {}).get(k) or 0)
        return {"answer": _guard(final.get("content") or "") or "(max steps reached)",
                "steps": st, "model": MODEL, "usage": usage,
                "errors": list(errors), "degraded": bool(errors),
                "elapsed": round(time.time() - started, 2)}

    res = _loop(messages, steps)
    hist_db = any("[DB]" in str(t.get("content") or "")
                  for t in (history or []) if t.get("role") == "assistant")
    if hist_db and not res["steps"] and "[DB]" in (res.get("answer") or ""):
        messages.append({"role": "assistant", "content": res["answer"]})
        messages.append({"role": "user", "content":
            "You reused [DB] facts from earlier turns instead of verifying them. "
            "Call query_database now and re-answer from the fresh result only."})
        res2 = _loop(messages, [])
        if res2["steps"]:
            return res2
    return res
