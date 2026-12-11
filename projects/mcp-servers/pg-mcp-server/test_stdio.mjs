// stdio transport test: this is the default mode (the client spawns the process),
// so it is checked separately from the HTTP tests.
//
// Run: node test_stdio.mjs   (PG_* from the environment or .env)
import "./test_env.mjs";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, "package.json"), "utf8"));

let pass = 0;
let fail = 0;
const ok = (name, cond, extra = "") => {
  if (cond) {
    pass++;
    console.log(`PASS  ${name}`);
  } else {
    fail++;
    console.log(`FAIL  ${name}${extra ? " (" + extra + ")" : ""}`);
  }
};

const env = Object.fromEntries(
  Object.entries(process.env).filter(([, v]) => v !== undefined),
);
// Make sure the child inherits the default mode, not a leftover write flag.
delete env.READ_ONLY;
delete env.ALLOW_WRITE;

const transport = new StdioClientTransport({
  command: process.execPath,
  args: [path.join(__dirname, "server.js")],
  env,
  stderr: "pipe",
});

const client = new Client({ name: "stdio-test", version: "1.0.0" });
let serverErr = "";
transport.stderr?.on("data", (d) => {
  serverErr += d.toString();
});

try {
  await client.connect(transport);
  ok("stdio connect", true);

  const info = client.getServerVersion();
  // The client-facing name is the short one (no scope); the version comes from package.json.
  ok("serverInfo name", info?.name === pkg.name.split("/").pop(), JSON.stringify(info));
  ok("serverInfo version", info?.version === pkg.version, JSON.stringify(info));

  const tools = await client.listTools();
  ok("10 tools over stdio", tools.tools.length === 10, `got ${tools.tools.length}`);

  const tables = await client.callTool({ name: "list_tables", arguments: {} });
  let parsed = null;
  try {
    parsed = JSON.parse(tables.content?.[0]?.text ?? "");
  } catch {
    /* not JSON: the database answered with an error */
  }
  if (!Array.isArray(parsed)) {
    console.log(
      "FAIL  PostgreSQL is not reachable — set PG_PASSWORD (plus PG_HOST/PG_PORT/PG_USER/PG_DATABASE or DATABASE_URL),",
    );
    console.log("      or start the demo database: cd examples/demo && docker compose up -d db");
    console.log("      server said: " + String(tables.content?.[0]?.text || "").slice(0, 200));
    await client.close();
    process.exit(2);
  }
  ok("list_tables over stdio", true);

  const sel = await client.callTool({
    name: "select",
    arguments: { sql: "SELECT 1::int AS x" },
  });
  ok("select over stdio", sel.isError !== true && sel.content[0].text.includes('"x": 1'));

  // Default mode must stay read-only when the flag is absent.
  const ins = await client.callTool({
    name: "insert",
    arguments: { table: parsed[0]?.table_name || "actor", data: { a: 1 } },
  });
  ok(
    "stdio default is read-only",
    ins.isError === true && ins.content[0].text.includes("READ_ONLY"),
  );
} catch (e) {
  console.log("FAIL  stdio session: " + (e?.message || String(e)));
  if (serverErr.trim()) console.log("      server stderr: " + serverErr.trim().slice(0, 300));
  fail++;
} finally {
  await client.close().catch(() => {});
}

console.log(`\n===== ${pass} passed, ${fail} failed (stdio) =====`);
process.exit(fail ? 1 : 0);
