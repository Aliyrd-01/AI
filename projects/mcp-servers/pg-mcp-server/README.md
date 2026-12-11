# pg-mcp

A read-only PostgreSQL MCP server. Gives an AI assistant SQL access that cannot
damage the database: the restriction is enforced by the PostgreSQL role, not
just by prompts.

Built on the official [`@modelcontextprotocol/sdk`](https://github.com/modelcontextprotocol/typescript-sdk).
Works over **stdio** (Claude Desktop, Cursor, opencode, VS Code) or
**Streamable HTTP** (`POST /mcp`, bearer token) for remote use.

```
npm install -g @aliyrd/pg-mcp        # or: npx @aliyrd/pg-mcp
```

## Why another one

Most PostgreSQL MCP servers let the model write because that is the fastest demo.
This one starts from the opposite side: the model may only read, and the
guarantee does not depend on the model behaving.

| Layer | What it stops |
|---|---|
| PostgreSQL role `mcp_ro` (`NOSUPERUSER`, `default_transaction_read_only=on`, `SELECT` only) | Any write, `pg_read_file`, `pg_shadow` - rejected by the database itself |
| Server policy (`READ_ONLY=1` by default) | All write tools return `READ_ONLY`; `select` accepts one `SELECT`/`WITH` statement |
| Transport (HTTP) | Refuses to start without a bearer token; constant-time comparison |

That is the whole product: **an agent that can read your schema and rows but
cannot `DROP`, `UPDATE` or `COPY ... TO PROGRAM`.**

## Quick start (stdio, 2 minutes)

The client spawns the process; no ports, no tokens.

```jsonc
// Claude Desktop: %APPDATA%\Claude\claude_desktop_config.json
// Cursor:         ~/.cursor/mcp.json
{
  "mcpServers": {
    "pg-mcp": {
      "command": "npx",
      "args": [
        "-y", "@aliyrd/pg-mcp",
        "--url", "postgres://mcp_ro:YOUR_PASSWORD@localhost:5432/appdb"
      ]
    }
  }
}
```

Or without `npx`:

```bash
npm install -g @aliyrd/pg-mcp
pg-mcp --url postgres://mcp_ro:secret@localhost:5432/appdb
```

Then ask: *"list the tables and show 5 rows from orders"*.

### Create the read-only role first

```bash
psql -U postgres -d appdb -f db/roles/01_create_mcp_ro.sql
psql -U postgres -d appdb -f db/roles/02_check_mcp_ro.sql   # expect 6 x OK
```

The scripts create a role with `SELECT` only and prove that writes,
`pg_shadow` and `pg_read_file` are closed. Starting the server as `postgres`
(superuser) prints a warning - read-only mode does not protect `pg_shadow`.

## Remote mode (Streamable HTTP)

```bash
pg-mcp --transport http --host 127.0.0.1 --port 9002 \
       --token "$PG_MCP_TOKEN" --audit ./mcp-audit.jsonl
```

- MCP endpoint: `POST http://127.0.0.1:9002/mcp`
- Health: `GET http://127.0.0.1:9002/health` -> `{ ok, read_only, auth_required }`
- Auth: `Authorization: Bearer <token>`

An empty token is a fatal error in HTTP mode, and so is a public bind without
one. Use `--allow-no-auth` only for loopback experiments - it is logged loudly.

Put it behind TLS (Caddy, nginx, a tunnel). A bearer token over plain HTTP is a
token in the clear.

## CLI

```
pg-mcp [options]

--url <postgres://...>   Connection string (or PG_* env vars)
--transport <stdio|http> Transport to serve (default: stdio)
--port <n>               HTTP port (default: 9002)
--host <addr>            HTTP bind address (default: 127.0.0.1)
--token <token>          Bearer token for HTTP (required unless --allow-no-auth)
--row-limit <n>          Max rows returned by select (default: 100)
--tables <a,b,c>         Allowlist of readable tables (default: all)
--audit <file>           Append JSONL audit log
--read-only              Read-only mode (default)
--allow-write            Enable insert/update/delete/DDL tools
--allow-no-auth          HTTP without token (local experiments only)
-h, --help               Show help
-v, --version            Show version
```

Environment fallbacks: `DATABASE_URL`, `PG_HOST`, `PG_PORT`, `PG_USER`,
`PG_PASSWORD`, `PG_DATABASE`, `MCP_TRANSPORT`, `PORT`, `HOST`,
`REMOTE_SECRET_KEY`, `ROW_LIMIT`, `ALLOWED_TABLES`, `AUDIT_FILE`, `READ_ONLY`,
`ALLOW_NO_AUTH`. Precedence: CLI flag > environment variable > default.

## Docker

```bash
docker build -t pg-mcp .
docker run --rm -i -e DATABASE_URL=postgres://mcp_ro:secret@host.docker.internal:5432/appdb pg-mcp
```

`-i` is required for stdio. For a complete local demo (Postgres + seed data +
the server) use compose:

```bash
cd examples/demo && docker compose up --build
```

## Tools

| Tool | Purpose | Arguments | Read-only |
|---|---|---|---|
| `list_tables` | Tables in the `public` schema | - | yes |
| `describe_table` | Columns and types | `table` | yes |
| `select` | Read data (`SELECT`/`WITH` only) | `sql` | yes |
| `insert` | Insert rows | `table`, `data` | no |
| `update` | Update rows | `table`, `set`, `where` | no |
| `delete_rows` | Delete rows | `table`, `where` | no |
| `create_table` | DDL: create table | `sql` | no |
| `add_column` | DDL: add column | `table`, `column_def` | no |
| `create_index` | DDL: index | `table`, `columns` | no |
| `run_sql` | Arbitrary SQL | `sql` | no |

Resources: `postgres://tables`, `postgres://table/{name}`.
Prompts: `explain_table(table, detail?)`, `query_data(table, question)`.

Identifiers are validated against `^[A-Za-z_][A-Za-z0-9_]{0,62}$` and values are
passed as bind parameters (`$1`), never concatenated into SQL.

## Write mode

`--allow-write` (or `READ_ONLY=0`) enables the write tools. This is an
administration mode, not the default: use a dedicated role without `SUPERUSER`
and without `CREATE` on schemas you do not own, keep an audit file, and do not
expose it to an untrusted client. The server does not add previews,
confirmations or row limits to writes.

## Audit

`--audit ./mcp-audit.jsonl` appends one JSON object per event:

```json
{"ts":"2026-12-10T12:00:00.000Z","kind":"tool","tool":"select","ok":true,"ms":12,"args_size":84}
{"ts":"2026-12-10T12:00:01.000Z","kind":"http","event":"unauthorized","ip":"127.0.0.1"}
```

SQL text is not logged; sizes and tool names are. Passwords are never logged -
there is a test for that.

## Tests

The tests talk to a real PostgreSQL: the server's guarantees are enforced by the
database, so there is nothing to assert without one. Point them at a database first.

```bash
# 1. Simplest: copy the template and fill in your database
cp .env.example .env && $EDITOR .env

# 2. Or use the demo database from examples/demo (Postgres on 127.0.0.1:55432)
cd examples/demo && docker compose up -d db && cd ../..
export PG_HOST=127.0.0.1 PG_PORT=55432 PG_USER=mcp_ro PG_PASSWORD=demo_read_only PG_DATABASE=demodb

npm test                  # 5 read-only + 7 stdio + 13 CLI + 30 HTTP checks
PG_WRITE_TEST=1 npm test  # plus the write path (needs a role with DDL/DML)
```

`.env` is read by the tests and is gitignored; exported `PG_*` variables win over
it. On Windows PowerShell the variables and the flag are set like this:

```powershell
$env:PG_PASSWORD="demo_read_only"   # and PG_HOST / PG_PORT / PG_USER / PG_DATABASE
npm test
$env:PG_WRITE_TEST="1"; npm test    # plus the write path
```

Without a reachable database every file stops with exit code 2 and prints the
reason and the server's own error; none of them reports a green run for checks
that needed the database. `test_readonly.mjs` checks the safe default,
`test_stdio.mjs` drives the default stdio transport end to end, `test_cli.mjs`
covers the flags (`--read-only`, `--allow-write`, `--tables`, `--row-limit`,
`--url`, unknown option, HTTP without a token), and `test_server.mjs` boots its
own instance on port 9992 and exercises tools, resources, prompts and the audit
log. All stop their server at the end.

## Limitations

- One pool per process, no query queue or pooler.
- `ROW_LIMIT` is a hard cap: `select` appends `LIMIT n` when the query has none
  and rewrites a larger explicit `LIMIT` down to the cap. `FETCH FIRST/NEXT` is
  rejected.
- No statement timeout or cost limit; a slow `SELECT` can still burn CPU. Set
  `statement_timeout` on the role for untrusted use.
- Table listing and resources cover the `public` schema only.
- Audit writes are synchronous.
- Write mode (`--allow-write`) has no previews, confirmations or per-row limits.

## Links

- Security model and reporting: [SECURITY.md](SECURITY.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)
- License: MIT

---

## По-русски

`pg-mcp` - MCP-сервер к PostgreSQL для AI-ассистентов, который **не может
изменить базу**. Ограничение держит сама PostgreSQL: роль `mcp_ro` без
`SUPERUSER` и с `default_transaction_read_only=on`. Сервер только дублирует
запрет на уровне кода.

```bash
# 1. роль только для чтения
psql -U postgres -d appdb -f db/roles/01_create_mcp_ro.sql

# 2. запуск через stdio (Claude Desktop / Cursor / opencode)
npx @aliyrd/pg-mcp --url postgres://mcp_ro:пароль@localhost:5432/appdb

# 3. удалённый режим с токеном
pg-mcp --transport http --port 9002 --token "$PG_MCP_TOKEN" --audit ./audit.jsonl
```

Запись включается только явно: `--allow-write`. Аудит - `--audit file.jsonl`,
health - `GET /health`, проверки - `npm test`.
