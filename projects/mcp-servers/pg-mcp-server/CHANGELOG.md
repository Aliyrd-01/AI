# Changelog

## 0.1.2 - 2026-12-11

The 0.1.1 tarball was packed from the previous state, so the changes below
exist in the repository and in this release, not in 0.1.1. Use 0.1.2.

## 0.1.1 - 2026-12-11

### Fixed

- `npm test` now stops with exit code 2 and an explicit message when no database
  is reachable, instead of reporting a false pass for the read-only `select`
  check.

### Docs

- The README explains that the tests need a live PostgreSQL and gives ready-made
  commands for the demo database and for a local one.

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
