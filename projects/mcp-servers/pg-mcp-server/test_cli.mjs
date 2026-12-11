// CLI and configuration checks: every case spawns the real server over stdio.
//
// Run: node test_cli.mjs   (PG_* from the environment or .env)
import "./test_env.mjs";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { spawnSync } from "child_process";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const SERVER = path.join(DIR, "server.js");
const pkg = JSON.parse(fs.readFileSync(path.join(DIR, "package.json"), "utf8"));

let pass = 0;
let fail = 0;
const ok = (id, cond, extra = "") => {
  if (cond) {
    pass++;
    console.log(`PASS  ${id}`);
  } else {
    fail++;
    console.log(`FAIL  ${id}${extra ? " :: " + extra : ""}`);
  }
};

const baseEnv = Object.fromEntries(
  Object.entries(process.env).filter(([, v]) => v !== undefined),
);
for (const k of ["READ_ONLY", "ALLOW_WRITE", "ALLOWED_TABLES", "ROW_LIMIT", "MCP_TRANSPORT"]) {
  delete baseEnv[k];
}

const run = (args, env = baseEnv) => {
  const r = spawnSync(process.execPath, [SERVER, ...args], {
    env,
    encoding: "utf8",
    timeout: 20000,
    input: "",
  });
  return { status: r.status, out: (r.stdout || "") + (r.stderr || "") };
};

async function withClient(args, env, fn) {
  const transport = new StdioClientTransport({
    command: process.execPath,
    args: [SERVER, ...args],
    env,
    stderr: "pipe",
  });
  const client = new Client({ name: "cli-test", version: "1" });
  try {
    await client.connect(transport);
    return await fn(client);
  } finally {
    await client.close().catch(() => {});
  }
}

const v = run(["--version"]);
ok("--version prints the package version", v.status === 0 && v.out.includes(pkg.version), v.out.trim().slice(0, 80));

const h = run(["--help"]);
ok("--help lists the options", h.status === 0 && h.out.includes("--transport") && h.out.includes("--row-limit"));
ok("--help does not start a server", !/listening|ready/i.test(h.out));

const bad = run(["--nope"]);
ok("unknown option is rejected", bad.status !== 0 && /unknown option/i.test(bad.out), bad.out.trim().slice(0, 80));

await withClient(["--read-only"], { ...baseEnv, READ_ONLY: "0" }, async (c) => {
  const ins = await c.callTool({ name: "insert", arguments: { table: "actor", data: { a: 1 } } });
  ok("--read-only beats READ_ONLY=0", ins.isError === true && ins.content[0].text.includes("READ_ONLY"));
});

await withClient(["--allow-write"], baseEnv, async (c) => {
  const ins = await c.callTool({ name: "insert", arguments: { table: "_no_such_table_", data: { a: 1 } } });
  const text = ins.content?.[0]?.text || "";
  ok("--allow-write lifts the read-only guard", !text.includes("READ_ONLY"), text.slice(0, 100));
});

await withClient(["--tables", "pg_class"], baseEnv, async (c) => {
  const text = (r) => (r.content?.[0]?.text || "") + " " + (r.structuredContent ? JSON.stringify(r.structuredContent) : "");
  // The allowlist check itself is what is under test, so compare the error
  // text: "table not allowed" must appear for an unlisted table and must not
  // appear for a listed one, whatever the role can actually read.
  const allowed = await c.callTool({ name: "describe_table", arguments: { table: "pg_class" } });
  const other = await c.callTool({ name: "describe_table", arguments: { table: "pg_database" } });
  const listed = await c.callTool({ name: "list_tables", arguments: {} });
  let names = [];
  try { names = JSON.parse(listed.content[0].text); } catch { /* error text */ }
  ok("--tables allows the listed table", !/table not allowed/i.test(text(allowed)), text(allowed).slice(0, 90));
  ok("--tables blocks other tables", /table not allowed/i.test(text(other)), text(other).slice(0, 90));
  ok(
    "--tables filters list_tables",
    Array.isArray(names) && names.every((r) => r.table_name === "pg_class"),
    JSON.stringify(names).slice(0, 80),
  );
});

await withClient(["--row-limit", "2"], { ...baseEnv, ROW_LIMIT: "100" }, async (c) => {
  const r = await c.callTool({ name: "select", arguments: { sql: "SELECT g AS x FROM generate_series(1, 50) g" } });
  const rows = JSON.parse(r.content[0].text);
  ok("--row-limit beats ROW_LIMIT", rows.length === 2, `got ${rows.length}`);
});

const url = `postgres://${process.env.PG_USER}:${encodeURIComponent(process.env.PG_PASSWORD)}@${process.env.PG_HOST || "127.0.0.1"}:${process.env.PG_PORT || "5432"}/${process.env.PG_DATABASE || "postgres"}`;
await withClient(["--url", url], baseEnv, async (c) => {
  const r = await c.callTool({ name: "list_tables", arguments: {} });
  let arr = null;
  try { arr = JSON.parse(r.content[0].text); } catch { /* error text */ }
  ok("--url connection string works", Array.isArray(arr));
});

await withClient([], { ...baseEnv, PG_PORT: "1" }, async (c) => {
  const r = await c.callTool({ name: "list_tables", arguments: {} });
  const text = r.content?.[0]?.text || "";
  ok("unreachable database is reported", r.isError === true && /ECONNREFUSED|connect|timeout/i.test(text), text.slice(0, 90));
});

const httpNoToken = run(["--transport", "http", "--port", "9997"]);
ok("http without a token refuses to start", /FATAL|REMOTE_SECRET_KEY/i.test(httpNoToken.out), httpNoToken.out.trim().slice(0, 90));

console.log(`\n===== ${pass} passed, ${fail} failed (CLI) =====`);
process.exit(fail ? 1 : 0);
