# Changelog

## 0.1.3 - 2026-12-11

Everything below is in 0.1.3. The 0.1.2 tarball was packed before these changes.

## 0.1.2 - 2026-12-11

Packed from the previous state; superseded by 0.1.3.

### Added

- `test_stdio.mjs`: the default stdio transport is covered end to end - server
  name and version, 10 tools, a real query and a refused write.
- `.env.example`; the tests read `.env` (gitignored) so `npm test` works without
  exporting `PG_*` by hand.

### Fixed

- `npm test` stops with exit code 2 and an explicit message when no database is
  reachable, instead of reporting a false pass for the read-only `select` check.
- The tests bind `127.0.0.1` explicitly and no longer depend on how `localhost`
  resolves, which occasionally made the HTTP client time out on Windows.
- `package.json` no longer starts with a byte-order mark, so `JSON.parse` works
  without stripping it.

### Docs

- The README explains that the tests need a live PostgreSQL and gives ready-made
  commands for the demo database and for a local one.

## 0.1.1 - 2026-12-11

Republished the 0.1.0 contents; superseded by 0.1.2.

## 0.1.0 - 2026-12-11

First published release. The server itself existed before; this version makes
it installable.

### Added

- `stdio` transport (new default) for Claude Desktop, Cursor, opencode and any
  client that spawns the process locally. `--transport http` keeps the previous
  Streamable HTTP mode.
- CLI flags with environment fallbacks: `--url`, `--transport`, `--port`,
  `--host`, `--token`, `--row-limit`, `--tables`, `--audit`, `--read-only`,
  `--allow-write`, `--allow-no-auth`, `--help`, `--version`.
- `DATABASE_URL` connection string support (`postgres://user:pass@host:port/db`).
- `pg-mcp` binary (`bin` entry), so the server runs via `npx @aliyrd/pg-mcp`.
- MIT `LICENSE`, `SECURITY.md`, this changelog.
- Docker image and a `docker compose` demo with a seeded Postgres database.
- Tests split by intent: `test_readonly.mjs` (policy) and `test_server.mjs`
  (protocol, tools, audit); the write path runs only with `PG_WRITE_TEST=1`.

### Changed

- Input validation now runs before the read-only guard, so an invalid table
  name is reported as such in both modes.
- `serverInfo` reports the package name and version instead of a hardcoded
  string.
- Startup refuses an unauthenticated HTTP listener unless `--allow-no-auth`.

### Fixed

- `--help` no longer starts a server on stdin.
