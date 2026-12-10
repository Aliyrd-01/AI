# Security Policy

## Supported versions

Only the latest published minor version receives security fixes.

| Version | Supported |
|---|---|
| 0.1.x | yes |

## Reporting a vulnerability

Open a private security advisory on GitHub:
https://github.com/Aliyrd-01/AI/security/advisories/new

Please do not open a public issue for anything that could let a client escape
the read-only guarantees. Include the version, the tool call and the observed
behaviour. Expected first response: 5 business days.

## Threat model

The server is designed for the case "an LLM may read my database but must not
be able to damage it". It assumes the model (and the client) can be wrong,
prompt-injected or hostile. It does not assume the database host is
compromised.

Three layers, in order of strength:

1. **Database role.** The recommended role (`db/roles/01_create_mcp_ro.sql`)
   is `NOSUPERUSER NOINHERIT`, has `default_transaction_read_only=on`,
   `SELECT` only, and no `CREATE` on `public`. Write attempts fail in
   PostgreSQL itself, whatever the server code does.
2. **Server policy.** `READ_ONLY` (default on) refuses every write tool;
   `select` accepts one `SELECT`/`WITH` statement only; function and table
   allowlists are enforced; identifiers are validated.
3. **Transport.** HTTP mode refuses to start without a bearer token
   (constant-time comparison); `--allow-no-auth` exists for loopback
   experiments only and is logged loudly at startup.

## What the server cannot protect you from

- A role with write privileges. If you start it with `--allow-write` and a
  superuser, nothing in this server stops the model from writing.
- `SELECT` queries that are expensive. `LEVEL`/row limits do not bound CPU
  time: use a statement timeout and a read replica for untrusted use.
- Data exposure through legitimate reads. If the role can read `customer`,
  the model can read `customer`. Use views, column grants or a separate
  schema for anything sensitive.
- Secrets in the audit log. Arguments are logged by size and tool name; the
  SQL text is not logged by default, so avoid passing secrets as literals.
