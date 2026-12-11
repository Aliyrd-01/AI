#!/usr/bin/env node
import express from "express";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  ListResourcesRequestSchema,
  ReadResourceRequestSchema,
  ListResourceTemplatesRequestSchema,
  ListPromptsRequestSchema,
  GetPromptRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import fs from "fs";
import crypto from "crypto";
import path from "path";
import { fileURLToPath } from "url";
import pkg from "pg";
const { Pool } = pkg;

/* ---------------------------------------------------------------------------
   Configuration: CLI flag > environment variable > default.
   ------------------------------------------------------------------------- */

const KNOWN_FLAGS = new Set([
  "url",
  "transport",
  "port",
  "host",
  "token",
  "row-limit",
  "tables",
  "audit",
  "read-only",
  "allow-write",
  "allow-no-auth",
  "help",
  "h",
  "version",
  "v",
]);

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (!arg.startsWith("-") || arg === "-") continue;
    const eq = arg.indexOf("=");
    const rawName = eq !== -1 ? arg.slice(0, eq) : arg;
    const name = rawName.replace(/^--?/, "");
    if (!KNOWN_FLAGS.has(name)) {
      console.error(`FATAL: unknown option "${rawName}". Run "pg-mcp --help" for the list.`);
      process.exit(2);
    }
    if (eq !== -1) {
      out[name] = arg.slice(eq + 1);
    } else if (argv[i + 1] && !argv[i + 1].startsWith("-")) {
      out[name] = argv[++i];
    } else {
      out[name] = "true";
    }
  }
  return out;
}

const ARGS = parseArgs(process.argv.slice(2));
const hasFlag = (name) => ARGS[name] !== undefined && ARGS[name] !== "false";

const SELF_DIR = path.dirname(fileURLToPath(import.meta.url));
const PKG = JSON.parse(fs.readFileSync(path.join(SELF_DIR, "package.json"), "utf8").replace(/^\uFEFF/, ""));

const HELP = `pg-mcp ${PKG.version} - read-only PostgreSQL MCP server

Usage:
  pg-mcp [options]                 # stdio (Claude Desktop, Cursor, opencode)
  pg-mcp --transport http          # Streamable HTTP endpoint

Options:
  --url <postgres://...>   Database connection string (or PG_* env vars)
  --transport <stdio|http> Transport to serve (default: stdio)
  --port <n>               HTTP port (default: 9002)
  --host <addr>            HTTP bind address (default: 127.0.0.1)
  --token <token>          Bearer token for HTTP mode (required unless --allow-no-auth)
  --row-limit <n>          Max rows returned by select (default: 100)
  --tables <a,b,c>         Allowlist of readable tables (default: all)
  --audit <file>           Append JSONL audit log to this file
  --read-only              Read-only mode (default)
  --allow-write            Enable insert/update/delete/DDL tools
  --allow-no-auth          HTTP without token - local experiments only
  -h, --help               Show this help
  -v, --version            Show version

Env fallbacks: DATABASE_URL, PG_HOST/PG_PORT/PG_USER/PG_PASSWORD/PG_DATABASE,
MCP_TRANSPORT, PORT, HOST, REMOTE_SECRET_KEY, ROW_LIMIT, ALLOWED_TABLES,
AUDIT_FILE, READ_ONLY, ALLOW_NO_AUTH.

Examples:
  pg-mcp --url postgres://mcp_ro:secret@localhost:5432/appdb
  pg-mcp --transport http --port 9002 --token $TOKEN --audit ./mcp-audit.jsonl
`;

if (hasFlag("help") || hasFlag("h")) {
  console.log(HELP);
  process.exit(0);
}
if (hasFlag("version") || hasFlag("v")) {
  console.log(PKG.version);
  process.exit(0);
}
const pick = (argName, envName, fallback) => {
  if (ARGS[argName] !== undefined) return ARGS[argName];
  if (process.env[envName] !== undefined) return process.env[envName];
  return fallback;
};

const TRANSPORT = String(pick("transport", "MCP_TRANSPORT", "stdio")).toLowerCase();
if (TRANSPORT !== "stdio" && TRANSPORT !== "http") {
  console.error(`FATAL: unknown transport "${TRANSPORT}" (expected "stdio" or "http")`);
  process.exit(1);
}

const APP_PORT = parseInt(pick("port", "PORT", "9002"), 10);
const HOST = pick("host", "HOST", "127.0.0.1");
const DATABASE_URL = pick("url", "DATABASE_URL", "");
const SECRET_KEY = pick("token", "REMOTE_SECRET_KEY", "");

function tokenMatches(header) {
  if (!SECRET_KEY) return true;
  if (!header) return false;
  const expected = Buffer.from(`Bearer ${SECRET_KEY}`);
  const actual = Buffer.from(header);
  return actual.length === expected.length && crypto.timingSafeEqual(actual, expected);
}

const READ_ONLY = hasFlag("allow-write")
  ? false
  : ARGS["read-only"] !== undefined
    ? ARGS["read-only"] !== "false"
    : (process.env.READ_ONLY || "1").toLowerCase() !== "0";
const ALLOW_NO_AUTH = hasFlag("allow-no-auth") || (process.env.ALLOW_NO_AUTH || "").toLowerCase() === "1";
const ROW_LIMIT = parseInt(pick("row-limit", "ROW_LIMIT", "100"), 10);
// Optional defense-in-depth: comma-separated table names. Empty = allow any
// table the DB role can read (the Unified Agent validates tables on its side).
const ALLOWED_TABLES = String(pick("tables", "ALLOWED_TABLES", ""))
  .split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
const AUDIT_FILE = pick("audit", "AUDIT_FILE", "");

// Второй эшелон защиты для `select`: функции, которые читают файлы хоста,
// хэши паролей или управляют другими сессиями. Первый эшелон — роль БД без
// SUPERUSER (db/roles/01_create_mcp_ro.sql): под ней эти вызовы и так падают,
// но фильтр нужен и на случай, если сервер снова запустят суперпользователем.
const FORBIDDEN_FUNCTIONS = [
  "pg_read_file", "pg_read_binary_file", "pg_ls_dir", "pg_ls_waldir",
  "pg_ls_logdir", "pg_ls_tmpdir", "pg_stat_file", "pg_logdir_ls",
  "lo_import", "lo_export", "lo_get",
  "dblink", "dblink_connect", "dblink_exec",
  "pg_terminate_backend", "pg_cancel_backend", "pg_reload_conf",
  "pg_sleep", "set_config", "pg_write_file", "current_setting",
  "query_to_xml", "query_to_xmlschema", "query_to_xml_and_xmlschema",
  "table_to_xml", "table_to_xmlschema", "cursor_to_xml",
  "schema_to_xml", "database_to_xml",
];
const FORBIDDEN_RE = new RegExp(`\\b(${FORBIDDEN_FUNCTIONS.join("|")})\\b`, "i");

// Fail fast: открытый /mcp в интернет — недопустимый дефолт. Пустой токен
// разрешён только при явном ALLOW_NO_AUTH=1 (локальные эксперименты).
// Для stdio токен не нужен: процесс не слушает сеть.
if (TRANSPORT === "http" && !SECRET_KEY && !ALLOW_NO_AUTH) {
  console.error("FATAL: REMOTE_SECRET_KEY is empty - refusing to start an unauthenticated MCP server.");
  console.error("Set REMOTE_SECRET_KEY=<token>, or ALLOW_NO_AUTH=1 for local-only use.");
  process.exit(1);
}

const poolConfig = DATABASE_URL
  ? { connectionString: DATABASE_URL }
  : {
      host: process.env.PG_HOST || "localhost",
      port: parseInt(process.env.PG_PORT || "5432"),
      user: process.env.PG_USER || "postgres",
      password: process.env.PG_PASSWORD,
      database: process.env.PG_DATABASE || "testPost2",
    };
// READ_ONLY гарантируется самой БД, а не только проверками в инструментах:
// data-modifying CTE (WITH x AS (DELETE ...) SELECT ...) иначе проходит.
if (READ_ONLY) poolConfig.options = "-c default_transaction_read_only=on";

const pool = new Pool(poolConfig);

async function runSql(sql, params = []) {
  const r = await pool.query(sql, params);
  return r.rows;
}

async function runSqlRaw(sql) {
  const r = await pool.query(sql);
  return r.rows;
}

function mcpText(data) {
  const text = data === undefined ? "[]" : JSON.stringify(data, null, 2);
  return { content: [{ type: "text", text }] };
}

function mcpError(msg) {
  return { content: [{ type: "text", text: "ERROR: " + msg }], isError: true };
}

function audit(entry) {
  if (!AUDIT_FILE) return;
  try {
    if (!fs.existsSync(path.dirname(AUDIT_FILE))) fs.mkdirSync(path.dirname(AUDIT_FILE), { recursive: true });
    fs.appendFileSync(AUDIT_FILE, JSON.stringify({ ts: new Date().toISOString(), ...entry }) + "\n");
  } catch { }
}

function safeIdent(name, what = "identifier") {
  if (typeof name !== "string" || !/^[A-Za-z_][A-Za-z0-9_]{0,62}$/.test(name)) {
    throw new Error(`Invalid ${what}: ${String(name).slice(0, 40)}`);
  }
  return name;
}

function limitSelect(sql) {
  const body = sql.trim().replace(/\s*;?\s*$/, "");
  if (/\bfetch\s+(first|next)\b/i.test(body)) {
    throw new Error("FETCH is not allowed; use LIMIT");
  }
  const m = /\blimit\s+(\d+|all)\b/i.exec(body);
  if (!m) return body + ` LIMIT ${ROW_LIMIT}`;
  if (m[1].toLowerCase() === "all" || parseInt(m[1], 10) > ROW_LIMIT) {
    return body.slice(0, m.index) + `LIMIT ${ROW_LIMIT}` + body.slice(m.index + m[0].length);
  }
  return body;
}

function requireArg(args, name) {
  const v = args ? args[name] : undefined;
  if (v === undefined || v === null || (typeof v === "string" && !v.trim())) {
    throw new Error(`Missing argument: ${name}`);
  }
  if (typeof v === "object" && !Array.isArray(v) && !Object.keys(v).length) {
    throw new Error(`Missing argument: ${name}`);
  }
  return v;
}

function assertWritable(name) {
  if (READ_ONLY) throw new Error(`Server is in READ_ONLY mode: "${name}" is not available`);
}

function assertTablesAllowed(sql) {
  if (!ALLOWED_TABLES.length) return;
  const refs = [...sql.matchAll(/\b(?:from|join)\s+((?:"[^"]+"|[a-z_][a-z0-9_]*)(?:\.(?:"[^"]+"|[a-z_][a-z0-9_]*))?)/gi)]
    .map((m) => m[1].replace(/"/g, "").split(".").pop().toLowerCase());
  if (/\bfrom\b[^()]*?,/i.test(sql)) {
    throw new Error("select tool: comma joins are not allowed; use explicit JOIN");
  }
  const bad = refs.filter((t) => !ALLOWED_TABLES.includes(t));
  if (bad.length) {
    throw new Error(`select tool: table not allowed: ${[...new Set(bad)].join(", ")}`);
  }
}

// --tables must also limit direct table access: describe_table, resources,
// prompts and the write tools take a table name instead of SQL, so the SQL
// check above never sees them.
function assertTableReadable(table) {
  if (!ALLOWED_TABLES.length) return;
  if (!ALLOWED_TABLES.includes(String(table).toLowerCase())) {
    throw new Error(`table not allowed: ${table}`);
  }
}

function validateSafeClause(clause, name = "clause") {
  if (typeof clause !== "string" || !clause.trim()) throw new Error(`Missing ${name}`);
  if (/;|\/\*|\*\/|--/.test(clause)) {
    throw new Error(`Forbidden SQL characters in ${name}: semicolons and comment tokens are rejected`);
  }
  return clause.trim();
}

async function handleToolCall(name, args) {
  const t0 = Date.now();
  try {
    if (!args || typeof args !== "object") throw new Error("Missing arguments");
    let rows;
    switch (name) {
      case "list_tables": {
        rows = await runSql(
          "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE' ORDER BY table_name"
        );
        if (ALLOWED_TABLES.length) {
          rows = rows.filter((r) => ALLOWED_TABLES.includes(String(r.table_name).toLowerCase()));
        }
        break;
      }
      case "describe_table": {
        const table = safeIdent(requireArg(args, "table"), "table name");
        assertTableReadable(table);
        rows = await runSql(
          "SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns WHERE table_schema='public' AND table_name=$1 ORDER BY ordinal_position",
          [table]
        );
        break;
      }
      case "select": {
        if (typeof args.sql !== "string") throw new Error("Missing argument: sql");
        if (!/^\s*select\b|^\s*with\b/i.test(args.sql)) throw new Error("select tool accepts SELECT or WITH queries only");
        if (/;/.test(args.sql.trim().replace(/\s*;?\s*$/, ""))) throw new Error("Multiple SQL statements separated by ';' are forbidden");
        const forbidden = args.sql.match(FORBIDDEN_RE);
        if (forbidden) {
          throw new Error(`select tool: function "${forbidden[1]}" is not allowed (reads files or session state on the DB host)`);
        }
        // data-modifying queries or CTEs: WITH x AS (DELETE ...) or WITH x AS (SELECT 1) DELETE ...
        if (READ_ONLY && /\b(insert|update|delete|merge|drop|alter|truncate)\b/i.test(args.sql)) {
          throw new Error(`Server is in READ_ONLY mode: data-modifying operations are not available`);
        }
        if (/\b(insert\s+into|update\s+\w|delete\s+from|drop\s+table|alter\s+table|truncate\s+table|merge\s+into)\b/i.test(args.sql)) {
          throw new Error("select tool accepts read-only queries only: data modifications are forbidden");
        }
        assertTablesAllowed(args.sql);
        rows = await runSql(limitSelect(args.sql));
        break;
      }
      case "insert": {
        const table = safeIdent(requireArg(args, "table"), "table name");
        assertTableReadable(table);
        assertWritable(name);
        const data = requireArg(args, "data");
        const cols = Object.keys(data).map((c) => safeIdent(c, "column"));
        const vals = Object.values(data);
        const ph = vals.map((_, i) => `$${i + 1}`).join(",");
        const sql = `INSERT INTO ${table} (${cols.join(",")}) VALUES (${ph}) RETURNING *`;
        rows = await runSql(sql, vals);
        break;
      }
      case "update": {
        const table = safeIdent(requireArg(args, "table"), "table name");
        assertTableReadable(table);
        assertWritable(name);
        const setObj = requireArg(args, "set");
        const setCols = Object.keys(setObj).map((c) => safeIdent(c, "column"));
        const vals = Object.values(setObj);
        const setClause = setCols.map((c, i) => `${c} = $${i + 1}`).join(", ");
        const whereClause = validateSafeClause(requireArg(args, "where"), "WHERE condition");
        rows = await runSql(`UPDATE ${table} SET ${setClause} WHERE ${whereClause} RETURNING *`, vals);
        break;
      }
      case "delete_rows": {
        const table = safeIdent(requireArg(args, "table"), "table name");
        assertTableReadable(table);
        assertWritable(name);
        const whereClause = validateSafeClause(requireArg(args, "where"), "WHERE condition");
        rows = await runSql(`DELETE FROM ${table} WHERE ${whereClause} RETURNING *`);
        break;
      }
      case "create_table": {
        assertWritable(name);
        await runSqlRaw(requireArg(args, "sql"));
        rows = [];
        break;
      }
      case "add_column": {
        assertWritable(name);
        const table = safeIdent(requireArg(args, "table"), "table name");
        assertTableReadable(table);
        const columnDef = requireArg(args, "column_def");
        if (typeof columnDef !== "string" || /;/.test(columnDef)) {
          throw new Error("add_column requires a column def like \"name TYPE [constraint]\" and must not contain ';' ");
        }
        await runSqlRaw(`ALTER TABLE ${table} ADD COLUMN ${columnDef}`);
        rows = [];
        break;
      }
      case "create_index": {
        assertWritable(name);
        const table = safeIdent(requireArg(args, "table"), "table name");
        assertTableReadable(table);
        const columns = String(requireArg(args, "columns"))
          .split(",")
          .map((c) => safeIdent(c.trim(), "column"))
          .join(",");
        await runSqlRaw(`CREATE INDEX ON ${table} (${columns})`);
        rows = [];
        break;
      }
      case "run_sql": {
        assertWritable(name);
        if (typeof args.sql !== "string") throw new Error("Missing argument: sql");
        rows = await runSqlRaw(args.sql);
        break;
      }
      default:
        throw new Error(`Unknown tool: ${name}`);
    }
    audit({ kind: "tool", tool: name, ok: true, ms: Date.now() - t0, args_size: JSON.stringify(args || {}).length });
    return mcpText(rows);
  } catch (err) {
    audit({ kind: "tool", tool: name, ok: false, ms: Date.now() - t0, error: String(err.message).slice(0, 300) });
    return mcpError(err.message);
  }
}

async function getTableNames() {
  return await runSql(
    "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE' ORDER BY table_name"
  );
}

async function getTableColumns(table) {
  return await runSql(
    "SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns WHERE table_schema='public' AND table_name=$1 ORDER BY ordinal_position",
    [table]
  );
}

async function getTableSampleRows(table, limit = 5) {
  const t = safeIdent(table, "table name");
  return await runSql(`SELECT * FROM ${t} LIMIT ${limit}`);
}

async function getTableCount(table) {
  const t = safeIdent(table, "table name");
  const r = await runSql(`SELECT COUNT(*)::int AS cnt FROM ${t}`);
  return r[0]?.cnt ?? 0;
}

function createMcpServer() {
  const mcpServer = new Server(
    { name: "pg-mcp", version: PKG.version },
    { capabilities: { tools: {}, resources: {}, prompts: {} } }
  );

  mcpServer.setRequestHandler(ListToolsRequestSchema, async () => ({
    tools: [
      { name: "list_tables", description: "List all tables", inputSchema: { type: "object", properties: {}, required: [] } },
      { name: "describe_table", description: "Show columns of a table", inputSchema: { type: "object", properties: { table: { type: "string" } }, required: ["table"] } },
      { name: "select", description: "Run a SELECT query", inputSchema: { type: "object", properties: { sql: { type: "string" } }, required: ["sql"] } },
      { name: "insert", description: "Insert data into a table", inputSchema: { type: "object", properties: { table: { type: "string" }, data: { type: "object" } }, required: ["table", "data"] } },
      { name: "update", description: "Update rows", inputSchema: { type: "object", properties: { table: { type: "string" }, set: { type: "object" }, where: { type: "string" } }, required: ["table", "set", "where"] } },
      { name: "delete_rows", description: "Delete rows by condition", inputSchema: { type: "object", properties: { table: { type: "string" }, where: { type: "string" } }, required: ["table", "where"] } },
      { name: "create_table", description: "Create a new table", inputSchema: { type: "object", properties: { sql: { type: "string" } }, required: ["sql"] } },
      { name: "add_column", description: "Add a column (schema migration)", inputSchema: { type: "object", properties: { table: { type: "string" }, column_def: { type: "string" } }, required: ["table", "column_def"] } },
      { name: "create_index", description: "Create an index", inputSchema: { type: "object", properties: { table: { type: "string" }, columns: { type: "string" } }, required: ["table", "columns"] } },
      { name: "run_sql", description: "Run any SQL statement", inputSchema: { type: "object", properties: { sql: { type: "string" } }, required: ["sql"] } },
    ],
  }));

  mcpServer.setRequestHandler(CallToolRequestSchema, async (request) => {
    return await handleToolCall(request.params.name, request.params.arguments);
  });

  mcpServer.setRequestHandler(ListResourcesRequestSchema, async () => {
    const tables = await getTableNames();
    return {
      resources: [
        {
          uri: "postgres://tables",
          name: "All Tables",
          description: "List of all tables in the public schema",
          mimeType: "application/json",
        },
        ...tables.map((t) => ({
          uri: `postgres://table/${t.table_name}`,
          name: `Table: ${t.table_name}`,
          description: `Columns and sample rows for table ${t.table_name}`,
          mimeType: "application/json",
        })),
      ],
    };
  });

  mcpServer.setRequestHandler(ReadResourceRequestSchema, async (request) => {
    const uri = request.params.uri;
    if (uri === "postgres://tables") {
      const tables = await getTableNames();
      return {
        contents: [{ uri, mimeType: "application/json", text: JSON.stringify(tables.map((r) => r.table_name), null, 2) }],
      };
    }
    // Два шаблона: postgres://table/{name} и postgres://table/{name}/schema.
    // Второй должен отдавать только колонки, поэтому отделяем суффикс ДО проверки имени.
    const tableMatch = uri.match(/^postgres:\/\/table\/([^/]+)(\/schema)?$/);
    if (tableMatch) {
      // URI приходит percent-encoded (клиент вправе прислать %20 и т.п.).
      // Декодируем ДО валидации, иначе в ошибке показывается сырой %20,
      // а имена с пробелами (quoted identifiers) становятся недоступны.
      let tableName = tableMatch[1];
      try {
        tableName = decodeURIComponent(tableName);
      } catch {
        throw new Error(`Invalid table name: ${tableName}`);
      }
      const schemaOnly = Boolean(tableMatch[2]);
      assertTableReadable(tableName);
      const columns = await getTableColumns(tableName);
      if (schemaOnly) {
        return {
          contents: [{
            uri,
            mimeType: "application/json",
            text: JSON.stringify({ table: tableName, columns }, null, 2),
          }],
        };
      }
      const count = await getTableCount(tableName);
      const sample = await getTableSampleRows(tableName);
      return {
        contents: [{
          uri,
          mimeType: "application/json",
          text: JSON.stringify({ table: tableName, columns, row_count: count, sample_rows: sample }, null, 2),
        }],
      };
    }
    throw new Error(`Resource not found: ${uri}`);
  });

  mcpServer.setRequestHandler(ListResourceTemplatesRequestSchema, async () => ({
    resourceTemplates: [
      {
        uriTemplate: "postgres://table/{name}",
        name: "Table Details",
        description: "Columns and sample data for a specific table",
        mimeType: "application/json",
      },
      {
        uriTemplate: "postgres://table/{name}/schema",
        name: "Table Schema",
        description: "Column definitions for a specific table",
        mimeType: "application/json",
      },
    ],
  }));

  mcpServer.setRequestHandler(ListPromptsRequestSchema, async () => ({
    prompts: [
      {
        name: "explain_table",
        description: "Explain the structure and content of a table",
        arguments: [
          { name: "table", description: "Table name", required: true },
          { name: "detail", description: "Detail level: basic or full", required: false },
        ],
      },
      {
        name: "query_data",
        description: "Generate an SQL query to answer a question about a table",
        arguments: [
          { name: "table", description: "Table name", required: true },
          { name: "question", description: "What data do you want to find?", required: true },
        ],
      },
    ],
  }));

  mcpServer.setRequestHandler(GetPromptRequestSchema, async (request) => {
    const { name, arguments: args } = request.params;
    if (name === "explain_table") {
      const table = args?.table;
      if (!table) throw new Error("Missing argument: table");
      assertTableReadable(table);
      const columns = await getTableColumns(table);
      const count = await getTableCount(table);
      const colDesc = columns.map((c) => `- ${c.column_name} (${c.data_type})${c.is_nullable === "NO" ? " NOT NULL" : ""}${c.column_default ? ` DEFAULT ${c.column_default}` : ""}`).join("\n");
      const detail = args?.detail ?? "basic";
      let sample = "";
      if (detail === "full") {
        const rows = await getTableSampleRows(table, 10);
        sample = "\n\nSample rows:\n" + JSON.stringify(rows, null, 2);
      }
      audit({ kind: "prompt", prompt: name, ok: true, table });
      return {
        messages: [
          {
            role: "user",
            content: {
              type: "text",
              text: `Table \`${table}\` has ${count} rows.\n\nColumns:\n${colDesc}${sample}\n\nExplain what this table stores and suggest example queries.`,
            },
          },
        ],
      };
    }
    if (name === "query_data") {
      const table = args?.table;
      const question = args?.question;
      if (!table || !question) throw new Error("Missing required arguments");
      assertTableReadable(table);
      const columns = await getTableColumns(table);
      const colList = columns.map((c) => `${c.column_name} ${c.data_type}`).join(", ");
      audit({ kind: "prompt", prompt: name, ok: true, table });
      return {
        messages: [
          {
            role: "user",
            content: {
              type: "text",
              text: `Table \`${table}\` has columns: ${colList}\n\nQuestion: ${question}\n\nWrite a PostgreSQL query to answer this question.`,
            },
          },
        ],
      };
    }
    throw new Error(`Unknown prompt: ${name}`);
  });

  return mcpServer;
}

const app = express();
app.use(express.json());

app.post("/mcp", async (req, res) => {
  const auth = req.headers["authorization"];
  const t0 = Date.now();
  if (SECRET_KEY && !tokenMatches(auth)) {
    audit({ kind: "http", event: "unauthorized", ok: false, ms: Date.now() - t0 });
    return res.status(401).json({ error: "Unauthorized: Missing or invalid token" });
  }
  try {
    const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined });
    const server = createMcpServer();
    res.on("close", () => {
      transport.close();
      server.close();
      audit({ kind: "http", event: "request_done", ok: true, ms: Date.now() - t0 });
    });
    await server.connect(transport);
    await transport.handleRequest(req, res, req.body);
  } catch (error) {
    if (!res.headersSent) {
      res.status(500).json({ jsonrpc: "2.0", error: { code: -32603, message: error.message }, id: null });
    }
  }
});

app.get("/health", (_req, res) => {
  res.json({ ok: true, read_only: READ_ONLY, auth_required: Boolean(SECRET_KEY) });
});

app.get("/mcp", (_req, res) => {
  res.status(405).json({ jsonrpc: "2.0", error: { code: -32000, message: "Server does not stream by GET in stateless mode" }, id: null });
});

app.delete("/mcp", (_req, res) => {
  res.status(405).json({ jsonrpc: "2.0", error: { code: -32000, message: "No sessions persisted" }, id: null });
});

/* ---------------------------------------------------------------------------
   Transports
   ------------------------------------------------------------------------- */

function dbTarget() {
  if (DATABASE_URL) {
    try {
      const u = new URL(DATABASE_URL);
      return {
        user: decodeURIComponent(u.username) || "(default)",
        host: u.hostname,
        port: u.port || "5432",
        database: u.pathname.replace(/^\//, "") || "(default)",
      };
    } catch {
      return { user: "(url)", host: "(url)", port: "", database: "(url)" };
    }
  }
  return {
    user: poolConfig.user || "postgres",
    host: poolConfig.host || "localhost",
    port: poolConfig.port || "5432",
    database: poolConfig.database || "testPost2",
  };
}

function startHttp() {
  app.listen(APP_PORT, HOST, () => {
    const db = dbTarget();
    console.log(`pg-mcp ${PKG.version} (http) on port ${APP_PORT}`);
    console.log(`http://${HOST}:${APP_PORT}/mcp`);
    console.log(`Health: http://${HOST}:${APP_PORT}/health`);
    console.log(`DB role: ${db.user}@${db.host}:${db.port}/${db.database}`);
    if (READ_ONLY) console.log("READ_ONLY mode is ON (enforced by PostgreSQL: default_transaction_read_only=on)");
    // Read-only не мешает чтению: под суперпользователем остаются доступны
    // pg_shadow и pg_read_file, поэтому в read-only режиме роль postgres — ошибка.
    if (READ_ONLY && db.user === "postgres") {
      console.log("WARNING: read-only mode under the 'postgres' superuser role - use 'mcp_ro' (db/roles/01_create_mcp_ro.sql)");
    }
    if (!SECRET_KEY) console.log("WARNING: auth disabled by ALLOW_NO_AUTH=1 - do not expose this port publicly");
    else console.log("Auth: Bearer token required");
  });
}

async function startStdio() {
  // stdout is the JSON-RPC channel, so every diagnostic must go to stderr.
  const transport = new StdioServerTransport();
  const server = createMcpServer();
  await server.connect(transport);
  console.error(`pg-mcp: stdio ready (read_only=${READ_ONLY}, row_limit=${ROW_LIMIT})`);
}

if (TRANSPORT === "stdio") {
  startStdio().catch((err) => {
    console.error("FATAL:", err && err.message ? err.message : err);
    process.exit(1);
  });
} else {
  startHttp();
}
