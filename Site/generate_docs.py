# -*- coding: utf-8 -*-
"""
Generate interactive docs with EXACT authentic bug reports from user files.
No made-up business risks, root causes, solution sub-tabs or fake navigation.
Pure QA Document presentation:
- Title
- Severity / Priority / Status / Environment
- Description / Problem
- Steps to Reproduce
- Actual Result
- Expected Result
- Evidence / Screenshots / Attachments
"""
import os
import re
import json
import html

base_dir = os.path.dirname(os.path.abspath(__file__))

from case_translations import QASE_CASES_RU, QASE_CASES_UA
from case_content import CASE_CONTENT

QASE_CASES_EN = [
    {
        'id': 'ryo-80',
        'code': 'RYO-80',
        'project': "POS-F01 — Blotter",
        'title': "[POS-F01][POS-TC-001] Blotter tabs Open/Closed/All switch the visible row set",
        'description': "Module: POS\nFeature: POS-F01\nRisk: MEDIUM\nBusiness Criticality: MEDIUM\nAutomation Status: manual candidate\nSpec source: docs/product/3.3-positions.md + docs/product/3.9-position-card-orders.md\nTest Cycles: SMOKE,REGRESSION",
        'preconditions': "QA account signed in at https://dev.app-ryochan.com (dev build, Paper mode). Never approve real-funds actions.",
        'steps': [
            {'action': "Open the positions blotter", 'expected_result': "Continue only when the application accepts the action."},
            {'action': "Switch through Open, Closed and All tabs", 'expected_result': "Each tab shows only its row set; counts agree with the rows displayed."},
        ]
    },
    {
        'id': 'ryo-85',
        'code': 'RYO-85',
        'project': "POS-F02 — Open Flow",
        'title': "[POS-F02][POS-TC-006] Approving preview opens the position with confirmation strip",
        'description': "Module: POS\nFeature: POS-F02\nRisk: HIGH\nBusiness Criticality: HIGH\nAutomation Status: manual candidate\nSpec source: docs/product/3.3-positions.md + docs/product/3.9-position-card-orders.md\nTest Cycles: SMOKE,CRITICAL,REGRESSION",
        'preconditions': "QA account signed in at https://dev.app-ryochan.com (dev build, Paper mode). Never approve real-funds actions.",
        'steps': [
            {'action': "Approve the position preview in Paper mode", 'expected_result': "Continue only when the application accepts the action."},
            {'action': "Observe chat and blotter", 'expected_result': "A green \"Position opened\" strip appears in chat and the position row appears in the blotter Open tab."},
        ]
    },
    {
        'id': 'ryo-403',
        'code': 'RYO-403',
        'project': "POS-F02 — Open Flow",
        'title': "[POS-F02][POS-TC-020] Open a position on Base in Live via the chat flow",
        'description': "Module: POS\nFeature: POS-F02\nRisk: HIGH\nBusiness Criticality: HIGH\nTest Cycles: CRITICAL,REGRESSION\nAutomation Status: manual candidate\nSpec source: docs/product (positions open flow)\n\nVerify that a Live position on Base opens on-chain through the chat preview flow and appears in the Live blotter with entry/mark/SL/TP matching the approved card.",
        'preconditions': "QA account signed in at https://dev.app-ryochan.com (dev build, Live mode in the chat UI). The wallet holds a small Base balance (native for gas + collateral asset) - top up before the run if empty. Approve only inside the position preview card. Do not use personal or production accounts.",
        'steps': [
            {'action': "In Live mode send: open long ETH $5 on Base, default levels", 'expected_result': "Preview card renders scoped to Base with ENTRY/STOP/TP ladder, size and the Live mode pill"},
            {'action': "If the card shows Preview expired, click Get fresh quote, then Approve & open", 'expected_result': "Position opened confirmation strip appears with the Base transaction hash"},
            {'action': "Open /app/positions (Live) and verify the hash in the Base explorer", 'expected_result': "Row ETH/LONG/Base/LIVE is present with entry/mark/SL/TP matching the approved card; on-chain state matches the receipt"},
        ]
    },
    {
        'id': 'ryo-405',
        'code': 'RYO-405',
        'project': "POS-F02 — Open Flow",
        'title': "[POS-F02][POS-TC-022] Open a position on BNB Chain in Live via the chat flow",
        'description': "Module: POS\nFeature: POS-F02\nRisk: HIGH\nBusiness Criticality: HIGH\nTest Cycles: CRITICAL,REGRESSION\nAutomation Status: manual candidate\nSpec source: docs/product (positions open flow)\n\nVerify that a Live position on BNB Chain opens on-chain through the chat preview flow and appears in the Live blotter with entry/mark/SL/TP matching the approved card.",
        'preconditions': "QA account signed in at https://dev.app-ryochan.com (dev build, Live mode in the chat UI). The wallet holds a small BNB Chain balance (native for gas + collateral asset) - top up before the run if empty. Approve only inside the position preview card. Do not use personal or production accounts.",
        'steps': [
            {'action': "In Live mode send: open long BNB $5 on BNB Chain, default levels", 'expected_result': "Preview card renders scoped to BNB Chain with ENTRY/STOP/TP ladder, size and the Live mode pill"},
            {'action': "If the card shows Preview expired, click Get fresh quote, then Approve & open", 'expected_result': "Position opened confirmation strip appears with the BNB Chain transaction hash"},
            {'action': "Open /app/positions (Live) and verify the hash in the BNB Chain explorer", 'expected_result': "Row BNB/LONG/BNB Chain/LIVE is present with entry/mark/SL/TP matching the approved card; on-chain state matches the receipt"},
        ]
    },
    {
        'id': 'ryo-381',
        'code': 'RYO-381',
        'project': "SWP-F02 — Execution Safety",
        'title': "[SWP-F02][SWP-TC-017] Wallet queue serializes approvals; a second concurrent action expires cleanly without deadlocking",
        'description': "Module: SWP\nFeature: SWP-F02\nRisk: HIGH\nBusiness Criticality: HIGH\nTest Cycles: SMOKE,REGRESSION\nAutomation Status: manual candidate\nSpec source: docs/product/3.4-wallet-transfers.md (swap sections)\nRegression hook: RYO-286 [WAL-38] the wallet rejected all new swaps with WALLET_EXECUTION_BUSY while nothing was pending - busy must mean something is genuinely in flight.\nMoney-safety: approval required - approve only small planned amounts; fund two swappable legs in advance (e.g. USDT on BSC). Actualized 2026-10-22 (dev, Live).",
        'preconditions': "QA account signed in at https://dev.app-ryochan.com (dev build, Live mode in the chat UI). Approve only inside the swap card. Do not use personal or production accounts.",
        'steps': [
            {'action': "Send a first swap request, approve it, and immediately send a second independent swap and approve its card while the first is still executing", 'expected_result': "The second action is either queued or expires cleanly with a readable message (approval window elapsed / wallet busy); no crash, no silent drop, no dead card"},
            {'action': "After the first swap settles, send a fresh swap request and approve it", 'expected_result': "The new request is accepted normally - the queue has cleared"},
            {'action': "If any new approval is rejected with WALLET_EXECUTION_BUSY while the wallet page and task log show nothing pending", 'expected_result': "That state is a defect: record the trace id, task-log state and attempt time before reporting"},
        ]
    },
    {
        'id': 'ryo-168',
        'code': 'RYO-168',
        'project': "WAL-F02 — Deposit & Display",
        'title': "[WAL-F02][WAL-TC-010] Deposit address is identical across all supported networks (single address covers every chain)",
        'description': "Module: WAL\nFeature: WAL-F02\nRisk: CRITICAL\nBusiness Criticality: CRITICAL\nTest Cycles: SMOKE,REGRESSION\nAutomation Status: manual candidate\nSpec source: docs/product/3.4-wallet-transfers.md (wallet sections)",
        'preconditions': "QA account signed in at https://dev.app-ryochan.com (dev build, Live tab on the Wallet page). Do not use personal or production accounts.",
        'steps': [
            {'action': "Open the deposit flow and note the address shown for the first supported network", 'expected_result': "The screen opens"},
            {'action': "Repeat for each other supported network named in the deposit modal", 'expected_result': "The deposit address is identical on every network; no per-chain addresses appear."},
            {'action': "Cross-check against the profile agent wallet card", 'expected_result': "The same address is shown everywhere."},
        ]
    },
    {
        'id': 'ryo-99',
        'code': 'RYO-99',
        'project': "WAL-F02 — Deposit & Display",
        'title': "[WAL-F02][WAL-TC-007] Swap from an empty wallet is refused fund-first",
        'description': "Module: WAL\nFeature: WAL-F02\nRisk: HIGH\nBusiness Criticality: HIGH\nAutomation Status: manual candidate\nSpec source: docs/product/3.4-wallet-transfers.md (wallet sections)\nTest Cycles: CRITICAL,REGRESSION",
        'preconditions': "QA account (dedicated EMPTY account, zero balances) signed in at https://dev.app-ryochan.com (dev build, Live tab). Requires working price feed. Do not use personal or production accounts.",
        'steps': [
            {'action': "Request a swap while the relevant balance is zero", 'expected_result': "The swap request is submitted"},
            {'action': "Observe the refusal", 'expected_result': "The swap is refused with guidance to fund the wallet first; no quote-to-execution path starts."},
        ]
    },
    {
        'id': 'ryo-264',
        'code': 'RYO-264',
        'project': "MCP-F07 — Protocol, auth & limits",
        'title': "[MCP-F07][MCP-TC-011] initialize and tools/list expose exactly the 6 documented tools",
        'description': "Module: MCP\nFeature: MCP-F07\nRisk: 2\nBusiness Criticality: 2\nTest Cycles: 1,3\nAutomation Status: ready (API/Playwright)\nSpec source: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-011\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts",
        'preconditions': "MCP API key (Bearer ryo_mcp_... scoped to tools:read) and access to the endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; call initialize with protocolVersion 2024-11-05 first). Invoke tools via tools/call.",
        'steps': [
            {'action': "Call initialize with protocolVersion 2024-11-05", 'expected_result': "the server responds with its capabilities and protocol version"},
            {'action': "Call tools/list", 'expected_result': "exactly 6 tools are listed: market_overview, scan_market, analyze_token, deep_analysis, compare_tokens, monitor_market_sentiment_shift, each with its input schema"},
        ]
    },
    {
        'id': 'ryo-265',
        'code': 'RYO-265',
        'project': "MCP-F07 — Protocol, auth & limits",
        'title': "[MCP-F07][MCP-TC-012] unknown tool and tool failures return proper errors",
        'description': "Module: MCP\nFeature: MCP-F07\nRisk: 2\nBusiness Criticality: 2\nTest Cycles: 3\nAutomation Status: ready (API/Playwright)\nSpec source: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-012\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts",
        'preconditions': "MCP API key (Bearer ryo_mcp_... scoped to tools:read) and access to the endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; call initialize with protocolVersion 2024-11-05 first). Invoke tools via tools/call.",
        'steps': [
            {'action': "Call tools/call with an unknown tool name", 'expected_result': "JSON-RPC error code -32602 (invalid params) is returned"},
            {'action': "Force a tool failure (upstream error)", 'expected_result': "the response carries isError: true together with a trace_id for support; no partial success is claimed"},
        ]
    },
    {
        'id': 'ryo-267',
        'code': 'RYO-267',
        'project': "MCP-F07 — Protocol, auth & limits",
        'title': "[MCP-F07][MCP-TC-014] auth rejects requests without a valid bearer key",
        'description': "Module: MCP\nFeature: MCP-F07\nRisk: 2\nBusiness Criticality: 2\nTest Cycles: 3\nAutomation Status: ready (API/Playwright)\nSpec source: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-014\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts",
        'preconditions': "MCP API key (Bearer ryo_mcp_... scoped to tools:read) and access to the endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; call initialize with protocolVersion 2024-11-05 first). Invoke tools via tools/call.",
        'steps': [
            {'action': "Call the endpoint with no Authorization header", 'expected_result': "the request is rejected (401 unauthorized)"},
            {'action': "Call with a malformed/expired key or one lacking the tools:read scope", 'expected_result': "the request is rejected and no tool data is returned"},
        ]
    },
]


QASE_CASE_PRIORITY = {
    80: 2, 85: 2, 403: 2, 405: 2, 381: 2,
    168: 1, 99: 2, 264: 0, 265: 0, 267: 0,
}

PRIORITY_LABELS = {
    'en': {0: 'Not set', 1: 'High', 2: 'Medium', 3: 'Low'},
    'ru': {0: 'Не задан', 1: 'Высокий', 2: 'Средний', 3: 'Низкий'},
    'ua': {0: 'Не задано', 1: 'Високий', 2: 'Середній', 3: 'Низький'},
}


def localized_cases(lang):
    tr = None if lang == 'en' else (QASE_CASES_RU if lang == 'ru' else QASE_CASES_UA)
    result = []
    for c in QASE_CASES_EN:
        item = dict(c)
        num = int(c['id'].split('-')[1])
        if tr:
            item.update(tr[num])
        item.update(CASE_CONTENT[lang].get(num, {}))
        item['priority'] = PRIORITY_LABELS[lang][QASE_CASE_PRIORITY[num]]
        # Qase project environment DEV: dev.app-ryochan.com in every precondition
        item['env'] = 'DEV'
        result.append(item)
    return result


# 1. Bug Reports extracted from user's RYO DOCs and Lunu PDFs
DOCS_DATA = {
    'ru': {
        'html_lang': 'ru',
        'doc_title': 'Александр Сиротенко — QA Документация & Баг-репорты',
        'nav_brand_name': 'Александр Сиротенко',
        'nav_brand_role': 'Lead QA & AI Автоматизация',
        'nav_home': 'Главная',
        'nav_portfolio': 'Портфолио',
        'nav_resume': 'Резюме',
        'nav_docs': 'Документация',
        'nav_ai': 'AI',
        'link_home': 'index.html',
        'link_portfolio': 'portfolio.html',
        'link_resume': 'resume.html',
        'link_docs': 'docs.html',
        'link_ai': 'ai.html',
        
        'hero_badge': 'Производственная QA Документация',
        'hero_title': 'Баг-репорты & QA Артефакты',
        'hero_desc': 'Дефекты из продакшена и dev-окружений Web3, FinTech и крипто-процессинга. Шаги воспроизведения, окружение, логи и фактические результаты.',
        
        'tab_bugs': 'Баг-репорты',
        'tab_cases': 'Тест-кейсы',
        'tab_plans': 'Тест-планы',
        
        'lbl_severity': 'Серьёзность',
        'lbl_priority': 'Приоритет',
        'lbl_status': 'Статус',
        'lbl_env': 'Окружение',
        'lbl_description': 'Описание проблемы',
        'lbl_steps': 'Шаги воспроизведения',
        'lbl_actual': 'Фактический результат',
        'lbl_expected': 'Ожидаемый результат',
        'lbl_preconditions': 'Предусловия',
        'lbl_case_description': 'Описание',
        'lbl_case_steps': 'Шаги',
        'lbl_case_step': 'Шаг',
        'lbl_step_expected': 'Ожидаемый результат',
        'lbl_evidence': 'Вложения & Подтверждения',
        'lbl_copy_id': 'Копировать ID',
        'lbl_copied': 'Скопировано в буфер!',
        'footer_rights': 'Все права защищены.',
        
        'bugs': [
            {
                'id': 'bug-ryo-286',
                'code': 'RYO-286',
                'project': 'RYO Digital • Web3 Wallet',
                'title': '[WAL-38] Кошелёк отклоняет все новые свопы с WALLET_EXECUTION_BUSY, хотя ничего не выполняется',
                'severity': 'Высокий',
                'priority': 'Высокий',
                'status': 'Backlog',
                'env': 'dev / wallet / swaps (BSC)',
                'badge_cls': 'badge-high',
                'description': 'Каждое «Approve & swap» отклоняется бэкендом с HTTP 409 WALLET_EXECUTION_BUSY: «Another transaction from this wallet is still processing. Wait for its confirmation.» — хотя на самом деле ничего не выполняется. Кошелёк больше не может выполнить ни одну транзакцию, пока блокировка не будет снята.',
                'steps': [
                    'На Dev открыть чат агента в режиме Live с кошельком, где есть исполняемый баланс (USDT на BSC).',
                    'Попросить агента обменять 0.8 USDT на BNB в BSC и дождаться карточки котировки свопа.',
                    'Нажать Approve & swap на карточке.',
                    'Повторить своп с новой котировкой несколько раз.'
                ],
                'actual': 'Каждое одобрение возвращает HTTP 409 WALLET_EXECUTION_BUSY (примеры trace id: 5b376cd3b5f64bd6afb347e62afcff4f, a0a6c3120f4745e98742cbb091d98e18). На самом деле ничего не выполняется: GET /api/wallet/job/active возвращает {"job":null}, и в кошельке нет ожидающей on-chain транзакции (eth_getTransactionCount pending == latest == 3 на блоке 125077947). Неудачные попытки пишутся в Task Log как «expired» с вводящей в заблуждение причиной «Approval window elapsed before execution» и tx_hash null. 3 из 3 попыток провалились одинаково.',
                'expected': 'Пока транзакция реально не выполняется в сети или в очереди задач, новые одобрения свопов должны проходить проверку и отправляться на исполнение без ложных 409 WALLET_EXECUTION_BUSY. Застарелая или незавершённая задача не должна навсегда блокировать кошелёк: проверка должна сверяться с on-chain состоянием — нет ожидающей транзакции, значит кошелёк не занят.',
                'image': 'assets/images/ryo-286.png',
                'image_caption': 'RYO-286: состояние чата после ошибки 409 Conflict'
            },
            {
                'id': 'bug-ryo-359',
                'code': 'RYO-359',
                'project': 'RYO Digital • Chat Backend',
                'title': '[Security][CHT] Отсутствует проверка владельца — можно отправлять сообщения в чужую беседу',
                'severity': 'Критический',
                'priority': 'Высокий',
                'status': 'Готово к релизу',
                'env': 'dev / chat (API)',
                'badge_cls': 'badge-crit',
                'description': 'Аутентифицированный пользователь, знающий ID беседы другого пользователя, может отправить в неё сообщение. История чужой беседы попадает в контекст ассистента, а новые сообщения пользователя/ассистента и телеметрия навыков сохраняются в беседе жертвы. Штатное чтение той же беседы корректно возвращает 404, то есть проверка владельца отсутствует именно на пути записи.',
                'steps': [
                    'Использовать двух тестовых пользователей, A и B. Создать беседу, принадлежащую A, с уникальным приватным сообщением.',
                    'От имени B запросить беседу A через существующий путь чтения — возвращается 404.',
                    'От имени B отправить POST /chat/message с conversation_id беседы A и нейтральным сообщением.',
                    'Наблюдать успешный потоковый ответ, приватную историю A во входе модели и новые сообщения/телеметрию, записанные в беседу A.'
                ],
                'actual': 'Путь записи принимает чужой conversation_id; сообщение обрабатывается и сохраняется в беседе жертвы. Путь чтения ту же беседу отклоняет. Подтверждённый impact — нарушение конфиденциальности и целостности беседы.',
                'expected': 'Владение переданным conversation_id должно проверяться до чтения истории, сохранения сообщений, обновления беседы и вызова модели. Чужая или недоступная беседа должна возвращать 404 и не создавать новую беседу, не менять историю, активность и телеметрию владельца; все точки входа, включая голосовой путь, должны соблюдать ту же границу.'
            },
            {
                'id': 'bug-ryo-139',
                'code': 'RYO-139',
                'project': 'RYO Digital • Positions Trading',
                'title': '[POS-41] Открытие LIVE-позиции на ETH (Base) падает с 503 UPSTREAM_UNAVAILABLE «Wallet operations are temporarily unavailable»',
                'severity': 'Критический',
                'priority': 'Высокий',
                'status': 'Готово к релизу',
                'env': 'prod / dev / live positions / ETH (Base)',
                'badge_cls': 'badge-crit',
                'description': 'При одобрении LIVE-позиции ETH на Base POST /api/trade/open возвращает 503 UPSTREAM_UNAVAILABLE с сообщением «Wallet operations are temporarily unavailable. Please contact support.». Позиция не создаётся, ошибка отображается прямо на карточке. Аналогичный 503 наблюдался при одобрении другой LIVE-карточки (APEPE, Polygon) в той же сессии.',
                'steps': [
                    'Войти в app.ryochan.com в Live-режиме.',
                    'В чате запросить: open a live position: buy ETH on the Base chain with 2 USDT, stop-loss -1%, take-profit +0.1%.',
                    'Нажать Approve & open на карточке «Buy ETH $2.00».',
                    'Наблюдать ошибку после одобрения.'
                ],
                'actual': 'POST /api/trade/open возвращает 503 UPSTREAM_UNAVAILABLE (trace_id fde8417352f549f3b67dac0bc8248626) для ETH/Base с amount_usd=2; позиция не открывается. Повторная проверка на dev 17 ноября 2026: воспроизвести исторический 503 не удалось — сначала был запрошен funding Polygon→Base, затем новая карточка была одобрена: Taking Entry… → entry hash 0x2ec955b5… → Buy confirmed / Opening position… → Position opened. Одна позиция, SL/TP активны, после перезагрузки без дублей.',
                'expected': 'После одобрения LIVE-позиция должна открываться при достаточном балансе ($2.70 было достаточно для ордера $2.00). Исторический 503 не должен блокировать открытие; после перезагрузки результат должен сохраняться без повторной отправки.',
                'image': 'assets/images/ryo_139.png',
                'image_caption': 'RYO-139: карточка LIVE-позиции с ошибкой 503 UPSTREAM_UNAVAILABLE'
            },
            {
                'id': 'bug-ryo-141',
                'code': 'RYO-141',
                'project': 'RYO Digital • Positions Trading',
                'title': '[POS-42] current_price открытых позиций никогда не обновляется — TP/SL не могут сработать',
                'severity': 'Высокий',
                'priority': 'Высокий',
                'status': 'Готово к релизу',
                'env': 'prod / dev / positions / market data',
                'badge_cls': 'badge-high',
                'description': 'На странице Positions открытые позиции показывают ENTRY == MARK, а UNREAL. PNL — 0.00 / 0.00%. API /api/positions?status=open возвращает current_price, равный entry_price, для всех позиций. Реальный PnL не рассчитывается, поэтому take-profit и stop-loss никогда не срабатывают, а еженедельные квесты Green Week и Sharpshooter Week невозможны.',
                'steps': [
                    'Открыть страницу Positions с открытыми позициями (например, 23 позиции ETH/BNB на тестовом аккаунте).',
                    'Сравнить колонки ENTRY и MARK или проверить current_price через GET /api/positions?status=open.',
                    'Обновить страницу и подождать 20–60 секунд, затем повторно проверить current_price.',
                    'Сравнить MARK с реальной рыночной ценой актива.'
                ],
                'actual': 'current_price остаётся равным entry_price для всех 23/23 открытых позиций (два снимка API с интервалом 20–30 секунд не показали изменений). Закрытые позиции тоже имеют current_price = entry_price и pnl_usd = 0. Повторная проверка на dev 9 октября 2026: для стандартных позиций исправлено — ETH/BSC MARK изменился 2496.334 → 2496.020 за 150 с, price_stale=false, unrealized_pnl пересчитан; закрытые строки содержат exit_price, pnl_usd и причины sl_hit / tp_hit / limit. POL на Polygon на dev не проверялся — на тестовых аккаунтах такой позиции нет.',
                'expected': 'current_price-open позиций должен регулярно обновляться из рыночного фида. Реализованный и нереализованный PnL должны соответствовать реальной цене, а TP/SL должны срабатывать при её пересечении.',
                'image': 'assets/images/ryo_141.png',
                'image_caption': 'RYO-141: таблица позиций — ENTRY == MARK, PnL 0.00'
            },
            {
                'id': 'bug-ryo-282',
                'code': 'RYO-282',
                'project': 'RYO Digital • Market Data / Positions',
                'title': '[MKT-49] Ценовые данные периодически недоступны: открытые позиции показывают «Price unavailable + last known», новые позиции не открываются',
                'severity': 'Высокий',
                'priority': 'Наивысший',
                'status': 'Готово к релизу',
                'env': 'dev / market data / positions (BSC, Base, Ethereum, Polygon)',
                'badge_cls': 'badge-high',
                'description': 'Ценовой фид периодически недоступен: в открытых позициях POL на Polygon колонка MARK показывает «Price unavailable + last known», а UNREAL. PNL — прочерк. API /api/positions возвращает price_stale=true для всех открытых позиций, а для POL current_price равен entry_price. Построение торгового плана (build_trade_setup) падает с «live pricing wasn\'t available», поэтому позиция из чата не открывается: POST /api/trade/open возвращает 202 pending, но одобрение не завершается и новой позиции нет.',
                'steps': [
                    'На dev войти под аккаунтом с открытыми позициями и открыть /app/positions.',
                    'Проверить колонки MARK и UNREAL. PNL, например для позиций POL LONG на Polygon.',
                    'В чате запросить открытие позиции: open long bnb bsc 2 USD, TP +2%, SL -1%, одобрить карточку и наблюдать /api/trade/open.',
                    'Загрузить /api/positions?status=open и проверить current_price, price_stale и unrealized_pnl_usd.'
                ],
                'actual': 'Открытые позиции POL показывают MARK «Price unavailable + last known» и прочерк вместо PnL; /api/positions возвращает price_stale=true для всех позиций, для POL current_price=entry_price и unrealized_pnl_usd=null. build_trade_setup повторно падает с «live pricing wasn\'t available» (BNB/BSC — 12:43, 12:46, 12:49, 12:50, 29.09.2026). POST /api/trade/open возвращает 202 с state pending, но /api/trade/open/approvals/{id} остаётся pending, /api/wallet/job/active возвращает null и новая позиция не появляется. Повторная проверка на dev 20 октября 2026: исторический сбой не воспроизвёлся — исправления свежести котировки BNB и POL identity уже в develop; LIVE-позиция BNB/BSC $2 открылась (28526bf0…, tx 0xca7598bd…), price_stale=false, PnL обновляется.',
                'expected': 'Открытые позиции должны показывать актуальную живую цену и unrealized PnL вместо «Price unavailable / last known / прочерк». Ценовой фид должен отдавать свежие цены для всех сетей (BSC, Base, Ethereum, Polygon), чтобы build_trade_setup не падал. Одобренная позиция должна открываться: после HTTP 202 одобрение завершается, job выполняется и в /api/positions появляется новая запись.',
                'image': 'assets/images/ryo-282.png',
                'image_caption': 'RYO-282: таблица открытых позиций — MARK «Price unavailable + last known», UNREAL. PNL — прочерк'
            },
            {
                'id': 'bug-ryo-366',
                'code': 'RYO-366',
                'project': 'RYO Digital • Chat / Pending Wallet Actions',
                'title': '[INF-51] Отмена зависшего pending-действия возвращает 404, а диалог прыгает',
                'severity': 'Средний',
                'priority': 'Средний',
                'status': 'Backlog',
                'env': 'dev / chat / pending wallet actions (Ethereum)',
                'badge_cls': 'badge-high',
                'description': 'В панели Pending wallet actions зависшее действие (Ethereum · Position sell) нельзя ни отменить, ни корректно закрыть. Каждый клик проверки отмены отправляет GET /api/executions/exit:{id}/cancellation, получает 404 «This transaction could not be found», после чего диалог показывает общее «Something went wrong. Please try again.» и прыгает по экрану. Пока действие висит, агент блокирует новые операции в этой сети.',
                'steps': [
                    'На dev открыть чат под Live-аккаунтом, у которого в Pending wallet actions висит действие (например, Ethereum · Position sell).',
                    'Открыть панель Pending wallet actions.',
                    'Нажать Review pending attempt на зависшем действии.',
                    'Дождаться детального вида и повторить проверку отмены (Check cancellation again) несколько раз.'
                ],
                'actual': 'Каждая попытка отправляет GET /api/executions/exit:3dd98193-c89c-4005-a12c-3d549e4a1362/cancellation и получает 404 с телом {"message":"This transaction could not be found.","trace_id":"b53e4c735c944aafa9939de5b051b3a5"} (в Jam — 3 запроса 404 и 19 console-ошибок ApiError). В UI видно только «Something went wrong. Please try again.», а диалог смещается при отрисовке ошибки. Отменить действие нельзя, поэтому сеть остаётся заблокированной для новых операций: агент отказывает со ссылкой на pending action.',
                'expected': 'Проверка pending-действия должна либо разрешать зависшее exit и предлагать рабочую отмену, либо явно объяснять, почему отмена невозможна, — без сырого 404 за «Something went wrong». Диалог должен сохранять позицию и размер при отрисовке ошибки. После успешной отмены pending-действие исчезает, а новые операции в сети снова разрешены.',
                'video': 'assets/videos/ryo-366.mp4',
                'video_poster': 'assets/images/ryo-366.png',
                'video_caption': 'Исходная запись',
                'video_link': 'https://jam.dev/c/f8c5fbbf-0a8e-4aea-b2c1-9a1da5d4284a',
                'video_link_label': 'Открыть в Jam'
            },
            {
                'id': 'bug-lunu-01',
                'code': 'BUG-LUNU-01',
                'project': 'Lunu.io • Invoicing Gateway',
                'title': 'payment-invoices: Инвойс ожидает полный таймаут (5-10 ч) при отсутствии депозита',
                'severity': 'Критический',
                'priority': 'Высокий',
                'status': 'Open',
                'env': 'prod / payment-invoices',
                'badge_cls': 'badge-crit',
                'description': 'Когда крипто-инвойс переходит в состояние AwaitingCryptoDeposit, но транзакция в блокчейне так и не появляется, инвойс ждёт полного таймаута expires_at (5-10+ часов в зависимости от сети). Окно обнаружения депозита (payment_timeout + confirmation_timeout, по умолчанию 15 минут) не завершает инвойс досрочно, хотя в течение этого окна платёж ещё можно отменить. Виджет всё это время показывает «Ожидание оплаты», хотя клиент просто не отправил криптовалюту. На реальном инвойсе 019df8b5-c956-78f2-abe7-e4f2c6234e4e (Order 019df89c-74c0-7953-a02d-7839ee3eeee7, 05.05.2026) окно составило 5 ч 15 мин: создан 15:15 UTC, expires_at 20:30 UTC, депозита не было.',
                'steps': [
                    'Создать крипто-инвойс и перейти в платежный виджет Lunu Pay.',
                    'Зафиксировать переход в состояние AwaitingCryptoDeposit.',
                    'Не отправлять депозит и дождаться истечения стандартного окна обнаружения депозита (15 минут).',
                    'Наблюдать, что инвойс не отменяется досрочно и продолжает ожидание до expires_at.'
                ],
                'actual': 'Инвойс не завершается по истечении 15-минутного окна обнаружения и ждёт до expires_at (5-10+ часов). Воркер Step_02 каждые ~2 минуты опрашивает oracle-pool и каждый раз получает "Transaction still not found". Виджет бесконечно остаётся в статусе «Ожидание оплаты», хотя транзакции нет и платёж можно было отменить. В примере с invoice 019df8b5-c956-78f2-abe7-e4f2c6234e4e ожидание длилось с 15:15 до 20:30 UTC без единого депозита.',
                'expected': 'Двухуровневая модель таймаутов: 1) окно обнаружения депозита (payment_timeout + confirmation_timeout, по умолчанию 15 минут) — если oracle-pool не нашёл транзакцию, инвойс завершается досрочно; в течение окна инвойс остаётся отменяемым, а при найденной транзакции досрочного завершения быть не должно; 2) полный таймаут expires_at применяется только после обнаружения транзакции, когда инвойс ждёт подтверждений и обработки. Подписка на oracle-pool должна сниматься при любом завершении инвойса, а не только при ручной отмене.',
                'image': 'assets/images/lunu-01-blurred.png',
                'image_caption': 'Скриншот инвойса Order 019df89c-74c0-7953-a02d-7839ee3eeee7 (окно ожидания 5ч 15мин)'
            },
            {
                'id': 'bug-lunu-02',
                'code': 'BUG-LUNU-02',
                'project': 'Lunu.io • Ingestion Service',
                'title': 'Polygon RPC: Сбой десериализации DeserError на BlockTransactions из-за EIP-4844',
                'severity': 'Критический',
                'priority': 'Высокий',
                'status': 'Open',
                'env': 'Polygon RPC (Infura, Alchemy, GetBlock)',
                'badge_cls': 'badge-crit',
                'description': 'Внешние RPC-провайдеры Polygon (Infura, Alchemy, GetBlock) периодически возвращают данные блоков, которые не проходят десериализацию в Rust-парсере: DeserError { err: Error("data did not match any variant of untagged enum BlockTransactions") }. Наиболее вероятная причина — blob-транзакции, появившиеся после хардфорка Cancun (EIP-4844), которые не покрыты текущей моделью BlockTransactions. Ошибка проявляется нестабильно и зависит от провайдера и конкретного блока.',
                'steps': [
                    'Подключиться к Polygon RPC через Infura или Alchemy.',
                    'Запросить блок через вызов eth_getBlockByNumber с флагом полных транзакций.',
                    'Попытаться десериализовать BlockTransactions через стандартный парсер.',
                    'Зафиксировать периодическую ошибку DeserError.'
                ],
                'actual': 'Десериализация падает с DeserError, поэтому RPC-бэкенд пропускает затронутые блоки, а входящие транзакции клиентов остаются необработанными. При этом резервный бэкенд Etherscan корректно читает и обрабатывает те же блоки, то есть проблема именно в парсере ответа Polygon RPC, а не в самих транзакциях.',
                'expected': 'Парсер должен корректно десериализовать все типы транзакций блока, включая blob-транзакции EIP-4844 после Cancun, либо при ошибке десериализации автоматически переключаться на резервный бэкенд Etherscan, чтобы ни один блок не терялся и платежи клиентов продолжали обрабатываться.'
            },
            {
                'id': 'bug-lunu-03',
                'code': 'BUG-LUNU-03',
                'project': 'Lunu.io • Processing & Compliance',
                'title': 'C2F: Процессинг не останавливает поиск транзакций при отказе Travel Rule',
                'severity': 'Критический',
                'priority': 'Высокий',
                'status': 'Open',
                'env': 'dev / processing-service / travel-rule',
                'badge_cls': 'badge-crit',
                'description': 'Processing-service продолжает циклический поиск и обработку транзакций даже после того, как модуль Travel Rule вернул decline. По задумке процесс должен останавливаться уже в момент начала комплаенс-проверки: после отказа дальнейшая обработка бессмысленна и создаёт регуляторный риск. Продолжение поиска даёт лишнюю нагрузку и может привести к несогласованным состояниям и ошибкам бизнес-логики.',
                'steps': [
                    'Создать инвойс или транзакцию на сумму свыше комплаенс-лимита.',
                    'Дождаться запуска верификации Travel Rule.',
                    'Сэмулировать ответ сервиса Travel Rule со статусом decline.',
                    'Наблюдать за поведением processing-service.',
                    'Проверить, что поиск транзакции продолжается вопреки отказу.'
                ],
                'actual': 'После ответа Travel Rule со статусом decline processing-service не прерывается и продолжает искать и обрабатывать транзакцию. Возникает лишняя нагрузка на сервисы и сохраняется риск несогласованного состояния инвойса или транзакции при уже отклонённой комплаенс-проверке.',
                'expected': 'Processing-service должен немедленно прекращать поиск и обработку транзакции, как только начинается проверка Travel Rule или получен ответ decline. Дальнейшие шаги обработки не запускаются, что исключает лишнюю нагрузку, несогласованные состояния и регуляторный риск.'
            },
            {
                'id': 'bug-lunu-04',
                'code': 'BUG-LUNU-04',
                'project': 'Lunu.io • Invoicing API',
                'title': 'C2F: GetInvoice возвращает 500 после колбэка от oracle-pool',
                'severity': 'Критический',
                'priority': 'Высокий',
                'status': 'Open',
                'env': 'dev / payment-invoices',
                'badge_cls': 'badge-crit',
                'description': 'После колбэка от oracle-pool (POST /v1/callbacks/oracle-pool, status=1, confirmations=1), подтверждающего депозит, эндпоинт GetInvoice возвращает 500 Internal Server Error вместо валидного объекта инвойса. До колбэка тот же GetInvoice с тем же invoice_id работает нормально, поэтому клиент получает ошибку именно на этапе подтверждения платежа, когда должен видеть актуальный статус.',
                'steps': [
                    'Создать инвойс через PaymentInvoicesService.CreateInvoice (статус pending.awaiting_crypto_deposit).',
                    'Проверить, что GetInvoice успешно возвращает данные инвойса до колбэка.',
                    'Отправить колбэк: POST /v1/callbacks/oracle-pool (status=1, confirmations=1).',
                    'Повторно вызвать GetInvoice с тем же invoice_id.'
                ],
                'actual': 'Повторный вызов GetInvoice после колбэка oracle-pool завершается HTTP 500 Internal Server Error; объект инвойса не возвращается и клиентский экран показывает ошибку вместо подтверждения оплаты. Воспроизведено на invoice_id aea05b95-2e24-4ec8-a4f1-942c3106104b; до колбэка тот же запрос возвращал корректные данные.',
                'expected': 'GetInvoice должен продолжать возвращать валидный объект инвойса с актуальным промежуточным статусом — pending.awaiting_checks, pending.awaiting_exchange или expired — и не падать с 500 после колбэка oracle-pool. Клиент должен видеть текущий статус платежа, а не ошибку сервера.',
                'image': 'assets/images/lunu-04-blurred.png',
                'image_caption': 'Скриншот экрана ошибки 500 на инвойсе aea05b95-2e24-4ec8-a4f1-942c3106104b'
            }
        ],
        
        # Test Cases (clean, practical)
        'cases': localized_cases('ru'),
        
        # Test Plans (clean, practical)
        'plans': [
            {
                'id': 'plan-01',
                'code': 'PLAN-LUNU-01',
                'project': 'Lunu.io • Master Test Plan',
                'title': 'Комплексный тест-план приемочного тестирования интеграции Lunu Crypto Gateway & Web3 POS в кассовые системы',
                'severity': 'Critical',
                'priority': 'Highest',
                'status': 'Active Master Template',
                'env': 'Staging, Hardware POS Pool, Shopify / SAP Sandbox',
                'badge_cls': 'badge-plan',
                'description': 'Сквозная стратегия приемочного тестирования эквайринга криптовалют в международных торговых сетях. Охватывает функциональное тестирование API, нагрузочное тестирование (150 tx/сек), сетевую устойчивость и соответствие стандартам комплаенса.',
                'steps': [
                    'Фаза 1: Функциональное тестирование API & Шлюза (создание инвойсов, фиксация курса, генерация QR, обработка недоплат и переплат).',
                    'Фаза 2: Нагрузочное и стресс-тестирование (симуляция 150 одновременных платежей в секунду через Locust).',
                    'Фаза 3: Тестирование физических POS-терминалов (потеря и восстановление связи LTE/Wi-Fi, печать фискальных чеков).',
                    'Фаза 4: Безопасность и регуляторный комплаенс (валидация HMAC-SHA256 подписей вебхуков, FATF Travel Rule, SumSub AML).'
                ],
                'actual': 'Тест-план утвержден и внедрен в производственный цикл Lunu Solutions GmbH: позволило выявить 14 критических дефектов до релиза и сократить регрессионный цикл.',
                'expected': 'Стандартизированная процедура приемочного тестирования для интеграции шлюза с кассовыми системами мерчантов.'
            }
        ]
    }
}

# Generate EN and UA mirroring the structure
DOCS_DATA['en'] = {
    'html_lang': 'en',
    'doc_title': 'Alexander Syrotenko — QA Documentation & Bug Reports',
    'nav_brand_name': 'Alexander Syrotenko',
    'nav_brand_role': 'Lead QA & AI Automation',
    'nav_home': 'Home',
    'nav_portfolio': 'Portfolio',
    'nav_resume': 'Resume',
    'nav_docs': 'Documentation',
    'nav_ai': 'AI',
    'link_home': 'index-en.html',
    'link_portfolio': 'portfolio-en.html',
    'link_resume': 'resume-en.html',
    'link_docs': 'docs-en.html',
    'link_ai': 'ai-en.html',
    
    'hero_badge': 'Production QA Documentation',
    'hero_title': 'Bug Reports & QA Artifacts',
    'hero_desc': 'Defects from Web3, FinTech, and crypto-processing production and dev environments. Steps to reproduce, environment, logs, and actual results.',
    
    'tab_bugs': 'Bug Reports',
    'tab_cases': 'Test Cases',
    'tab_plans': 'Test Plans',
    
    'lbl_severity': 'Severity',
    'lbl_priority': 'Priority',
    'lbl_status': 'Status',
    'lbl_env': 'Environment',
    'lbl_description': 'Problem Description',
    'lbl_steps': 'Steps to Reproduce',
    'lbl_actual': 'Actual Result',
    'lbl_expected': 'Expected Result',
    'lbl_preconditions': 'Preconditions',
    'lbl_case_description': 'Description',
    'lbl_case_steps': 'Steps',
    'lbl_case_step': 'Step',
    'lbl_step_expected': 'Expected result',
    'lbl_evidence': 'Attachments & Evidence',
    'lbl_copy_id': 'Copy ID',
    'lbl_copied': 'Copied to clipboard!',
    'footer_rights': 'All rights reserved.',
    
    'bugs': [
        {
            'id': 'bug-ryo-286',
            'code': 'RYO-286',
            'project': 'RYO Digital • Web3 Wallet',
            'title': '[WAL-38] Wallet rejects all new swaps with WALLET_EXECUTION_BUSY even when nothing is executing',
            'severity': 'High',
            'priority': 'High',
            'status': 'Backlog',
            'env': 'dev / wallet / swaps (BSC)',
            'badge_cls': 'badge-high',
            'description': 'Every "Approve & swap" is rejected by the backend with HTTP 409 WALLET_EXECUTION_BUSY: "Another transaction from this wallet is still processing. Wait for its confirmation." — when in fact nothing is executing. The wallet can no longer perform any transactions until the lock is cleared.',
            'steps': [
                'On Dev, open the agent chat in Live mode with a wallet that has actionable balance (USDT on BSC).',
                'Ask the agent to swap 0.8 USDT for BNB on BSC and wait for the swap quote card.',
                'Click Approve & swap on the card.',
                'Repeat the swap with a fresh quote several times.'
            ],
            'actual': 'Every approval returns HTTP 409 WALLET_EXECUTION_BUSY (example trace ids: 5b376cd3b5f64bd6afb347e62afcff4f, a0a6c3120f4745e98742cbb091d98e18). In reality nothing is executing: GET /api/wallet/job/active returns {"job":null}, and the wallet has no pending on-chain transaction (eth_getTransactionCount pending == latest == 3 on block 125077947). Failed attempts are written to Task Log as "expired" with misleading reason "Approval window elapsed before execution" and tx_hash null. 3 out of 3 attempts failed identically.',
            'expected': 'Unless a transaction is genuinely in-flight on-chain or queued in the execution worker, new swap approvals should pass validation and submit without false 409 WALLET_EXECUTION_BUSY rejections. A stale or never-finalised job must not permanently block the wallet; the guard should reconcile with on-chain state — no pending transaction means the wallet is not busy.',
            'image': 'assets/images/ryo-286.png',
            'image_caption': 'RYO-286: chat state after 409 Conflict'
        },
        {
            'id': 'bug-ryo-359',
            'code': 'RYO-359',
            'project': 'RYO Digital • Chat Backend',
            'title': '[Security][CHT] Missing ownership check allows posting messages to another user\'s conversation',
            'severity': 'Critical',
            'priority': 'High',
            'status': 'Ready for Release',
            'env': 'dev / chat (API)',
            'badge_cls': 'badge-crit',
            'description': 'An authenticated user who knows or guesses another user\'s conversation ID can post messages to it. The victim\'s conversation history is injected into the assistant prompt, and new user/assistant messages and tool telemetry are persisted to the victim\'s thread. Reading the same conversation correctly returns 404, demonstrating that the ownership check was omitted specifically on the write path.',
            'steps': [
                'Use two test users, A and B. Create a conversation owned by A containing a unique private message.',
                'As user B, attempt to read A\'s conversation via GET /chat/conversations/{id} — observe 404 Not Found.',
                'As user B, send POST /chat/message with conversation_id set to A\'s conversation ID and a neutral message.',
                'Observe successful streaming response, A\'s private history visible in the model prompt, and new messages persisted into A\'s conversation.'
            ],
            'actual': 'The write path accepts another user\'s conversation_id; the message is processed and saved into the victim\'s conversation. The read path rejects the same conversation. Confirmed impact — breach of conversation confidentiality and integrity.',
            'expected': 'Ownership of the provided conversation_id must be verified before loading history, appending messages, updating the conversation, or invoking the model. An unauthorized or inaccessible conversation must return 404 and must not create a replacement conversation or alter the owner\'s history, activity time or skill telemetry. All entry points, including voice, must enforce the same boundary.'
        },
        {
            'id': 'bug-ryo-139',
            'code': 'RYO-139',
            'project': 'RYO Digital • Positions Trading',
            'title': '[POS-41] Opening a LIVE position on ETH (Base) fails with 503 UPSTREAM_UNAVAILABLE "Wallet operations are temporarily unavailable"',
            'severity': 'Critical',
            'priority': 'High',
            'status': 'Ready for Release',
            'env': 'prod / dev / live positions / ETH (Base)',
            'badge_cls': 'badge-crit',
            'description': 'Approving a LIVE ETH/Base position makes POST /api/trade/open return 503 UPSTREAM_UNAVAILABLE with "Wallet operations are temporarily unavailable. Please contact support." No position is opened and the error is displayed directly on the card. The same 503 was observed when approving another LIVE card (APEPE, Polygon) in the same session.',
            'steps': [
                'Log in to app.ryochan.com in Live mode.',
                'Ask in chat: open a live position: buy ETH on the Base chain with 2 USDT, stop-loss -1%, take-profit +0.1%.',
                'Click Approve & open on the "Buy ETH $2.00" card.',
                'Observe the error returned after approval.'
            ],
            'actual': 'POST /api/trade/open returns 503 UPSTREAM_UNAVAILABLE (trace_id fde8417352f549f3b67dac0bc8248626) for ETH/Base with amount_usd=2; no position is created. Retest on dev on 17 November 2026: the historical 503 did not reproduce — a Polygon→Base funding step was requested first, then a fresh card was approved: Taking Entry… → entry hash 0x2ec955b5… → Buy confirmed / Opening position… → Position opened. One position with active SL/TP, no duplicate after reload.',
            'expected': 'After approval the LIVE position must open when the balance is sufficient ($2.70 was enough for the $2.00 order). The historical 503 must not block position opening, and the outcome must persist after reload without resubmission.',
            'image': 'assets/images/ryo_139.png',
            'image_caption': 'RYO-139: LIVE position card with 503 UPSTREAM_UNAVAILABLE error'
        },
        {
            'id': 'bug-ryo-141',
            'code': 'RYO-141',
            'project': 'RYO Digital • Positions Trading',
            'title': '[POS-42] Open positions current_price never updates — TP/SL can never trigger',
            'severity': 'High',
            'priority': 'High',
            'status': 'Ready for Release',
            'env': 'prod / dev / positions / market data',
            'badge_cls': 'badge-high',
            'description': 'On the Positions page open rows show ENTRY == MARK and UNREAL. PNL 0.00 / 0.00%. GET /api/positions?status=open returns current_price equal to entry_price for every position. Realized PnL is never computed, take-profit and stop-loss can never trigger, and the Green Week / Sharpshooter Week quests cannot be completed.',
            'steps': [
                'Open the Positions page with open positions (e.g. 23 ETH/BNB positions on the test account).',
                'Compare the ENTRY and MARK columns, or check current_price via GET /api/positions?status=open.',
                'Refresh the page and wait 20–60 seconds, then re-check current_price.',
                'Compare MARK with the real market price of the asset.'
            ],
            'actual': 'current_price stayed equal to entry_price for all 23/23 open positions (two API snapshots 20–30s apart showed zero change). Closed rows also kept current_price = entry_price and pnl_usd = 0. Retest on dev on 9 October 2026: fixed for standard positions — ETH/BSC MARK moved 2496.334 → 2496.020 over 150s with price_stale=false and unrealized_pnl recalculated; closed rows carry exit_price, pnl_usd and sl_hit / tp_hit / limit reasons. POL on Polygon was not verified on dev because no such position exists on the test accounts.',
            'expected': 'current_price for open positions must be refreshed regularly from the market feed. Realized and unrealized PnL must reflect the real price, and TP/SL must trigger when it crosses their levels.',
            'image': 'assets/images/ryo_141.png',
            'image_caption': 'RYO-141: positions table — ENTRY == MARK, PnL 0.00'
        },
        {
            'id': 'bug-ryo-282',
            'code': 'RYO-282',
            'project': 'RYO Digital • Market Data / Positions',
            'title': '[MKT-49] Price feed intermittently unavailable: open positions show "Price unavailable + last known" and new positions cannot be opened',
            'severity': 'High',
            'priority': 'Highest',
            'status': 'Ready for Release',
            'env': 'dev / market data / positions (BSC, Base, Ethereum, Polygon)',
            'badge_cls': 'badge-high',
            'description': 'The price feed is intermittently unavailable: open POL positions on Polygon show MARK as "Price unavailable + last known" and UNREAL. PNL as a dash. /api/positions returns price_stale=true for every open position, and for POL current_price equals entry_price. build_trade_setup repeatedly fails with "live pricing wasn\'t available", so a position opened from chat never starts: POST /api/trade/open returns 202 pending, but the approval never completes and no new position appears.',
            'steps': [
                'On dev, sign in with an account that has open positions and open /app/positions.',
                'Inspect the MARK and UNREAL. PNL columns, e.g. for POL LONG positions on Polygon.',
                'Ask the chat agent to open a position: open long bnb bsc 2 USD, TP +2%, SL -1%, approve the card and watch /api/trade/open.',
                'Load /api/positions?status=open and check current_price, price_stale and unrealized_pnl_usd for each open position.'
            ],
            'actual': 'Open POL positions show MARK "Price unavailable + last known" and a dash instead of PnL; /api/positions returns price_stale=true for all open positions, with POL current_price=entry_price and unrealized_pnl_usd null. build_trade_setup repeatedly fails with "live pricing wasn\'t available" (BNB/BSC at 12:43, 12:46, 12:49, 12:50 on 2026-09-29). POST /api/trade/open returns 202 with state pending, but /api/trade/open/approvals/{id} stays pending, /api/wallet/job/active returns null and no new position appears. Retested on dev on 20 October 2026: the historical failure did not reproduce — the BNB quote-age fix and POL identity fix are already in develop; a LIVE BNB/BSC $2 position opened (28526bf0…, tx 0xca7598bd…) with price_stale=false and live PnL.',
            'expected': 'Open positions must display a current live mark price and up-to-date unrealized PnL instead of "Price unavailable / last known / dash". The price feed must serve fresh prices for all chains (BSC, Base, Ethereum, Polygon) so build_trade_setup does not fail. An approved position must open: after HTTP 202 the approval completes, the job finishes and a new row appears in /api/positions.',
            'image': 'assets/images/ryo-282.png',
            'image_caption': 'RYO-282: open positions table — MARK "Price unavailable + last known", UNREAL. PNL dash'
        },
        {
            'id': 'bug-ryo-366',
            'code': 'RYO-366',
            'project': 'RYO Digital • Chat / Pending Wallet Actions',
            'title': '[INF-51] Cancelling a stuck pending action returns 404 and the dialog jumps',
            'severity': 'Medium',
            'priority': 'Medium',
            'status': 'Backlog',
            'env': 'dev / chat / pending wallet actions (Ethereum)',
            'badge_cls': 'badge-high',
            'description': 'In the Pending wallet actions panel a stuck action (Ethereum · Position sell) can be neither cancelled nor closed cleanly. Every cancellation check sends GET /api/executions/exit:{id}/cancellation, receives 404 "This transaction could not be found", and the dialog then shows a generic "Something went wrong. Please try again." while jumping on screen. While the action stays pending, the agent blocks new operations on that network.',
            'steps': [
                'On dev open the chat under a Live account that has a stuck item in Pending wallet actions (e.g. Ethereum · Position sell).',
                'Open the Pending wallet actions panel.',
                'Click Review pending attempt on the stuck action.',
                'Wait for the detail view and retry the cancellation check (Check cancellation again) several times.'
            ],
            'actual': 'Each attempt sends GET /api/executions/exit:3dd98193-c89c-4005-a12c-3d549e4a1362/cancellation and receives 404 with body {"message":"This transaction could not be found.","trace_id":"b53e4c735c944aafa9939de5b051b3a5"} (the Jam shows 3 failed 404 requests and 19 ApiError console errors). The UI only shows "Something went wrong. Please try again." and the dialog shifts when the error renders. The action cannot be cancelled, so the network stays blocked for new operations: the agent refuses them citing the pending action.',
            'expected': 'Reviewing a pending attempt must either resolve the stuck exit and offer a working cancellation, or state clearly why cancellation is not possible — never a raw 404 behind "Something went wrong". The dialog must keep its position and size when the error state renders. After a successful cancellation the pending action is removed and new operations on that network are allowed again.',
            'video': 'assets/videos/ryo-366.mp4',
            'video_poster': 'assets/images/ryo-366.png',
            'video_caption': 'Original recording',
            'video_link': 'https://jam.dev/c/f8c5fbbf-0a8e-4aea-b2c1-9a1da5d4284a',
            'video_link_label': 'Open in Jam'
        },
        {
            'id': 'bug-lunu-01',
            'code': 'BUG-LUNU-01',
            'project': 'Lunu.io • Invoicing Gateway',
            'title': 'payment-invoices: Invoice waits full timeout (5-10h) when no crypto deposit is detected',
            'severity': 'Critical',
            'priority': 'High',
            'status': 'Open',
            'env': 'prod / payment-invoices',
            'badge_cls': 'badge-crit',
            'description': 'When a crypto invoice is in AwaitingCryptoDeposit and no blockchain transaction is ever detected, the invoice waits until the full expires_at timeout (5-10+ hours depending on the network). The deposit detection window (payment_timeout + confirmation_timeout, 15 minutes by default) does not expire it early, even though the payment is still cancellable during that window. The widget keeps showing "awaiting payment" — poor UX when the customer simply never sent crypto. On real invoice 019df8b5-c956-78f2-abe7-e4f2c6234e4e (Order 019df89c-74c0-7953-a02d-7839ee3eeee7, 2026-05-05) the window was 5h15m: created 15:15 UTC, expires_at 20:30 UTC, no deposit was sent.',
            'steps': [
                'Create a crypto invoice and navigate to the payment widget.',
                'Observe the state AwaitingCryptoDeposit.',
                'Do not send any crypto deposit and wait for the deposit detection window (e.g., 15 min) to pass.',
                'Observe that the invoice does not expire early and continues waiting until expires_at.'
            ],
            'actual': 'The invoice is not expired after the 15-minute detection window and keeps waiting until expires_at (5-10+ hours). Worker Step_02 polls oracle-pool about every 2 minutes and repeatedly receives "Transaction still not found". The widget stays in "awaiting payment" indefinitely although no transaction exists and the payment could have been cancelled. On invoice 019df8b5-c956-78f2-abe7-e4f2c6234e4e it waited from 15:15 to 20:30 UTC with no deposit at all.',
            'expected': 'Two-tier timeout: 1) deposit detection window (payment_timeout + confirmation_timeout, 15 minutes by default) — if oracle-pool has not found any transaction in this window, expire the invoice early; the invoice stays cancellable during the window, and an early expiry must not happen once a transaction has been found; 2) full expiry (expires_at) applies only after a transaction is found, while the invoice waits for confirmations and processing. The oracle-pool subscription must be released on any invoice expiry, not only on manual cancellation.',
            'image': 'assets/images/lunu-01-blurred.png',
            'image_caption': 'Screenshot of invoice Order 019df89c-74c0-7953-a02d-7839ee3eeee7 (5h15m window)'
        },
        {
            'id': 'bug-lunu-02',
            'code': 'BUG-LUNU-02',
            'project': 'Lunu.io • Ingestion Service',
            'title': 'Polygon RPC: BlockTransactions Deserialization DeserError due to post-Cancun EIP-4844 blobs',
            'severity': 'Critical',
            'priority': 'High',
            'status': 'Open',
            'env': 'Polygon RPC (Infura, Alchemy, GetBlock)',
            'badge_cls': 'badge-crit',
            'description': 'Polygon RPC providers (Infura, Alchemy, GetBlock) intermittently return block data that fails deserialization in the Rust parser: DeserError { err: Error("data did not match any variant of untagged enum BlockTransactions") }. The likely cause is post-Cancun blob transactions (EIP-4844) that are not covered by the current BlockTransactions model. The failure is intermittent and depends on the provider and the specific block.',
            'steps': [
                'Connect to Polygon RPC via Infura or Alchemy.',
                'Request block via eth_getBlockByNumber with full transactions flag.',
                'Attempt to deserialize BlockTransactions using the Rust ingestion parser.',
                'Observe intermittent DeserError.'
            ],
            'actual': 'Deserialization fails with DeserError, so the RPC backend skips the affected blocks and incoming customer transactions remain unprocessed. The fallback Etherscan backend reads and processes the same blocks correctly, which points to the Polygon RPC response parser rather than the transactions themselves.',
            'expected': 'The parser should deserialize all transaction types in a block, including post-Cancun EIP-4844 blob transactions, or automatically fail over to the secondary Etherscan backend on a deserialization error, so no block is skipped and customer payments keep being processed.'
        },
        {
            'id': 'bug-lunu-03',
            'code': 'BUG-LUNU-03',
            'project': 'Lunu.io • Processing & Compliance',
            'title': 'C2F: Processing-service does not stop transaction search when Travel Rule declines',
            'severity': 'Critical',
            'priority': 'High',
            'status': 'Open',
            'env': 'dev / processing-service / travel-rule',
            'badge_cls': 'badge-crit',
            'description': 'Processing-service continues searching and processing transactions even after Travel Rule returns a decline. The process should stop as soon as the compliance check starts: after a decline, further processing is pointless and creates regulatory exposure. Continuing the search adds unnecessary load and may lead to inconsistent states and business logic issues.',
            'steps': [
                'Create an invoice or transaction exceeding compliance limits.',
                'Wait for Travel Rule verification to start.',
                'Simulate Travel Rule response with decline status.',
                'Observe processing-service behavior.',
                'Verify that transaction search continues despite the decline.'
            ],
            'actual': 'After Travel Rule responds with decline, processing-service does not stop and keeps searching and processing the transaction. This creates unnecessary load on the services and leaves the invoice or transaction in a potentially inconsistent state even though the compliance check has already been rejected.',
            'expected': 'Processing-service must immediately stop searching and processing the transaction as soon as Travel Rule verification starts or returns decline. No further processing steps should run, which removes the extra load, inconsistent states and regulatory risk.'
        },
        {
            'id': 'bug-lunu-04',
            'code': 'BUG-LUNU-04',
            'project': 'Lunu.io • Invoicing API',
            'title': 'C2F: GetInvoice returns 500 after oracle-pool callback',
            'severity': 'Critical',
            'priority': 'High',
            'status': 'Open',
            'env': 'dev / payment-invoices',
            'badge_cls': 'badge-crit',
            'description': 'After an oracle-pool callback (POST /v1/callbacks/oracle-pool, status=1, confirmations=1) confirms the deposit, the GetInvoice endpoint returns 500 Internal Server Error instead of a valid invoice object. The same GetInvoice call with the same invoice_id works before the callback, so the client sees the error exactly at payment confirmation time, when it should display the current status.',
            'steps': [
                'Create invoice via PaymentInvoicesService.CreateInvoice (pending.awaiting_crypto_deposit).',
                'Verify GetInvoice works before callback.',
                'Send POST /v1/callbacks/oracle-pool (status=1, confirmations=1).',
                'Call GetInvoice with same invoice_id.'
            ],
            'actual': 'A repeated GetInvoice call after the oracle-pool callback ends with HTTP 500 Internal Server Error; no invoice object is returned and the client screen shows the error instead of payment confirmation. Reproduced on invoice_id aea05b95-2e24-4ec8-a4f1-942c3106104b; the same request returned valid data before the callback.',
            'expected': 'GetInvoice should keep returning a valid invoice object with an up-to-date intermediate status — pending.awaiting_checks, pending.awaiting_exchange or expired — and must not fail with 500 after the oracle-pool callback. The client should see the current payment status rather than a server error.',
            'image': 'assets/images/lunu-04-blurred.png',
            'image_caption': 'Screenshot of 500 error on invoice aea05b95-2e24-4ec8-a4f1-942c3106104b'
        }
    ],
    'cases': localized_cases('en'),
    'plans': DOCS_DATA['ru']['plans']
}

# UA Translation
DOCS_DATA['ua'] = {
    'html_lang': 'uk',
    'doc_title': 'Олександр Сиротенко — QA Документація & Баг-репорти',
    'nav_brand_name': 'Олександр Сиротенко',
    'nav_brand_role': 'Lead QA & AI Автоматизація',
    'nav_home': 'Головна',
    'nav_portfolio': 'Портфоліо',
    'nav_resume': 'Резюме',
    'nav_docs': 'Документація',
    'nav_ai': 'AI',
    'link_home': 'index-ua.html',
    'link_portfolio': 'portfolio-ua.html',
    'link_resume': 'resume-ua.html',
    'link_docs': 'docs-ua.html',
    'link_ai': 'ai-ua.html',
    
    'hero_badge': 'Виробнича QA Документація',
    'hero_title': 'Баг-репорти & QA Артефакти',
    'hero_desc': 'Дефекти з продакшену та dev-середовищ Web3, FinTech та крипто-процесингу. Кроки відтворення, оточення, логи та фактичні результати.',
    
    'tab_bugs': 'Баг-репорти',
    'tab_cases': 'Тест-кейси',
    'tab_plans': 'Тест-плани',
    
    'lbl_severity': 'Серйозність',
    'lbl_priority': 'Пріоритет',
    'lbl_status': 'Статус',
    'lbl_env': 'Оточення',
    'lbl_description': 'Опис проблеми',
    'lbl_steps': 'Кроки відтворення',
    'lbl_actual': 'Фактичний результат',
    'lbl_expected': 'Очікуваний результат',
    'lbl_preconditions': 'Передумови',
    'lbl_case_description': 'Опис',
    'lbl_case_steps': 'Кроки',
    'lbl_case_step': 'Крок',
    'lbl_step_expected': 'Очікуваний результат',
    'lbl_evidence': 'Вкладення & Підтвердження',
    'lbl_copy_id': 'Копіювати ID',
    'lbl_copied': 'Скопійовано в буфер!',
    'footer_rights': 'Всі права захищені.',
    
    'bugs': [
        {
            'id': 'bug-ryo-286',
            'code': 'RYO-286',
            'project': 'RYO Digital • Web3 Wallet',
            'title': '[WAL-38] Гаманець відхиляє всі нові свопи з WALLET_EXECUTION_BUSY, хоча нічого не виконується',
            'severity': 'Високий',
            'priority': 'Високий',
            'status': 'Backlog',
            'env': 'dev / wallet / swaps (BSC)',
            'badge_cls': 'badge-high',
            'description': 'Кожне «Approve & swap» відхиляється бекендом з HTTP 409 WALLET_EXECUTION_BUSY: «Another transaction from this wallet is still processing. Wait for its confirmation.» — хоча насправді нічого не виконується. Гаманець більше не може виконати жодну транзакцію, доки блокування не буде знято.',
            'steps': [
                'На Dev відкрити чат агента в режимі Live з гаманцем, де є баланс для виконання (USDT на BSC).',
                'Попросити агента обміняти 0.8 USDT на BNB у BSC та дочекатися картки котирування свопу.',
                'Натиснути Approve & swap на картці.',
                'Повторити своп з новим котируванням кілька разів.'
            ],
            'actual': 'Кожне схвалення повертає HTTP 409 WALLET_EXECUTION_BUSY (приклади trace id: 5b376cd3b5f64bd6afb347e62afcff4f, a0a6c3120f4745e98742cbb091d98e18). Насправді нічого не виконується: GET /api/wallet/job/active повертає {"job":null}, і в гаманці немає очікуваної on-chain транзакції (eth_getTransactionCount pending == latest == 3 на блоці 125077947). Неуспішні спроби пишуться в Task Log як «expired» з оманливою причиною «Approval window elapsed before execution» та tx_hash null. 3 з 3 спроб провалилися однаково.',
            'expected': 'Доки транзакція реально не виконується в мережі або у черзі завдань, нові схвалення свопів повинні проходити перевірку та надсилатися на виконання без помилкових 409 WALLET_EXECUTION_BUSY. Застаріле або незавершене завдання не має назавжди блокувати гаманець: перевірка повинна звірятися з on-chain станом — немає очікуваної транзакції, отже гаманець не зайнятий.',
            'image': 'assets/images/ryo-286.png',
            'image_caption': 'RYO-286: стан чату після помилки 409 Conflict'
        },
        {
            'id': 'bug-ryo-359',
            'code': 'RYO-359',
            'project': 'RYO Digital • Chat Backend',
            'title': '[Security][CHT] Відсутня перевірка власника — можна надсилати повідомлення в чужу бесіду',
            'severity': 'Критичний',
            'priority': 'Високий',
            'status': 'Готово до релізу',
            'env': 'dev / chat (API)',
            'badge_cls': 'badge-crit',
            'description': 'Аутентифікований користувач, який знає ID бесіди іншого користувача, може надіслати до неї повідомлення. Історія чужої бесіди потрапляє у контекст асистента, а нові повідомлення користувача/асистента та телеметрія навичок зберігаються в бесіді жертви. Штатне читання тієї ж бесіди коректно повертає 404, тобто перевірка власника відсутня саме на шляху запису.',
            'steps': [
                'Використати двох тестових користувачів, A і B. Створити бесіду, що належить A, з унікальним приватним повідомленням.',
                'Від імені B запросити бесіду A через наявний шлях читання — повертається 404.',
                'Від імені B надіслати POST /chat/message з conversation_id бесіди A та нейтральним повідомленням.',
                'Спостерігати успішну потокову відповідь, приватну історію A у вході моделі та нові повідомлення/телеметрію, записані в бесіду A.'
            ],
            'actual': 'Шлях запису приймає чужий conversation_id; повідомлення обробляється та зберігається в бесіді жертви. Шлях читання ту саму бесіду відхиляє. Підтверджений impact — порушення конфіденційності та цілісності бесіди.',
            'expected': 'Володіння переданим conversation_id має перевірятися до читання історії, збереження повідомлень, оновлення бесіди та виклику моделі. Чужа або недоступна бесіда повинна повертати 404 і не створювати нову бесіду, не змінювати історію, активність і телеметрію власника; усі точки входу, включно з голосовим шляхом, мають дотримуватися того самого кордону.'
        },
        {
            'id': 'bug-ryo-139',
            'code': 'RYO-139',
            'project': 'RYO Digital • Positions Trading',
            'title': '[POS-41] Відкриття LIVE-позиції на ETH (Base) падає з 503 UPSTREAM_UNAVAILABLE «Wallet operations are temporarily unavailable»',
            'severity': 'Критичний',
            'priority': 'Високий',
            'status': 'Готово до релізу',
            'env': 'prod / dev / live positions / ETH (Base)',
            'badge_cls': 'badge-crit',
            'description': 'Після схвалення LIVE-позиції ETH на Base POST /api/trade/open повертає 503 UPSTREAM_UNAVAILABLE з повідомленням «Wallet operations are temporarily unavailable. Please contact support.». Позиція не створюється, помилка відображається просто на картці. Аналогічний 503 спостерігався при схваленні іншої LIVE-картки (APEPE, Polygon) у тій самій сесії.',
            'steps': [
                'Увійти в app.ryochan.com у режимі Live.',
                'У чаті надіслати: open a live position: buy ETH on the Base chain with 2 USDT, stop-loss -1%, take-profit +0.1%.',
                'Натиснути Approve & open на картці «Buy ETH $2.00».',
                'Спостерігати помилку після схвалення.'
            ],
            'actual': 'POST /api/trade/open повертає 503 UPSTREAM_UNAVAILABLE (trace_id fde8417352f549f3b67dac0bc8248626) для ETH/Base з amount_usd=2; позиція не відкривається. Повторна перевірка на dev 17 листопада 2026: історичний 503 не відтворився — спочатку було запитувано funding Polygon→Base, потім нову картку схвалено: Taking Entry… → entry hash 0x2ec955b5… → Buy confirmed / Opening position… → Position opened. Одна позиція, SL/TP активні, після перезавантаження без дублів.',
            'expected': 'Після схвалення LIVE-позиція має відкриватися за достатнього балансу ($2.70 було достатньо для ордера $2.00). Історичний 503 не повинен блокувати відкриття, а результат має зберігатися після перезавантаження без повторної відправки.',
            'image': 'assets/images/ryo_139.png',
            'image_caption': 'RYO-139: картка LIVE-позиції з помилкою 503 UPSTREAM_UNAVAILABLE'
        },
        {
            'id': 'bug-ryo-141',
            'code': 'RYO-141',
            'project': 'RYO Digital • Positions Trading',
            'title': '[POS-42] current_price відкритих позицій ніколи не оновлюється — TP/SL не можуть спрацювати',
            'severity': 'Високий',
            'priority': 'Високий',
            'status': 'Готово до релізу',
            'env': 'prod / dev / positions / market data',
            'badge_cls': 'badge-high',
            'description': 'На сторінці Positions відкриті позиції показують ENTRY == MARK, а UNREAL. PNL — 0.00 / 0.00%. API /api/positions?status=open повертає current_price, рівний entry_price, для всіх позицій. Реальний PnL не розраховується, тому take-profit і stop-loss ніколи не спрацьовують, а тижневі квести Green Week і Sharpshooter Week неможливо виконати.',
            'steps': [
                'Відкрити сторінку Positions з відкритими позиціями (наприклад, 23 позиції ETH/BNB на тестовому акаунті).',
                'Порівняти колонки ENTRY і MARK або перевірити current_price через GET /api/positions?status=open.',
                'Оновити сторінку і зачекати 20–60 секунд, потім повторно перевірити current_price.',
                'Порівняти MARK із реальною ринковою ціною активу.'
            ],
            'actual': 'current_price залишався рівним entry_price для всіх 23/23 відкритих позицій (два знімки API з інтервалом 20–30 секунд не показали змін). Закриті позиції також мали current_price = entry_price і pnl_usd = 0. Повторна перевірка на dev 9 жовтня 2026: для стандартних позицій виправлено — ETH/BSC MARK змінився 2496.334 → 2496.020 за 150 с, price_stale=false, unrealized_pnl перераховано; закриті рядки містять exit_price, pnl_usd та причини sl_hit / tp_hit / limit. POL на Polygon на dev не перевірявся — на тестових акаунтах такої позиції немає.',
            'expected': 'current_price відкритих позицій має регулярно оновлюватися з ринкового фіду. Реалізований і нереалізований PnL мають відповідати реальній ціні, а TP/SL мають спрацьовувати при її перетині.',
            'image': 'assets/images/ryo_141.png',
            'image_caption': 'RYO-141: таблиця позицій — ENTRY == MARK, PnL 0.00'
        },
        {
            'id': 'bug-ryo-282',
            'code': 'RYO-282',
            'project': 'RYO Digital • Market Data / Positions',
            'title': '[MKT-49] Цінові дані періодично недоступні: відкриті позиції показують «Price unavailable + last known», нові позиції не відкриваються',
            'severity': 'Високий',
            'priority': 'Найвищий',
            'status': 'Готово до релізу',
            'env': 'dev / market data / positions (BSC, Base, Ethereum, Polygon)',
            'badge_cls': 'badge-high',
            'description': 'Ціновий фід періодично недоступний: у відкритих позиціях POL на Polygon колонка MARK показує «Price unavailable + last known», а UNREAL. PNL — прочерк. API /api/positions повертає price_stale=true для всіх відкритих позицій, а для POL current_price дорівнює entry_price. Побудова торгового плану (build_trade_setup) падає з «live pricing wasn\'t available», тому позиція з чату не відкривається: POST /api/trade/open повертає 202 pending, але схвалення не завершується і нової позиції немає.',
            'steps': [
                'На dev увійти під акаунтом з відкритими позиціями та відкрити /app/positions.',
                'Перевірити колонки MARK і UNREAL. PNL, наприклад для позицій POL LONG на Polygon.',
                'У чаті запросити відкриття позиції: open long bnb bsc 2 USD, TP +2%, SL -1%, схвалити картку й спостерігати /api/trade/open.',
                'Завантажити /api/positions?status=open і перевірити current_price, price_stale та unrealized_pnl_usd.'
            ],
            'actual': 'Відкриті позиції POL показують MARK «Price unavailable + last known» і прочерк замість PnL; /api/positions повертає price_stale=true для всіх позицій, для POL current_price=entry_price і unrealized_pnl_usd=null. build_trade_setup неодноразово падає з «live pricing wasn\'t available» (BNB/BSC о 12:43, 12:46, 12:49, 12:50, 29.09.2026). POST /api/trade/open повертає 202 зі state pending, але /api/trade/open/approvals/{id} залишається pending, /api/wallet/job/active повертає null і нова позиція не з\'являється. Повторна перевірка на dev 20 жовтня 2026: історичний збій не відтворився — виправлення свіжості котирування BNB та POL identity вже в develop; LIVE-позицію BNB/BSC $2 відкрито (28526bf0…, tx 0xca7598bd…), price_stale=false, PnL оновлюється.',
            'expected': 'Відкриті позиції мають показувати актуальну живу ціну та unrealized PnL замість «Price unavailable / last known / прочерк». Ціновий фід має повертати свіжі ціни для всіх мереж (BSC, Base, Ethereum, Polygon), щоб build_trade_setup не падав. Схвалена позиція має відкриватися: після HTTP 202 схвалення завершується, job виконується і в /api/positions з\'являється новий запис.',
            'image': 'assets/images/ryo-282.png',
            'image_caption': 'RYO-282: таблиця відкритих позицій — MARK «Price unavailable + last known», UNREAL. PNL — прочерк'
        },
        {
            'id': 'bug-ryo-366',
            'code': 'RYO-366',
            'project': 'RYO Digital • Chat / Pending Wallet Actions',
            'title': '[INF-51] Скасування завислої pending-дії повертає 404, а діалог стрибає',
            'severity': 'Середній',
            'priority': 'Середній',
            'status': 'Backlog',
            'env': 'dev / chat / pending wallet actions (Ethereum)',
            'badge_cls': 'badge-high',
            'description': 'У панелі Pending wallet actions завислу дію (Ethereum · Position sell) не можна ні скасувати, ні коректно закрити. Кожен клік перевірки скасування надсилає GET /api/executions/exit:{id}/cancellation, отримує 404 «This transaction could not be found», після чого діалог показує загальне «Something went wrong. Please try again.» і стрибає на екрані. Поки дія висить, агент блокує нові операції в цій мережі.',
            'steps': [
                'На dev відкрити чат під Live-акаунтом, у якого в Pending wallet actions висить дія (наприклад, Ethereum · Position sell).',
                'Відкрити панель Pending wallet actions.',
                'Натиснути Review pending attempt на завислій дії.',
                'Дочекатися детального вигляду й повторити перевірку скасування (Check cancellation again) кілька разів.'
            ],
            'actual': 'Кожна спроба надсилає GET /api/executions/exit:3dd98193-c89c-4005-a12c-3d549e4a1362/cancellation і отримує 404 з тілом {"message":"This transaction could not be found.","trace_id":"b53e4c735c944aafa9939de5b051b3a5"} (у Jam — 3 запити 404 і 19 console-помилок ApiError). В UI видно лише «Something went wrong. Please try again.», а діалог зміщується під час відмалювання помилки. Скасувати дію неможливо, тому мережа лишається заблокованою для нових операцій: агент відмовляє з посиланням на pending action.',
            'expected': 'Перевірка pending-дії має або розв’язувати завислий exit і пропонувати робоче скасування, або чітко пояснювати, чому скасування неможливе, — без сирого 404 за «Something went wrong». Діалог має зберігати позицію та розмір під час відмалювання помилки. Після успішного скасування pending-дія зникає, а нові операції в мережі знову дозволені.',
            'video': 'assets/videos/ryo-366.mp4',
            'video_poster': 'assets/images/ryo-366.png',
            'video_caption': 'Початковий запис',
            'video_link': 'https://jam.dev/c/f8c5fbbf-0a8e-4aea-b2c1-9a1da5d4284a',
            'video_link_label': 'Відкрити в Jam'
        },
        {
            'id': 'bug-lunu-01',
            'code': 'BUG-LUNU-01',
            'project': 'Lunu.io • Invoicing Gateway',
            'title': 'payment-invoices: Інвойс очікує повний таймаут (5-10 год) за відсутності депозиту',
            'severity': 'Критичний',
            'priority': 'Високий',
            'status': 'Open',
            'env': 'prod / payment-invoices',
            'badge_cls': 'badge-crit',
            'description': 'Коли крипто-інвойс переходить у стан AwaitingCryptoDeposit, але транзакція в блокчейні так і не надходить, інвойс очікує повного таймауту expires_at (5-10+ годин залежно від мережі). Вікно виявлення депозиту (payment_timeout + confirmation_timeout, типово 15 хвилин) не завершує інвойс достроково, хоча протягом цього вікна платіж ще можна скасувати. Віджет увесь час показує «Очікування оплати», хоча клієнт просто не надіслав криптовалюту. На реальному інвойсі 019df8b5-c956-78f2-abe7-e4f2c6234e4e (Order 019df89c-74c0-7953-a02d-7839ee3eeee7, 05.05.2026) вікно становило 5 год 15 хв: створено 15:15 UTC, expires_at 20:30 UTC, депозиту не було.',
            'steps': [
                'Створити крипто-інвойс та перейти в платіжний віджет Lunu Pay.',
                'Зафіксувати перехід у стан AwaitingCryptoDeposit.',
                'Не надсилати депозит та дочекатися закінчення стандартного вікна виявлення депозиту (15 хвилин).',
                'Спостерігати, що інвойс не скасовується достроково і продовжує очікування до expires_at.'
            ],
            'actual': 'Інвойс не завершується після 15-хвилинного вікна виявлення і чекає до expires_at (5-10+ годин). Воркер Step_02 кожні ~2 хвилини опитує oracle-pool і щоразу отримує "Transaction still not found". Віджет нескінченно лишається у статусі «Очікування оплати», хоча транзакції немає і платіж можна було скасувати. У прикладі з invoice 019df8b5-c956-78f2-abe7-e4f2c6234e4e очікування тривало з 15:15 до 20:30 UTC без жодного депозиту.',
            'expected': 'Дворівнева модель таймаутів: 1) вікно виявлення депозиту (payment_timeout + confirmation_timeout, типово 15 хвилин) — якщо oracle-pool не знайшов транзакцію, інвойс завершується достроково; протягом вікна інвойс лишається скасовуваним, а після знаходження транзакції дострокове завершення не допускається; 2) повний таймаут expires_at застосовується лише після знаходження транзакції, коли інвойс чекає підтверджень і обробки. Підписку на oracle-pool потрібно знімати при будь-якому завершенні інвойсу, а не лише при ручному скасуванні.',
            'image': 'assets/images/lunu-01-blurred.png',
            'image_caption': 'Скріншот інвойсу Order 019df89c-74c0-7953-a02d-7839ee3eeee7 (вікно 5г 15хв)'
        },
        {
            'id': 'bug-lunu-02',
            'code': 'BUG-LUNU-02',
            'project': 'Lunu.io • Ingestion Service',
            'title': 'Polygon RPC: Збій десеріалізації DeserError на BlockTransactions через EIP-4844',
            'severity': 'Критичний',
            'priority': 'Високий',
            'status': 'Open',
            'env': 'Polygon RPC (Infura, Alchemy, GetBlock)',
            'badge_cls': 'badge-crit',
            'description': 'Зовнішні RPC-провайдери Polygon (Infura, Alchemy, GetBlock) періодично повертають дані блоків, які не проходять десеріалізацію в Rust-парсері: DeserError { err: Error("data did not match any variant of untagged enum BlockTransactions") }. Найімовірніша причина — blob-транзакції, що виникли після хардфорку Cancun (EIP-4844), які не покриті поточною моделлю BlockTransactions. Помилка виникає нестабільно й залежить від провайдера та конкретного блоку.',
            'steps': [
                'Підключитися до Polygon RPC через Infura або Alchemy.',
                'Запросити блок через виклик eth_getBlockByNumber з прапорцем повних транзакцій.',
                'Спробувати десеріалізувати BlockTransactions через стандартний парсер.',
                'Зафіксувати періодичну помилку DeserError.'
            ],
            'actual': 'Десеріалізація падає з DeserError, тому RPC-бекенд пропускає уражені блоки, а вхідні транзакції клієнтів залишаються необробленими. Водночас резервний бекенд Etherscan коректно читає й обробляє ті самі блоки, тобто проблема саме в парсері відповіді Polygon RPC, а не в самих транзакціях.',
            'expected': 'Парсер має коректно десеріалізувати всі типи транзакцій блоку, включно з blob-транзакціями EIP-4844 після Cancun, або автоматично перемикатися на резервний бекенд Etherscan у разі помилки десеріалізації, щоб жоден блок не втрачався й платежі клієнтів продовжували оброблятися.'
        },
        {
            'id': 'bug-lunu-03',
            'code': 'BUG-LUNU-03',
            'project': 'Lunu.io • Processing & Compliance',
            'title': 'C2F: Процесинг не зупиняє пошук транзакцій при відмові Travel Rule',
            'severity': 'Критичний',
            'priority': 'Високий',
            'status': 'Open',
            'env': 'dev / processing-service / travel-rule',
            'badge_cls': 'badge-crit',
            'description': 'Processing-service продовжує циклічний пошук та обробку транзакцій навіть після того, як модуль Travel Rule повернув decline. За задумом процес має зупинятися вже на початку комплаєнс-перевірки: після відмови подальша обробка безглузда й створює регуляторний ризик. Продовження пошуку дає зайве навантаження та може призвести до неузгоджених станів і помилок бізнес-логіки.',
            'steps': [
                'Створити інвойс або транзакцію на суму понад ліміт комплаєнсу.',
                'Дочекатися запуску верифікації Travel Rule.',
                'Симулювати відповідь сервісу Travel Rule зі статусом decline.',
                'Спостерігати за поведінкою processing-service.',
                'Перевірити, що пошук транзакції продовжується всупереч відмові.'
            ],
            'actual': 'Після відповіді Travel Rule зі статусом decline processing-service не переривається й продовжує шукати та обробляти транзакцію. Виникає зайве навантаження на сервіси й зберігається ризик неузгодженого стану інвойсу або транзакції, хоча комплаєнс-перевірку вже відхилено.',
            'expected': 'Processing-service має негайно припиняти пошук і обробку транзакції, щойно починається перевірка Travel Rule або отримано decline. Подальші кроки обробки не запускаються, що усуває зайве навантаження, неузгоджені стани та регуляторний ризик.'
        },
        {
            'id': 'bug-lunu-04',
            'code': 'BUG-LUNU-04',
            'project': 'Lunu.io • Invoicing API',
            'title': 'C2F: GetInvoice повертає 500 після колбеку від oracle-pool',
            'severity': 'Критичний',
            'priority': 'Високий',
            'status': 'Open',
            'env': 'dev / payment-invoices',
            'badge_cls': 'badge-crit',
            'description': 'Після колбеку від oracle-pool (POST /v1/callbacks/oracle-pool, status=1, confirmations=1), який підтверджує депозит, ендпоінт GetInvoice повертає 500 Internal Server Error замість валідних даних інвойсу. До колбеку той самий GetInvoice з тим самим invoice_id працює коректно, тому клієнт бачить помилку саме на етапі підтвердження оплати, коли має бачити актуальний статус.',
            'steps': [
                'Створити інвойс через PaymentInvoicesService.CreateInvoice (статус pending.awaiting_crypto_deposit).',
                'Перевірити, що GetInvoice успішно повертає дані інвойсу до колбеку.',
                'Надіслати колбек: POST /v1/callbacks/oracle-pool (status=1, confirmations=1).',
                'Повторно викликати GetInvoice з тим самим invoice_id.'
            ],
            'actual': 'Повторний виклик GetInvoice після колбеку oracle-pool завершується HTTP 500 Internal Server Error; дані інвойсу не повертаються, а клієнтський екран показує помилку замість підтвердження оплати. Відтворено на invoice_id aea05b95-2e24-4ec8-a4f1-942c3106104b; до колбеку той самий запит повертав коректні дані.',
            'expected': 'GetInvoice має продовжувати повертати валідні дані інвойсу з актуальним проміжним статусом — pending.awaiting_checks, pending.awaiting_exchange або expired — і не падати з 500 після колбеку oracle-pool. Клієнт має бачити поточний статус платежу, а не помилку сервера.',
            'image': 'assets/images/lunu-04-blurred.png',
            'image_caption': 'Скріншот екрану помилки 500 на інвойсі aea05b95-2e24-4ec8-a4f1-942c3106104b'
        }
    ],
    'cases': localized_cases('ua'),
    'plans': DOCS_DATA['ru']['plans']
}

# [Security] stays last among the RYO reports; the first five carry screenshots.
# Lunu reports remain after the RYO block.
for _lang_data in DOCS_DATA.values():
    _ryo = [b for b in _lang_data['bugs'] if b['code'].startswith('RYO-')]
    _other = [b for b in _lang_data['bugs'] if not b['code'].startswith('RYO-')]
    _security = [b for b in _ryo if '[Security]' in b['title']]
    _with_screenshots = [b for b in _ryo if '[Security]' not in b['title']]
    if len(_security) != 1 or len(_with_screenshots) != 5:
        raise RuntimeError('Expected 5 RYO screenshot reports + 1 [Security] report')
    _lang_data['bugs'] = _with_screenshots + _security + _other


# ---------------------------------------------------------------------------
# Readable report formatting: split long fields into short paragraphs and
# highlight technical tokens (wallets, tx ids, endpoints, key=value, quotes).
# The source data stays untouched; formatted copies go only into the page JS.
# ---------------------------------------------------------------------------
_RICH_RE = re.compile(
    r'(0x[0-9a-fA-F]{6,}(?:…|\.{3})?'
    r'|trace_id[ \t]+[0-9a-fA-F]{32}'
    r'|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
    r'|[0-9a-fA-F]{6,}…'
    r'|[0-9a-fA-F]{32}'
    r'|/api/[A-Za-z0-9_/{}.=+:()-]+'
    r'|[A-Za-z_][A-Za-z0-9_]*=[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*'
    r'|[A-Za-z][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)+'
    r'|HTTP[ \t]+(?:202|404|409|500|503)'
    r'|(?<= )(?:202|404|409|500|503)(?= |,|[.])'
    r'|[«"][^»"\n]{2,}[»"]'
    r'|\d{1,2}:\d{2}'
    r'|\d{1,2}\.\d{2}\.\d{4})'
)
_RICH_TOKEN_RE = re.compile(r'\x01(\d+)\x02')
_RICH_SPLIT_RE = re.compile(r'(?<=[.!?]) +(?=[А-ЯЁA-Z0-9«"])')


def _rich_token_class(token):
    if token.startswith('0x'):
        return 'addr'
    if (token.startswith('trace_id') or token.endswith('…')
            or re.fullmatch(r'[0-9a-fA-F][0-9a-fA-F-]{6,}', token)):
        return 'trace'
    if token.startswith('/api/'):
        return 'endpoint'
    if '=' in token:
        return 'kv'
    if re.fullmatch(r'(?:HTTP[ \t]+)?(?:202|404|409|500|503)', token):
        return 'status'
    if token[0] in '«"':
        return 'quote'
    if re.fullmatch(r'\d{1,2}:\d{2}|\d{1,2}\.\d{2}\.\d{4}', token):
        return 'time'
    return 'domain'


def _rich_restore(chunk, tokens):
    parts = []
    pos = 0
    for match in _RICH_TOKEN_RE.finditer(chunk):
        parts.append(html.escape(chunk[pos:match.start()]))
        token = tokens[int(match.group(1))]
        parts.append(
            '<code class="rich-code rich-%s">%s</code>'
            % (_rich_token_class(token), html.escape(token))
        )
        pos = match.end()
    parts.append(html.escape(chunk[pos:]))
    return ''.join(parts)


def rich_text(value, paragraphs=True):
    """Return escaped HTML with readable paragraphs and highlighted tokens."""
    if value is None:
        return ''
    text = str(value).strip()
    if not text:
        return ''

    tokens = []

    def _mask(match):
        tokens.append(match.group(0))
        return '\x01%d\x02' % (len(tokens) - 1)

    masked = _RICH_RE.sub(_mask, text)
    if not paragraphs:
        return _rich_restore(masked, tokens)

    result = []
    current = ''
    sentence_count = 0
    for chunk in _RICH_SPLIT_RE.split(masked):
        chunk = chunk.strip()
        if not chunk:
            continue
        current = (current + ' ' + chunk).strip()
        sentence_count += 1
        if sentence_count >= 2 or len(current) >= 260:
            result.append('<p>%s</p>' % _rich_restore(current, tokens))
            current = ''
            sentence_count = 0
    if current:
        result.append('<p>%s</p>' % _rich_restore(current, tokens))
    return ''.join(result)


def _page_data(lang):
    """Shallow copy of the language data with extra pre-formatted HTML fields."""
    data = dict(DOCS_DATA[lang])
    for key in ('bugs', 'cases', 'plans'):
        items = []
        for item in data.get(key, []):
            entry = dict(item)
            rich = {
                field: rich_text(entry.get(field, ''))
                for field in ('description', 'actual', 'expected', 'preconditions')
            }
            rich['steps'] = []
            for step in entry.get('steps', []):
                if isinstance(step, dict):
                    rich['steps'].append({
                        'action': rich_text(step.get('action', ''), paragraphs=False),
                        'expected_result': rich_text(step.get('expected_result', ''), paragraphs=False)
                    })
                else:
                    rich['steps'].append(rich_text(step, paragraphs=False))
            for field in ('image_caption', 'video_caption', 'evidence_note'):
                if entry.get(field):
                    rich[field] = rich_text(entry[field], paragraphs=False)
            entry['rich'] = rich
            items.append(entry)
        data[key] = items
    return data


def build_page(lang='ru'):
    d = _page_data(lang)
    
    html_code = f'''<!DOCTYPE html>
<html lang="{d['html_lang']}">
<head>
	<title>{html.escape(d['doc_title'])}</title>
	<meta charset="utf-8">
	<meta http-equiv="X-UA-Compatible" content="IE=edge">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<link rel="shortcut icon" href="favicon.ico"> 
	
	<!-- Google Fonts -->
	<link rel="preconnect" href="https://fonts.googleapis.com">
	<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
	<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
	
	<!-- FontAwesome JS-->
	<script defer src="assets/fontawesome/js/all.min.js"></script>
	
	<!-- DevResume Theme CSS -->  
	<link id="theme-style" rel="stylesheet" href="assets/css/devresume.css">
	
	<!-- Global Navigation CSS -->
	<link rel="stylesheet" href="assets/css/site-nav.css">

	<style>
		:root {{
			--hub-font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
			--hub-mono: 'JetBrains Mono', Consolas, monospace;
			--hub-bg: #f8fafc;
			--hub-card-bg: #ffffff;
			--hub-border: #e2e8f0;
			--hub-border-active: #2563eb;
			--hub-text-main: #0f172a;
			--hub-text-muted: #64748b;
			--hub-primary: #2563eb;
			--hub-crit: #dc2626;
			--hub-crit-bg: #fef2f2;
			--hub-high: #ea580c;
			--hub-high-bg: #fff7ed;
			--hub-med: #d97706;
			--hub-med-bg: #fffbeb;
			--hub-success: #16a34a;
			--hub-success-bg: #f0fdf4;
		}}

		body {{
			font-family: var(--hub-font);
			background-color: var(--hub-bg);
			color: var(--hub-text-main);
			-webkit-font-smoothing: antialiased;
		}}

		.main-wrapper {{
			position: relative;
			padding-top: 96px;
			padding-bottom: 80px;
			background-color: #f1f5f9;
			overflow: hidden;
		}}

		/* Background Interactive Particle Web Canvas */
		#particleWebCanvas {{
			position: absolute;
			top: 0;
			left: 0;
			width: 100%;
			height: 100%;
			pointer-events: auto;
			z-index: 0;
		}}

		.main-wrapper > .container {{
			position: relative;
			z-index: 1;
			pointer-events: none;
		}}

		.main-wrapper > .container * {{
			pointer-events: auto;
		}}

		/* Hero Header */
		.docs-hero {{
			background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
			color: #ffffff;
			border-radius: 16px;
			padding: 2.25rem 2rem;
			box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.12);
			margin-bottom: 1.75rem;
			position: relative;
			overflow: hidden;
		}}

		.docs-hero::after {{
			content: '';
			position: absolute;
			top: -40px;
			right: -40px;
			width: 260px;
			height: 260px;
			background: radial-gradient(circle, rgba(37, 99, 235, 0.22) 0%, rgba(37, 99, 235, 0) 70%);
			border-radius: 50%;
			pointer-events: none;
		}}

		.docs-badge {{
			display: inline-flex;
			align-items: center;
			gap: 6px;
			background: rgba(37, 99, 235, 0.2);
			color: #60a5fa;
			border: 1px solid rgba(96, 165, 250, 0.3);
			padding: 4px 12px;
			border-radius: 9999px;
			font-size: 0.78rem;
			font-weight: 700;
			letter-spacing: 0.04em;
			text-transform: uppercase;
			margin-bottom: 0.85rem;
		}}

		.docs-hero h1 {{
			font-size: 1.9rem;
			font-weight: 800;
			letter-spacing: -0.02em;
			margin-bottom: 0.6rem;
			color: #ffffff;
		}}

		.docs-hero p {{
			font-size: 1rem;
			color: #94a3b8;
			max-width: 820px;
			line-height: 1.55;
			margin-bottom: 0;
		}}

		/* 3 Primary Tabs Navigation */
		.tabs-nav-bar {{
			display: flex;
			background: #ffffff;
			padding: 6px;
			border-radius: 12px;
			border: 1px solid var(--hub-border);
			box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
			margin-bottom: 1.5rem;
			gap: 6px;
		}}

		.tab-nav-btn {{
			flex: 1;
			display: flex;
			align-items: center;
			justify-content: center;
			gap: 8px;
			padding: 11px 16px;
			border-radius: 8px;
			border: none;
			background: none;
			font-family: var(--hub-font);
			font-size: 0.95rem;
			font-weight: 700;
			color: #64748b;
			cursor: pointer;
			transition: all 0.2s ease;
		}}

		.tab-nav-btn:hover {{
			color: #0f172a;
			background: #f1f5f9;
		}}

		.tab-nav-btn.active {{
			background: #0f172a;
			color: #ffffff;
			box-shadow: 0 3px 10px rgba(15, 23, 42, 0.15);
		}}

		.tab-nav-btn .badge-count {{
			display: inline-block;
			background: rgba(0, 0, 0, 0.08);
			padding: 2px 7px;
			border-radius: 9999px;
			font-size: 0.75rem;
		}}

		.tab-nav-btn.active .badge-count {{
			background: rgba(255, 255, 255, 0.2);
			color: #ffffff;
		}}

		/* Main 2-Column Layout (Sidebar list + Detail View) */
		.doc-showcase-layout {{
			display: grid;
			grid-template-columns: 360px 1fr;
			gap: 20px;
			align-items: start;
		}}

		@media (max-width: 992px) {{
			.doc-showcase-layout {{
				grid-template-columns: 1fr;
			}}
		}}

		/* Left Sidebar - Item List */
		.sidebar-list {{
			display: flex;
			flex-direction: column;
			gap: 10px;
			max-height: 850px;
			overflow-y: auto;
			padding-right: 6px;
		}}

		.sidebar-list::-webkit-scrollbar {{
			width: 5px;
		}}
		.sidebar-list::-webkit-scrollbar-thumb {{
			background: #cbd5e1;
			border-radius: 9999px;
		}}

		.sidebar-item {{
			background: #ffffff;
			border: 1px solid var(--hub-border);
			border-radius: 10px;
			padding: 13px 15px;
			cursor: pointer;
			transition: all 0.18s ease;
			position: relative;
		}}

		.sidebar-item:hover {{
			border-color: #94a3b8;
			transform: translateX(2px);
			box-shadow: 0 3px 10px rgba(0, 0, 0, 0.04);
		}}

		.sidebar-item.active {{
			border-color: var(--hub-primary);
			background: #f8faff;
			box-shadow: 0 4px 14px rgba(37, 99, 235, 0.09);
		}}

		.sidebar-item.active::before {{
			content: '';
			position: absolute;
			left: 0;
			top: 10px;
			bottom: 10px;
			width: 4px;
			background: var(--hub-primary);
			border-radius: 0 4px 4px 0;
		}}

		.sidebar-item-header {{
			display: flex;
			align-items: center;
			justify-content: space-between;
			margin-bottom: 6px;
		}}

		.sidebar-code {{
			font-family: var(--hub-mono);
			font-size: 0.78rem;
			font-weight: 700;
			color: #475569;
			background: #f1f5f9;
			padding: 2px 7px;
			border-radius: 5px;
		}}

		.sidebar-title {{
			font-size: 0.9rem;
			font-weight: 600;
			color: var(--hub-text-main);
			line-height: 1.35;
			margin-bottom: 4px;
			display: -webkit-box;
			-webkit-line-clamp: 2;
			-webkit-box-orient: vertical;
			overflow: hidden;
		}}

		.sidebar-meta {{
			font-size: 0.75rem;
			color: var(--hub-text-muted);
		}}

		/* Right Detail Container */
		.detail-sheet {{
			background: #ffffff;
			border: 1px solid var(--hub-border);
			border-radius: 14px;
			box-shadow: 0 4px 18px rgba(0, 0, 0, 0.04);
			overflow: hidden;
		}}

		/* Header Banner */
		.sheet-top-header {{
			background: #f8fafc;
			border-bottom: 1px solid var(--hub-border);
			padding: 20px 24px;
		}}

		.sheet-meta-tags {{
			display: flex;
			flex-wrap: wrap;
			align-items: center;
			gap: 8px;
			margin-bottom: 10px;
		}}

		.tag-pill {{
			font-size: 0.75rem;
			font-weight: 700;
			padding: 3px 9px;
			border-radius: 6px;
			text-transform: uppercase;
			letter-spacing: 0.02em;
		}}

		.tag-crit {{ background: var(--hub-crit-bg); color: var(--hub-crit); border: 1px solid rgba(220, 38, 38, 0.2); }}
		.tag-high {{ background: var(--hub-high-bg); color: var(--hub-high); border: 1px solid rgba(234, 88, 12, 0.2); }}
		.tag-med {{ background: var(--hub-med-bg); color: var(--hub-med); border: 1px solid rgba(217, 119, 6, 0.2); }}
		.tag-code {{ font-family: var(--hub-mono); background: #e2e8f0; color: #1e293b; cursor: pointer; }}
		.tag-code:hover {{ background: #cbd5e1; }}
		.tag-status {{ background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }}
		.tag-project {{ color: #64748b; font-size: 0.82rem; font-weight: 600; }}

		.sheet-title {{
			font-size: 1.35rem;
			font-weight: 800;
			color: #0f172a;
			line-height: 1.35;
			margin: 0;
		}}

		/* Body Content */
		.sheet-body {{
			padding: 24px;
		}}

		/* Metadata Grid */
		.meta-meta-table {{
			display: grid;
			grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
			gap: 12px;
			background: #f8fafc;
			border: 1px solid var(--hub-border);
			border-radius: 10px;
			padding: 14px 18px;
			margin-bottom: 24px;
		}}

		.meta-meta-cell {{
			display: flex;
			flex-direction: column;
			gap: 3px;
		}}

		.meta-meta-lbl {{
			font-size: 0.72rem;
			font-weight: 700;
			color: #64748b;
			text-transform: uppercase;
			letter-spacing: 0.04em;
		}}

		.meta-meta-val {{
			font-size: 0.88rem;
			font-weight: 600;
			color: #0f172a;
		}}

		/* Section Blocks */
		.sheet-section {{
			margin-bottom: 24px;
		}}

		.sheet-section-title {{
			display: flex;
			align-items: center;
			gap: 8px;
			font-size: 0.95rem;
			font-weight: 700;
			color: #0f172a;
			margin-bottom: 12px;
			padding-bottom: 6px;
			border-bottom: 1px solid #f1f5f9;
		}}

		.sheet-section-title i {{
			color: var(--hub-primary);
		}}

		.sheet-desc-text {{
			font-size: 0.94rem;
			color: #334155;
			line-height: 1.6;
			background: #ffffff;
			padding: 14px 16px;
			border: 1px solid var(--hub-border);
			border-radius: 8px;
		}}

		/* Steps list */
		.meta-steps-list {{
			list-style: none;
			padding: 0;
			margin: 0;
			display: flex;
			flex-direction: column;
			gap: 8px;
		}}

		.meta-step-row {{
			display: flex;
			align-items: flex-start;
			gap: 12px;
			background: #f8fafc;
			border: 1px solid var(--hub-border);
			border-radius: 8px;
			padding: 10px 14px;
			font-size: 0.9rem;
			color: #1e293b;
			line-height: 1.45;
		}}

		.meta-step-num {{
			display: flex;
			align-items: center;
			justify-content: center;
			width: 24px;
			height: 24px;
			background: #e2e8f0;
			color: #334155;
			font-family: var(--hub-mono);
			font-size: 0.78rem;
			font-weight: 700;
			border-radius: 50%;
			flex-shrink: 0;
		}}

		/* Results Boxes */
		.result-box {{
			border-radius: 8px;
			padding: 14px 16px;
			font-size: 0.92rem;
			line-height: 1.55;
			margin-bottom: 16px;
		}}

		.result-box-actual {{
			background: #fff8f8;
			border: 1px solid #fecaca;
			color: #991b1b;
		}}

		.result-box-expected {{
			background: #f0fdf4;
			border: 1px solid #bbf7d0;
			color: #166534;
		}}

		.result-box-title {{
			display: flex;
			align-items: center;
			gap: 6px;
			font-weight: 700;
			font-size: 0.85rem;
			text-transform: uppercase;
			letter-spacing: 0.03em;
			margin-bottom: 6px;
		}}

		/* Readable report text: short paragraphs + highlighted technical tokens */
		.rich-text p {{
			margin: 0 0 10px;
		}}
		.rich-text p:last-child {{
			margin-bottom: 0;
		}}
		.rich-code {{
			font-family: var(--hub-mono);
			font-size: 0.86em;
			line-height: 1.2;
			padding: 1px 5px;
			border-radius: 4px;
			border: 1px solid transparent;
			white-space: normal;
			overflow-wrap: anywhere;
		}}
		.rich-addr {{ background: #eef2ff; color: #4338ca; border-color: #c7d2fe; }}
		.rich-trace {{ background: #f5f3ff; color: #6d28d9; border-color: #ddd6fe; }}
		.rich-endpoint {{ background: #eff6ff; color: #1d4ed8; border-color: #bfdbfe; }}
		.rich-kv {{ background: #f0fdfa; color: #0f766e; border-color: #ccfbf1; }}
		.rich-status {{ background: #fef2f2; color: #b91c1c; border-color: #fecaca; font-weight: 600; }}
		.rich-domain {{ background: #f8fafc; color: #334155; border-color: #e2e8f0; }}
		.rich-time {{ background: #f1f5f9; color: #475569; border-color: #e2e8f0; }}
		.rich-quote {{
			background: #fffbeb;
			color: #92400e;
			border-color: #fde68a;
			font-family: inherit;
			font-style: italic;
		}}
		.result-box .rich-text {{ color: inherit; }}

		/* Evidence Attachment */
		.evidence-card {{
			background: #f8fafc;
			border: 1px solid var(--hub-border);
			border-radius: 10px;
			padding: 16px;
		}}

		.evidence-img-wrap {{
			background: #0f172a;
			border-radius: 8px;
			overflow: hidden;
			text-align: center;
			margin-bottom: 8px;
		}}

		.evidence-img {{
			max-width: 100%;
			max-height: 520px;
			object-fit: contain;
			cursor: pointer;
		}}

		.evidence-video-wrap {{
			background: #0f172a;
			border-radius: 8px;
			overflow: hidden;
			text-align: center;
			margin-bottom: 10px;
		}}

		.evidence-video {{
			display: block;
			width: 100%;
			max-height: 520px;
			object-fit: contain;
		}}

		.evidence-caption {{
			font-size: 0.82rem;
			color: #64748b;
			margin-bottom: 0;
		}}

		/* Test case card (Qase-style, separate from bug reports) */
		.case-card {{
			background: #ffffff;
		}}

		.case-card__head {{
			background: #f8fafc;
			border-bottom: 1px solid var(--hub-border);
			padding: 20px 24px;
		}}

		.case-card__meta {{
			display: flex;
			flex-wrap: wrap;
			align-items: center;
			gap: 10px;
			margin-bottom: 10px;
		}}

		.case-card__code {{
			font-family: var(--hub-mono);
			font-size: 0.78rem;
			font-weight: 700;
			color: #1e293b;
			background: #e2e8f0;
			border-radius: 6px;
			padding: 3px 9px;
			cursor: pointer;
		}}

		.case-card__code:hover {{ background: #cbd5e1; }}

		.case-card__suite {{
			font-size: 0.82rem;
			font-weight: 600;
			color: #64748b;
		}}

		.case-card__title {{
			font-size: 1.35rem;
			font-weight: 800;
			color: #0f172a;
			line-height: 1.35;
			margin: 0;
		}}

		.case-meta {{
			display: grid;
			grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
			gap: 12px;
			padding: 16px 24px;
			border-bottom: 1px solid var(--hub-border);
		}}

		.case-meta__cell {{
			display: flex;
			flex-direction: column;
			gap: 4px;
		}}

		.case-meta__lbl {{
			font-size: 0.72rem;
			font-weight: 800;
			text-transform: uppercase;
			letter-spacing: 0.05em;
			color: #64748b;
		}}

		.case-meta__val {{
			font-size: 0.9rem;
			font-weight: 700;
			color: #1e293b;
		}}

		.case-card__body {{ padding: 24px; }}

		.case-block {{ margin-bottom: 22px; }}
		.case-block:last-child {{ margin-bottom: 0; }}

		.case-block__title {{
			font-size: 0.78rem;
			font-weight: 800;
			text-transform: uppercase;
			letter-spacing: 0.06em;
			color: #64748b;
			margin-bottom: 8px;
		}}

		.case-block__body {{
			font-size: 0.92rem;
			line-height: 1.65;
			color: #1e293b;
		}}

		.case-steps {{
			width: 100%;
			border-collapse: collapse;
			font-size: 0.9rem;
		}}

		.case-steps th {{
			text-align: left;
			font-size: 0.72rem;
			font-weight: 800;
			text-transform: uppercase;
			letter-spacing: 0.05em;
			color: #64748b;
			background: #f8fafc;
			border-bottom: 1px solid var(--hub-border);
			padding: 8px 10px;
		}}

		.case-steps td {{
			vertical-align: top;
			border-bottom: 1px solid var(--hub-border);
			padding: 10px;
			color: #1e293b;
			line-height: 1.6;
		}}

		.case-steps__num {{
			width: 36px;
			text-align: center;
			font-family: var(--hub-mono);
			color: #64748b;
		}}

		/* Toast */
		.hub-toast {{
			position: fixed;
			bottom: 24px;
			right: 24px;
			background: #0f172a;
			color: #ffffff;
			padding: 10px 18px;
			border-radius: 8px;
			font-size: 0.85rem;
			font-weight: 600;
			box-shadow: 0 10px 25px rgba(0,0,0,0.2);
			opacity: 0;
			transform: translateY(10px);
			transition: all 0.25s ease;
			pointer-events: none;
			z-index: 9999;
		}}
		.hub-toast.show {{
			opacity: 1;
			transform: translateY(0);
		}}
	</style>
</head>
<body>
	<!-- ===== Global Site Navigation ===== -->
	<nav class="site-nav">
		<div class="site-nav__container">
			<a href="{d['link_home']}" class="site-nav__brand">
				<div class="site-nav__badge">AS</div>
				<div>
					<div class="site-nav__name">{d['nav_brand_name']}</div>
					<div class="site-nav__role">{d['nav_brand_role']}</div>
				</div>
			</a>

			<ul class="site-nav__menu">
				<li><a href="{d['link_home']}" class="site-nav__link">{d['nav_home']}</a></li>
				<li><a href="{d['link_portfolio']}" class="site-nav__link">{d['nav_portfolio']}</a></li>
				<li><a href="{d['link_resume']}" class="site-nav__link">{d['nav_resume']}</a></li>
				<li><a href="{d['link_docs']}" class="site-nav__link active">{d['nav_docs']}</a></li>
				<li><a href="{d['link_ai']}" class="site-nav__link">{d['nav_ai']}</a></li>
			</ul>

			<div class="site-nav__controls">
				<div class="lang-switch">
					<a href="docs-en.html" class="lang-btn {'active' if lang == 'en' else ''}">EN</a>
					<a href="docs.html" class="lang-btn {'active' if lang == 'ru' else ''}">RU</a>
					<a href="docs-ua.html" class="lang-btn {'active' if lang == 'ua' else ''}">UA</a>
				</div>
				<button class="site-nav__burger" aria-label="Toggle Menu">
					<i class="fas fa-bars"></i>
				</button>
			</div>
		</div>
	</nav>

	<div class="main-wrapper">
		<!-- Animated interactive particle web canvas -->
		<canvas id="particleWebCanvas"></canvas>
		<div class="container">
			<!-- Hero Section -->
			<div class="docs-hero">
				<div class="docs-badge"><i class="fas fa-file-contract"></i> {d['hero_badge']}</div>
				<h1>{d['hero_title']}</h1>
				<p>{d['hero_desc']}</p>
			</div>

			<!-- 3 Primary Tabs Navigation -->
			<div class="tabs-nav-bar">
				<button class="tab-nav-btn active" id="tabBtnBugs" data-target="sectionBugs">
					<i class="fas fa-bug"></i> {d['tab_bugs']} <span class="badge-count">{len(d['bugs'])}</span>
				</button>
				<button class="tab-nav-btn" id="tabBtnCases" data-target="sectionCases">
					<i class="fas fa-clipboard-check"></i> {d['tab_cases']} <span class="badge-count">{len(d['cases'])}</span>
				</button>
				<button class="tab-nav-btn" id="tabBtnPlans" data-target="sectionPlans">
					<i class="fas fa-tasks"></i> {d['tab_plans']} <span class="badge-count">{len(d['plans'])}</span>
				</button>
			</div>

			<!-- Section: BUG REPORTS -->
			<div class="tab-content-pane" id="sectionBugs">
				<div class="doc-showcase-layout">
					<!-- Left List -->
					<div class="sidebar-list" id="bugsList">
						{''.join([f'''
						<div class="sidebar-item {'active' if i == 0 else ''}" data-index="{i}">
							<div class="sidebar-item-header">
								<span class="sidebar-code">{b['code']}</span>
								<span class="tag-pill {'tag-crit' if 'Крит' in b['severity'] or 'Crit' in b['severity'] else ('tag-med' if 'Сред' in b['severity'] or 'Med' in b['severity'] else 'tag-high')}">{b['severity']}</span>
							</div>
							<div class="sidebar-title">{html.escape(b['title'])}</div>
							<div class="sidebar-meta">{b['project']}</div>
						</div>
						''' for i, b in enumerate(d['bugs'])])}
					</div>

					<!-- Right Detail Sheet -->
					<div class="detail-sheet" id="bugDetailSheet">
						<!-- Content rendered via JS -->
					</div>
				</div>
			</div>

			<!-- Section: TEST CASES -->
			<div class="tab-content-pane" id="sectionCases" style="display: none;">
				<div class="doc-showcase-layout">
					<div class="sidebar-list" id="casesList">
						{''.join([f'''
						<div class="sidebar-item {'active' if i == 0 else ''}" data-index="{i}">
							<div class="sidebar-item-header">
								<span class="sidebar-code">{c['code']}</span>
							</div>
							<div class="sidebar-title">{html.escape(c['title'])}</div>
							<div class="sidebar-meta">{c['project']}</div>
						</div>
						''' for i, c in enumerate(d['cases'])])}
					</div>
					<div class="detail-sheet" id="caseDetailSheet">
						<!-- Rendered via JS -->
					</div>
				</div>
			</div>

			<!-- Section: TEST PLANS -->
			<div class="tab-content-pane" id="sectionPlans" style="display: none;">
				<div class="doc-showcase-layout">
					<div class="sidebar-list" id="plansList">
						{''.join([f'''
						<div class="sidebar-item {'active' if i == 0 else ''}" data-index="{i}">
							<div class="sidebar-item-header">
								<span class="sidebar-code">{p['code']}</span>
								<span class="tag-pill tag-crit">{p['severity']}</span>
							</div>
							<div class="sidebar-title">{html.escape(p['title'])}</div>
							<div class="sidebar-meta">{p['project']}</div>
						</div>
						''' for i, p in enumerate(d['plans'])])}
					</div>
					<div class="detail-sheet" id="planDetailSheet">
						<!-- Rendered via JS -->
					</div>
				</div>
			</div>

		</div>
	</div>

	<!-- Toast -->
	<div class="hub-toast" id="toastMsg">{d['lbl_copied']}</div>

	<!-- ===== Modern Deep-Slate Footer ===== -->
	<footer class="site-footer">
		<div class="site-footer__container">
			<div class="site-footer__top">
				<div>
					<div class="site-footer__brand-title">{d['nav_brand_name']}</div>
					<div class="site-footer__brand-subtitle">Lead QA & AI Automation Engineer</div>
				</div>
				<div class="site-footer__contacts">
					<a href="mailto:aliyrd.com@gmail.com" class="site-footer__contact-pill">
						<i class="fas fa-envelope text-primary"></i> aliyrd.com@gmail.com
					</a>
					<a href="https://t.me/pranson01" target="_blank" class="site-footer__contact-pill">
						<i class="fab fa-telegram text-info"></i> @pranson01
					</a>
					<a href="https://www.youtube.com/@automation-field-notes/videos" target="_blank" class="site-footer__contact-pill">
						<i class="fab fa-youtube text-danger"></i> YouTube
					</a>
				</div>
			</div>
			<div class="site-footer__bottom">
				<div>&copy; 2026 {d['nav_brand_name']}. {d['footer_rights']}</div>
				<ul class="site-footer__nav">
					<li><a href="{d['link_home']}">{d['nav_home']}</a></li>
					<li><a href="{d['link_portfolio']}">{d['nav_portfolio']}</a></li>
					<li><a href="{d['link_resume']}">{d['nav_resume']}</a></li>
					<li><a href="{d['link_docs']}">{d['nav_docs']}</a></li>
					<li><a href="{d['link_ai']}">{d['nav_ai']}</a></li>
				</ul>
			</div>
		</div>
	</footer>

	<script>
		const HUB_DATA = {json.dumps(d, ensure_ascii=False)};

		document.addEventListener('DOMContentLoaded', () => {{
			// Tab switching (Bugs / Cases / Plans) with a ?tab= URL flag
			const tabBtns = document.querySelectorAll('.tab-nav-btn');
			const panes = document.querySelectorAll('.tab-content-pane');
			const VALID_TABS = ['bugs', 'cases', 'plans'];

			function tabFromUrl() {{
				const value = new URLSearchParams(window.location.search).get('tab');
				return VALID_TABS.includes(value) ? value : 'bugs';
			}}

			function activateTab(tab, updateUrl) {{
				const targetId = 'section' + tab.charAt(0).toUpperCase() + tab.slice(1);
				tabBtns.forEach(b => b.classList.toggle('active', b.getAttribute('data-target') === targetId));
				panes.forEach(p => p.style.display = (p.id === targetId ? 'block' : 'none'));
				if (updateUrl !== false) {{
					const url = new URL(window.location.href);
					url.searchParams.set('tab', tab);
					history.pushState({{ tab: tab }}, '', url.pathname + url.search + url.hash);
				}}
			}}

			tabBtns.forEach(btn => {{
				btn.addEventListener('click', () => {{
					const targetId = btn.getAttribute('data-target');
					activateTab(targetId.replace('section', '').toLowerCase(), true);
				}});
			}});

			window.addEventListener('popstate', () => activateTab(tabFromUrl(), false));
			activateTab(tabFromUrl(), false);

			function showToast(text) {{
				const t = document.getElementById('toastMsg');
				if (text) t.textContent = text;
				t.classList.add('show');
				setTimeout(() => t.classList.remove('show'), 2200);
			}}

			// Render Bug Detail
			function renderBug(idx) {{
				const b = HUB_DATA.bugs[idx];
				const container = document.getElementById('bugDetailSheet');
				if (!container || !b) return;

				document.querySelectorAll('#bugsList .sidebar-item').forEach((el, i) => {{
					el.classList.toggle('active', i === idx);
				}});

				let imageHtml = '';
				if (b.image) {{
					imageHtml = `
						<div class="evidence-img-wrap">
							<img src="${{b.image}}" class="evidence-img" alt="${{b.code}}" onclick="window.open(this.src)">
						</div>
						<p class="evidence-caption text-muted"><i class="fas fa-info-circle me-1"></i> ${{b.rich.image_caption || ''}}</p>
					`;
				}}

				let videoHtml = '';
				if (b.video) {{
					let jamLinkHtml = '';
					if (b.video_link) {{
						jamLinkHtml = ` · <a href="${{b.video_link}}" target="_blank" rel="noopener" class="fw-bold">${{b.video_link_label || 'Jam'}}</a>`;
					}}
					videoHtml = `
						<div class="evidence-video-wrap">
							<video class="evidence-video" controls preload="metadata" poster="${{b.video_poster || b.image || ''}}">
								<source src="${{b.video}}" type="video/mp4">
							</video>
						</div>
						<p class="evidence-caption text-muted"><i class="fas fa-video me-1"></i> ${{b.rich.video_caption || ''}}${{jamLinkHtml}}</p>
					`;
				}}

				let evidenceHtml = '';
				if (b.image || b.video) {{
					evidenceHtml = `
						<div class="sheet-section">
							<div class="sheet-section-title"><i class="fas fa-paperclip"></i> ${{HUB_DATA.lbl_evidence}}</div>
							<div class="evidence-card">
								${{videoHtml}}
								${{imageHtml}}
							</div>
						</div>
					`;
				}} else if (b.evidence_link) {{
					evidenceHtml = `
						<div class="sheet-section">
							<div class="sheet-section-title"><i class="fas fa-paperclip"></i> ${{HUB_DATA.lbl_evidence}}</div>
							<div class="evidence-card">
								<p class="mb-1"><i class="fas fa-external-link-alt me-1 text-primary"></i> <a href="${{b.evidence_link}}" target="_blank" rel="noopener" class="fw-bold">${{b.evidence_link}}</a></p>
								<p class="evidence-caption text-muted">${{b.rich.evidence_note || ''}}</p>
							</div>
						</div>
					`;
				}}

				container.innerHTML = `
					<div class="sheet-top-header">
						<div class="sheet-meta-tags">
							<span class="tag-pill tag-code" title="Click to copy ID" onclick="navigator.clipboard.writeText('${{b.code}}').then(() => showToast())">
								<i class="far fa-copy me-1"></i>${{b.code}}
							</span>
							<span class="tag-pill ${{b.severity.includes('Крит') || b.severity.includes('Crit') ? 'tag-crit' : (b.severity.includes('Сред') || b.severity.includes('Med') ? 'tag-med' : 'tag-high')}}">${{b.severity}}</span>
							<span class="tag-pill tag-status">${{b.status}}</span>
							<span class="tag-project">• ${{b.project}}</span>
						</div>
						<h2 class="sheet-title">${{b.title}}</h2>
					</div>
					<div class="sheet-body">
						<!-- Meta Fields Table -->
						<div class="meta-meta-table">
							<div class="meta-meta-cell">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_severity}}</span>
								<span class="meta-meta-val">${{b.severity}}</span>
							</div>
							<div class="meta-meta-cell">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_priority}}</span>
								<span class="meta-meta-val">${{b.priority}}</span>
							</div>
							<div class="meta-meta-cell">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_status}}</span>
								<span class="meta-meta-val">${{b.status}}</span>
							</div>
							<div class="meta-meta-cell" style="grid-column: 1 / -1;">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_env}}</span>
								<span class="meta-meta-val font-monospace">${{b.env}}</span>
							</div>
						</div>

						<!-- Description -->
						<div class="sheet-section">
							<div class="sheet-section-title"><i class="fas fa-align-left"></i> ${{HUB_DATA.lbl_description}}</div>
							<div class="sheet-desc-text rich-text">${{b.rich.description}}</div>
						</div>

						<!-- Steps to Reproduce -->
						<div class="sheet-section">
							<div class="sheet-section-title"><i class="fas fa-list-ol"></i> ${{HUB_DATA.lbl_steps}}</div>
							<ol class="meta-steps-list">
								${{b.steps.map((st, i) => `
									<li class="meta-step-row">
										<span class="meta-step-num">${{i + 1}}</span>
										<span class="rich-text">${{b.rich.steps[i] || st}}</span>
									</li>
								`).join('')}}
							</ol>
						</div>

						<!-- Results -->
						<div class="sheet-section">
							<div class="result-box result-box-actual">
								<div class="result-box-title"><i class="fas fa-times-circle"></i> ${{HUB_DATA.lbl_actual}}</div>
								<div class="rich-text">${{b.rich.actual}}</div>
							</div>
							<div class="result-box result-box-expected">
								<div class="result-box-title"><i class="fas fa-check-circle"></i> ${{HUB_DATA.lbl_expected}}</div>
								<div class="rich-text">${{b.rich.expected}}</div>
							</div>
						</div>

						${{evidenceHtml}}
					</div>
				`;
			}}

			// Click handler on bug items
			document.querySelectorAll('#bugsList .sidebar-item').forEach(item => {{
				item.addEventListener('click', () => {{
					const idx = parseInt(item.getAttribute('data-index'), 10);
					renderBug(idx);
				}});
			}});
			renderBug(0);

			// Render Cases
			function renderCase(idx) {{
				const c = HUB_DATA.cases[idx];
				const container = document.getElementById('caseDetailSheet');
				if (!container || !c) return;

				document.querySelectorAll('#casesList .sidebar-item').forEach((el, i) => {{
					el.classList.toggle('active', i === idx);
				}});

				const stepsRows = c.steps.map((st, i) => {{
					const rs = c.rich.steps[i] || {{}};
					const action = (typeof st === 'string') ? rs : (rs.action || st.action);
					const expected = (typeof st === 'string') ? '' : (rs.expected_result || st.expected_result);
					return '<tr><td class="case-steps__num">' + (i + 1) + '</td><td>' + action + '</td><td>' + (expected || '—') + '</td></tr>';
				}}).join('');

				let preconditionsHtml = '';
				if (c.preconditions) {{
					preconditionsHtml = '<section class="case-block"><h3 class="case-block__title">' + HUB_DATA.lbl_preconditions + '</h3><div class="case-block__body rich-text">' + c.rich.preconditions + '</div></section>';
				}}

				container.innerHTML = `
					<div class="case-card">
						<div class="case-card__head">
							<div class="case-card__meta">
								<span class="case-card__code" onclick="navigator.clipboard.writeText('${{c.code}}').then(() => showToast())"><i class="far fa-copy me-1"></i>${{c.code}}</span>
								<span class="case-card__suite">${{c.project}}</span>
							</div>
							<h2 class="case-card__title">${{c.title}}</h2>
						</div>
						<div class="case-meta">
							<div class="case-meta__cell">
								<span class="case-meta__lbl">${{HUB_DATA.lbl_priority}}</span>
								<span class="case-meta__val">${{c.priority}}</span>
							</div>
							<div class="case-meta__cell">
								<span class="case-meta__lbl">${{HUB_DATA.lbl_env}}</span>
								<span class="case-meta__val">${{c.env}}</span>
							</div>
						</div>
						<div class="case-card__body">
							<section class="case-block">
								<h3 class="case-block__title">${{HUB_DATA.lbl_case_description}}</h3>
								<div class="case-block__body rich-text">${{c.rich.description}}</div>
							</section>
							${{preconditionsHtml}}
							<section class="case-block">
								<h3 class="case-block__title">${{HUB_DATA.lbl_case_steps}}</h3>
								<table class="case-steps">
									<thead><tr><th class="case-steps__num">#</th><th>${{HUB_DATA.lbl_case_step}}</th><th>${{HUB_DATA.lbl_step_expected}}</th></tr></thead>
									<tbody>${{stepsRows}}</tbody>
								</table>
							</section>
						</div>
					</div>
				`;
			}}

			document.querySelectorAll('#casesList .sidebar-item').forEach(item => {{
				item.addEventListener('click', () => {{
					const idx = parseInt(item.getAttribute('data-index'), 10);
					renderCase(idx);
				}});
			}});
			renderCase(0);

			// Render Plans
			function renderPlan(idx) {{
				const p = HUB_DATA.plans[idx];
				const container = document.getElementById('planDetailSheet');
				if (!container || !p) return;

				document.querySelectorAll('#plansList .sidebar-item').forEach((el, i) => {{
					el.classList.toggle('active', i === idx);
				}});

				container.innerHTML = `
					<div class="sheet-top-header">
						<div class="sheet-meta-tags">
							<span class="tag-pill tag-code" onclick="navigator.clipboard.writeText('${{p.code}}').then(() => showToast())"><i class="far fa-copy me-1"></i>${{p.code}}</span>
							<span class="tag-pill tag-crit">${{p.severity}}</span>
							<span class="tag-pill tag-status">${{p.status}}</span>
							<span class="tag-project">• ${{p.project}}</span>
						</div>
						<h2 class="sheet-title">${{p.title}}</h2>
					</div>
					<div class="sheet-body">
						<div class="meta-meta-table">
							<div class="meta-meta-cell">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_severity}}</span>
								<span class="meta-meta-val">${{p.severity}}</span>
							</div>
							<div class="meta-meta-cell">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_priority}}</span>
								<span class="meta-meta-val">${{p.priority}}</span>
							</div>
							<div class="meta-meta-cell">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_status}}</span>
								<span class="meta-meta-val">${{p.status}}</span>
							</div>
							<div class="meta-meta-cell" style="grid-column: 1 / -1;">
								<span class="meta-meta-lbl">${{HUB_DATA.lbl_env}}</span>
								<span class="meta-meta-val font-monospace">${{p.env}}</span>
							</div>
						</div>
						<div class="sheet-section">
							<div class="sheet-section-title"><i class="fas fa-align-left"></i> ${{HUB_DATA.lbl_description}}</div>
							<div class="sheet-desc-text rich-text">${{p.rich.description}}</div>
						</div>
						<div class="sheet-section">
							<div class="sheet-section-title"><i class="fas fa-layer-group"></i> Phases & Scope</div>
							<ol class="meta-steps-list">
								${{p.steps.map((st, i) => `
									<li class="meta-step-row">
										<span class="meta-step-num">${{i + 1}}</span>
										<span class="rich-text">${{p.rich.steps[i] || st}}</span>
									</li>
								`).join('')}}
							</ol>
						</div>
						<div class="sheet-section">
							<div class="result-box result-box-actual">
								<div class="result-box-title"><i class="fas fa-award"></i> ${{HUB_DATA.lbl_actual}}</div>
								<div class="rich-text">${{p.rich.actual}}</div>
							</div>
							<div class="result-box result-box-expected">
								<div class="result-box-title"><i class="fas fa-check-circle"></i> ${{HUB_DATA.lbl_expected}}</div>
								<div class="rich-text">${{p.rich.expected}}</div>
							</div>
						</div>
					</div>
				`;
			}}

			document.querySelectorAll('#plansList .sidebar-item').forEach(item => {{
				item.addEventListener('click', () => {{
					const idx = parseInt(item.getAttribute('data-index'), 10);
					renderPlan(idx);
				}});
			}});
			renderPlan(0);

			// Burger
			const burger = document.querySelector('.site-nav__burger');
			const menu = document.querySelector('.site-nav__menu');
			if (burger && menu) {{
				burger.addEventListener('click', () => menu.classList.toggle('open'));
			}}

			// Moving Intertwined Particle Web Animation (Scoped strictly to main-wrapper)
			(function initParticleWeb() {{
				const canvas = document.getElementById('particleWebCanvas');
				if (!canvas) return;
				const ctx = canvas.getContext('2d');
				const wrapper = canvas.parentElement;

				let width, height;
				let particles = [];
				const particleCount = 85;
				const maxDistance = 150;

				function resize() {{
					const rect = wrapper.getBoundingClientRect();
					width = canvas.width = wrapper.scrollWidth || rect.width || window.innerWidth;
					height = canvas.height = wrapper.scrollHeight || rect.height || window.innerHeight;
				}}
				resize();
				window.addEventListener('resize', resize);
				setTimeout(resize, 200);
				setTimeout(resize, 1000);

				// Particle class
				class Particle {{
					constructor() {{
						this.x = Math.random() * (width || window.innerWidth);
						this.y = Math.random() * (height || window.innerHeight);
						this.vx = (Math.random() - 0.5) * 0.8;
						this.vy = (Math.random() - 0.5) * 0.8;
						this.radius = Math.random() * 2 + 1.8;
					}}
					update() {{
						this.x += this.vx;
						this.y += this.vy;

						if (this.x < 0) this.x = width;
						else if (this.x > width) this.x = 0;

						if (this.y < 0) this.y = height;
						else if (this.y > height) this.y = 0;
					}}
					draw() {{
						ctx.beginPath();
						ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
						ctx.fillStyle = '#2563eb';
						ctx.fill();
					}}
				}}

				for (let i = 0; i < particleCount; i++) {{
					particles.push(new Particle());
				}}

				// Mouse interaction
				let mouse = {{ x: null, y: null, radius: 180 }};
				window.addEventListener('mousemove', (e) => {{
					const rect = wrapper.getBoundingClientRect();
					mouse.x = e.clientX - rect.left;
					mouse.y = e.clientY - rect.top;
				}});
				window.addEventListener('mouseleave', () => {{
					mouse.x = null;
					mouse.y = null;
				}});

				function animate() {{
					ctx.clearRect(0, 0, width, height);

					// Connect lines between nearby particles
					for (let i = 0; i < particles.length; i++) {{
						for (let j = i + 1; j < particles.length; j++) {{
							const dx = particles[i].x - particles[j].x;
							const dy = particles[i].y - particles[j].y;
							const dist = Math.hypot(dx, dy);

							if (dist < maxDistance) {{
								const alpha = (1 - dist / maxDistance) * 0.35;
								ctx.beginPath();
								ctx.moveTo(particles[i].x, particles[i].y);
								ctx.lineTo(particles[j].x, particles[j].y);
								ctx.strokeStyle = `rgba(37, 99, 235, ${{alpha}})`;
								ctx.lineWidth = 1;
								ctx.stroke();
							}}
						}}
					}}

					// Connect lines to mouse cursor
					if (mouse.x !== null && mouse.y !== null) {{
						for (let i = 0; i < particles.length; i++) {{
							const dx = particles[i].x - mouse.x;
							const dy = particles[i].y - mouse.y;
							const dist = Math.hypot(dx, dy);

							if (dist < mouse.radius) {{
								const alpha = (1 - dist / mouse.radius) * 0.55;
								ctx.beginPath();
								ctx.moveTo(particles[i].x, particles[i].y);
								ctx.lineTo(mouse.x, mouse.y);
								ctx.strokeStyle = `rgba(29, 78, 216, ${{alpha}})`;
								ctx.lineWidth = 1.3;
								ctx.stroke();
							}}
						}}
					}}

					// Update & draw particles
					for (let i = 0; i < particles.length; i++) {{
						particles[i].update();
						particles[i].draw();
					}}

					requestAnimationFrame(animate);
				}}
				animate();
			}})();
		}});
	</script>
</body>
</html>'''

    return html_code


if __name__ == '__main__':
    for l, filename in [('ru', 'docs.html'), ('en', 'docs-en.html'), ('ua', 'docs-ua.html')]:
        code = build_page(l)
        target = os.path.join(base_dir, filename)
        with open(target, 'w', encoding='utf-8') as f:
            f.write(code)
        print(f"Generated {filename}: {len(code)} bytes")
