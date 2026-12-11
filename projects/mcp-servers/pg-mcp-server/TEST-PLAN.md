# План тестирования: MCP (сервер, пакет, демо, сайт)

Область: сервер `pg-mcp`, npm-пакет `@aliyrd/pg-mcp`, Docker-демо, CI, страница
`ai-mcp` на сайте (RU/EN/UA).

Обозначения: **PASS** — проверено, **FAIL** — дефект, **BLOCK** — нет условий
(например, не запущен Docker), **TODO** — не автоматизировано, проверяется руками.

---

## 1. Пакет (PKG)

| ID | Проверка | Как | Ожидание |
|----|----------|-----|----------|
| PKG-1 | Версия в реестре | `npm view @aliyrd/pg-mcp version` | совпадает с `package.json` |
| PKG-2 | Состав тарбола | `npm pack --dry-run` | только `server.js`, `db/`, `README`, `LICENSE`, `SECURITY`, `CHANGELOG`, `package.json` |
| PKG-3 | Секреты не в пакете | список файлов выше | нет `.env`, тестов, `.npmrc`, логов аудита |
| PKG-4 | Установка из реестра | `npm i @aliyrd/pg-mcp@<ver>` во временной папке | ставится без ошибок |
| PKG-5 | Бин `pg-mcp` | `pg-mcp --version`, `pg-mcp --help` | версия и справка |
| PKG-6 | Запуск через npx | `npx -y @aliyrd/pg-mcp@<ver> --version` | версия |
| PKG-7 | README в тарболе | `tar -xzf … && grep` | актуальный раздел Tests |
| PKG-8 | Лицензия и метаданные | `npm view @aliyrd/pg-mcp license repository engines` | MIT, ссылка на репо, `>=18` |
| PKG-9 | `package.json` без BOM | `JSON.parse` без чистки | парсится |

## 2. Сервер: stdio (STD)

| ID | Проверка | Ожидание |
|----|----------|----------|
| STD-1 | Подключение клиента по stdio | handshake проходит |
| STD-2 | `serverInfo` | имя `pg-mcp`, версия из `package.json` |
| STD-3 | Список инструментов | ровно 10, имена стабильны |
| STD-4 | Схемы аргументов | `required` соответствует коду |
| STD-5 | `list_tables` | JSON-массив |
| STD-6 | `describe_table` | колонки, типы, nullable, default |
| STD-7 | `select` | корректный JSON, `isError` не выставлен |
| STD-8 | `select` + не-SELECT | ошибка «SELECT or WITH» |
| STD-9 | `ROW_LIMIT` | превышение переписывается, `FETCH` отклонён |
| STD-10 | Запись по умолчанию | `insert/update/delete_rows/create_table/run_sql` → `READ_ONLY` |
| STD-11 | data-modifying CTE | заблокирован |
| STD-12 | Инъекция в имени таблицы | отклонена до обращения к БД |
| STD-13 | Запрещённые функции (`pg_read_file`, `pg_shadow`) | отклонены |
| STD-14 | Ресурсы | `postgres://tables`, `table/{name}`, `/schema`, 2 шаблона |
| STD-15 | Промпты | `explain_table` (basic/full), `query_data`, 2 штуки |
| STD-16 | Аудит | файл создаётся, строки JSONL, пароля нет |
| STD-17 | Ошибка без БД | код 2 и понятное сообщение |
| STD-18 | `--help` не поднимает сервер | процесс завершается |

## 3. Сервер: HTTP (HTTP)

| ID | Проверка | Ожидание |
|----|----------|----------|
| HTTP-1 | `GET /health` | `{ok, read_only, auth_required}` |
| HTTP-2 | Без токена | 401 |
| HTTP-3 | Неверный токен | 401 |
| HTTP-4 | `GET /mcp` | 405 |
| HTTP-5 | `DELETE /mcp` | 405 |
| HTTP-6 | Инициализация клиента | проходит |
| HTTP-7 | Вторая сессия | не ломает первую |
| HTTP-8 | Старт без токена | отказ, если нет `--allow-no-auth` |
| HTTP-9 | Запись 401 в аудит | есть событие `unauthorized` |

## 4. CLI и конфигурация (CLI)

| ID | Проверка | Ожидание |
|----|----------|----------|
| CLI-1 | Флаг важнее env | `--row-limit` побеждает `ROW_LIMIT` |
| CLI-2 | `--url postgres://…` | подключается, лог показывает роль/host/базу |
| CLI-3 | Неизвестный флаг | внятная ошибка, код ≠ 0 |
| CLI-4 | `--tables a,b` | доступны только перечисленные |
| CLI-5 | `--allow-write` | запись разрешена только с флагом |
| CLI-6 | `--read-only` при `READ_ONLY=0` | read-only побеждает |
| CLI-7 | `--allow-no-auth` | HTTP поднимается без токена (понимая риск) |
| CLI-8 | Нет подключения к БД | сообщение о причине, не молчание |
| CLI-9 | SUPERUSER | предупреждение о `pg_shadow` |

## 5. Роль БД (DB)

| ID | Проверка | Ожидание |
|----|----------|----------|
| DB-1 | `01_create_mcp_ro.sql` | роль создаётся без SUPERUSER |
| DB-2 | `02_check_mcp_ro.sql` | 6 × OK |
| DB-3 | `default_transaction_read_only` | `on` |
| DB-4 | Права | только `SELECT`, нет `CREATE`/`DELETE` |

## 6. Docker-демо (DK)

| ID | Проверка | Ожидание |
|----|----------|----------|
| DK-1 | `docker compose up --build` | db healthy, mcp поднялся |
| DK-2 | `GET /health` | `{ok:true, read_only:true, auth_required:true}` |
| DK-3 | Запрос по данным | `select` возвращает строки |
| DK-4 | `insert` | отклонён |
| DK-5 | Лог старта | `DB role: mcp_ro@db:5432/demodb` |
| DK-6 | `docker compose stop` | контейнеры без потери данных |

## 7. CI (CI)

| ID | Проверка | Ожидание |
|----|----------|----------|
| CI-1 | Workflow на push | зелёный |
| CI-2 | Postgres-сервис | поднимается, роль `mcp_ro` |
| CI-3 | Тесты | read-only + stdio + CLI + HTTP |
| CI-4 | `npm pack --dry-run` | проходит |

## 8. Сайт: страница `ai-mcp` (WEB)

| ID | Проверка | Ожидание |
|----|----------|----------|
| WEB-1 | RU/EN/UA совпадают | `check.py` — OK |
| WEB-2 | HTML валиден по тегам | `wc.py` — OK |
| WEB-3 | Заголовок и лид | «Собственный MCP-сервер», 10 инструментов, HTTP, Bearer |
| WEB-4 | Метрики | 10 / stdio+HTTP / 9002 / Bearer |
| WEB-5 | Таблица инструментов | 10 строк, совпадает с сервером |
| WEB-6 | Ресурсы и промпты | совпадает с кодом (колонки, 5 примеров, `detail=full` → 10) |
| WEB-7 | Health-пример | совпадает с реальным ответом |
| WEB-8 | Пример аудита | поля совпадают с логом |
| WEB-9 | Версия на странице | равна версии в npm |
| WEB-10 | Ссылки | репозиторий открывается, внутренние ссылки живые |
| WEB-11 | Хедер и подменю | из `site-chrome.js`, активный пункт MCP |
| WEB-12 | Вёрстка 1280 и 480 | без горизонтального скролла и наложений |
| WEB-13 | Консоль браузера | без ошибок |
| WEB-14 | Картинки и шрифты | грузятся (нет 404) |
| WEB-15 | Блок «Проверки» | числа совпадают с реальными наборами |
| WEB-16 | Упоминания read-only | только там, где по делу |

---

## Как прогонять

```powershell
# пакет
cd D:\AI\portfolio\projects\mcp-servers\pg-mcp-server
npm test                      # 5 read-only + 7 stdio + 13 CLI + 30 HTTP
$env:PG_WRITE_TEST="1"; npm test   # плюс путь записи

# сайт
cd D:\AI\portfolio\Site
python check.py ai-mcp.html
python wc.py ai-mcp.html ai-mcp-en.html ai-mcp-ua.html
python -m http.server 8099
```

Отчёт по каждому пункту — PASS/FAIL/BLOCK с датой и версией пакета.

---

## Результаты прогона

Дата: 2026-12-11. Пакет: 0.1.4.

| Блок | Итог | Что проверено |
|------|------|----------------|
| PKG | PASS | `npm pack --dry-run`: 8 файлов, версия 0.1.4, README 9.1 kB |
| STD | PASS | `test_stdio.mjs` — 7 проверок, 3 прогона подряд |
| HTTP | PASS | `test_server.mjs` — 30 проверок, 3 прогона подряд |
| CLI | PASS | `test_cli.mjs` — 13 проверок; отдельный матрикс 11/11 |
| ROL | PASS | `test_readonly.mjs` — 5 проверок; без БД exit code 2 |
| WR | PASS | `PG_WRITE_TEST=1` на временной базе `pg_mcp_test` — 28 проверок |
| DB | PASS | `01_create_mcp_ro.sql` идемпотентен; `02_check_mcp_ro.sql` — 6/6 OK (SELECT, CREATE TABLE, INSERT, pg_shadow, pg_read_file, rolsuper) |
| CI | BLOCK | workflow дополнен stdio и CLI, но прогон на GitHub ещё не смотрели |
| DK | BLOCK | Docker Desktop не запущен |
| WEB | PASS | `check.py` RU/EN/UA — OK, `wc.py` — OK; 1280 и 480 px без горизонтального скролла; 46 внутренних ссылок — 200; битых картинок нет; один h1; в консоли только `mailto` от проверочного fetch |
| WEB-9 | ждёт публикации | на странице 0.1.4, в реестре пока 0.1.3 |

Найденные и исправленные дефекты этого прогона:

1. Неизвестный флаг (`--nope`) молча игнорировался — сервер стартовал. Теперь `FATAL`, exit code 2.
2. `--tables` ограничивал только `select`: `describe_table`, `list_tables`, ресурсы таблиц, промпты и write-инструменты открывали любую таблицу. Теперь allowlist применяется везде.

Осталось: прогон CI на GitHub, Docker-демо, публикация 0.1.4.
