// READ_ONLY mode smoke-test: поднимаем сервер БЕЗ READ_ONLY в окружении —
// проверяем, что режим read-only включён по умолчанию (защита от регресса:
// если кто-то поменяет дефолт на запись, этот тест покраснеет).
import "./test_env.mjs"; // PG_* from .env, if present
import { spawn } from "child_process";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = "9993";
delete process.env.READ_ONLY;
process.env.PORT = PORT;
process.env.HOST = "127.0.0.1";
process.env.REMOTE_SECRET_KEY = process.env.REMOTE_SECRET_KEY || "testtoken123";

let serverErr = "";
const server = spawn(process.execPath, [path.join(__dirname, "server.js"), "--transport", "http"], {
  env: process.env,
  stdio: ["ignore", "pipe", "pipe"],
});
server.stderr.on("data", (d) => { serverErr += d.toString(); });

// Ждём реальную готовность: фиксированная пауза давала ECONNREFUSED
// на медленном старте (node + pg pool).
async function waitForHealth(url, timeoutMs = 20000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    try {
      const r = await fetch(url);
      if (r.ok) return true;
    } catch {
      /* сервер ещё не слушает */
    }
    await new Promise((r) => setTimeout(r, 200));
  }
  return false;
}

const ready = await waitForHealth(`http://127.0.0.1:${PORT}/health`);
if (!ready) {
  server.kill();
  console.log("FAIL  server did not become ready within 20s");
  if (serverErr) console.error("      server stderr:", serverErr.trim());
  process.exit(1);
}

const URL_ = `http://127.0.0.1:${PORT}/mcp`;
const c = new Client({ name: "ro", version: "1" });
await c.connect(new StreamableHTTPClientTransport(new URL(URL_), { requestInit: { headers: { Authorization: `Bearer ${process.env.REMOTE_SECRET_KEY}` } } }));

let pass = 0, fail = 0;
const chk = (n, x) => { x ? (pass++, console.log("PASS  " + n)) : (fail++, console.log("FAIL  " + n)); };

// READ_ONLY не задан в окружении — сервер обязан сам объявить read-only.
const health = await (await fetch(`http://127.0.0.1:${PORT}/health`)).json();
chk("default mode is read-only", health.read_only === true);

// Без живой БД остальные проверки бессмысленны: «select разрешён политикой»
// прошёл бы и при недоступной базе. Проверяем подключение и выходим с кодом 2,
// чтобы CI и человек видели «нет базы», а не зелёный прогон.
const probe = await c.callTool({ name: "list_tables", arguments: {} });
let dbOk = false;
try { dbOk = Array.isArray(JSON.parse(probe.content?.[0]?.text ?? "")); } catch { /* не JSON — ошибка БД */ }
if (!dbOk) {
  server.kill();
  console.log("FAIL  PostgreSQL is not reachable — set PG_PASSWORD (plus PG_HOST/PG_PORT/PG_USER/PG_DATABASE or DATABASE_URL),");
  console.log("      or start the demo database: cd examples/demo && docker compose up -d db");
  console.log("      server said: " + String(probe.content?.[0]?.text || "").slice(0, 200));
  process.exit(2);
}

const sel = await c.callTool({ name: "select", arguments: { sql: "SELECT 1" } });
// Политика проверяется отдельно от состояния базы: важно, что инструмент не
// отвергнут самим read-only режимом.
const selText = (sel.content?.[0]?.text || "");
chk(
  "readonly select allowed by policy",
  sel.isError !== true || !selText.includes("READ_ONLY"),
);
if (sel.isError === true) console.log("      note: select reached DB but failed there:", selText.slice(0, 120));
const ins = await c.callTool({ name: "insert", arguments: { table: "city", data: { city: "x" } } });
chk("readonly insert blocked", ins.isError === true && ins.content[0].text.includes("READ_ONLY"));
const upd = await c.callTool({ name: "run_sql", arguments: { sql: "DELETE FROM city" } });
chk("readonly run_sql blocked", upd.isError === true && upd.content[0].text.includes("READ_ONLY"));
// data-modifying CTE через select не должен проходить
const cte = await c.callTool({
  name: "select",
  arguments: { sql: "WITH x AS (DELETE FROM city RETURNING *) SELECT * FROM x" },
});
chk("readonly CTE write blocked", cte.isError === true && cte.content[0].text.includes("READ_ONLY"));
server.kill();
console.log(`\n===== ${pass} passed, ${fail} failed (READ_ONLY) =====`);
process.exit(fail ? 1 : 0);
