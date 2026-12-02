# -*- coding: utf-8 -*-
"""Localized copies of the Qase cases. Only wording changes; structure is preserved."""

QASE_CASES_RU = {
    80: {
        'project': 'POS-F01 — Блоттер',
        'title': '[POS-F01][POS-TC-001] Вкладки Open/Closed/All переключают видимый набор строк',
        'description': 'Модуль: POS\nФункция: POS-F01\nРиск: СРЕДНИЙ\nКритичность бизнеса: СРЕДНЯЯ\nСтатус автоматизации: ручной кандидат\nИсточник спецификации: docs/product/3.3-positions.md + docs/product/3.9-position-card-orders.md\nЦиклы тестирования: SMOKE,REGRESSION',
        'preconditions': 'QA-аккаунт авторизован на https://dev.app-ryochan.com (сборка dev, режим Paper). Никогда не подтверждать действия с реальными средствами.',
        'steps': [
            {'action': 'Открыть блоттер позиций', 'expected_result': 'Продолжать только если приложение принимает действие.'},
            {'action': 'Переключаться между вкладками Open, Closed и All', 'expected_result': 'Каждая вкладка показывает только свой набор строк; счётчики совпадают с отображаемыми строками.'}
        ]
    },
    85: {
        'project': 'POS-F02 — Открытие позиции',
        'title': '[POS-F02][POS-TC-006] Подтверждение превью открывает позицию с подтверждающей полосой',
        'description': 'Модуль: POS\nФункция: POS-F02\nРиск: ВЫСОКИЙ\nКритичность бизнеса: ВЫСОКАЯ\nСтатус автоматизации: ручной кандидат\nИсточник спецификации: docs/product/3.3-positions.md + docs/product/3.9-position-card-orders.md\nЦиклы тестирования: SMOKE,CRITICAL,REGRESSION',
        'preconditions': 'QA-аккаунт авторизован на https://dev.app-ryochan.com (сборка dev, режим Paper). Никогда не подтверждать действия с реальными средствами.',
        'steps': [
            {'action': 'Подтвердить превью позиции в режиме Paper mode', 'expected_result': 'Продолжать только если приложение принимает действие.'},
            {'action': 'Наблюдать чат и блоттер', 'expected_result': 'В чате появляется зелёная полоса «Position opened», а строка позиции появляется во вкладке Open блоттера.'}
        ]
    },
    403: {
        'project': 'POS-F02 — Открытие позиции',
        'title': '[POS-F02][POS-TC-020] Открытие Live-позиции на Base через сценарий в чате',
        'description': 'Модуль: POS\nФункция: POS-F02\nРиск: ВЫСОКИЙ\nКритичность бизнеса: ВЫСОКАЯ\nЦиклы тестирования: CRITICAL,REGRESSION\nСтатус автоматизации: ручной кандидат\nИсточник спецификации: docs/product (positions open flow)\n\nПроверить, что Live-позиция на Base открывается on-chain через сценарий превью в чате и появляется в Live-блоттере с entry/mark/SL/TP, соответствующими подтверждённой карточке.',
        'preconditions': 'QA-аккаунт авторизован на https://dev.app-ryochan.com (сборка dev, режим Live в чате). В кошельке небольшой баланс Base (нативная монета для gas + актив залога) — при необходимости пополнить перед прогоном. Подтверждать только внутри карточки превью позиции. Не использовать личные или производственные аккаунты.',
        'steps': [
            {'action': 'В режиме Live отправить: open long ETH $5 on Base, default levels', 'expected_result': 'Карточка превью отображается для Base с лестницей ENTRY/STOP/TP, размером и меткой режима Live'},
            {'action': 'Если карточка показывает Preview expired, нажать Get fresh quote, затем Approve & open', 'expected_result': 'Появляется полоса подтверждения «Position opened» с хешем транзакции Base'},
            {'action': 'Открыть /app/positions (Live) и проверить хеш в обозревателе Base', 'expected_result': 'Строка ETH/LONG/Base/LIVE присутствует с entry/mark/SL/TP, соответствующими подтверждённой карточке; on-chain состояние совпадает с чеком'}
        ]
    },
    405: {
        'project': 'POS-F02 — Открытие позиции',
        'title': '[POS-F02][POS-TC-022] Открытие Live-позиции на BNB Chain через сценарий в чате',
        'description': 'Модуль: POS\nФункция: POS-F02\nРиск: ВЫСОКИЙ\nКритичность бизнеса: ВЫСОКАЯ\nЦиклы тестирования: CRITICAL,REGRESSION\nСтатус автоматизации: ручной кандидат\nИсточник спецификации: docs/product (positions open flow)\n\nПроверить, что Live-позиция на BNB Chain открывается on-chain через сценарий превью в чате и появляется в Live-блоттере с entry/mark/SL/TP, соответствующими подтверждённой карточке.',
        'preconditions': 'QA-аккаунт авторизован на https://dev.app-ryochan.com (сборка dev, режим Live в чате). В кошельке небольшой баланс BNB Chain (нативная монета для gas + актив залога) — при необходимости пополнить перед прогоном. Подтверждать только внутри карточки превью позиции. Не использовать личные или производственные аккаунты.',
        'steps': [
            {'action': 'В режиме Live отправить: open long BNB $5 on BNB Chain, default levels', 'expected_result': 'Карточка превью отображается для BNB Chain с лестницей ENTRY/STOP/TP, размером и меткой режима Live'},
            {'action': 'Если карточка показывает Preview expired, нажать Get fresh quote, затем Approve & open', 'expected_result': 'Появляется полоса подтверждения «Position opened» с хешем транзакции BNB Chain'},
            {'action': 'Открыть /app/positions (Live) и проверить хеш в обозревателе BNB Chain', 'expected_result': 'Строка BNB/LONG/BNB Chain/LIVE присутствует с entry/mark/SL/TP, соответствующими подтверждённой карточке; on-chain состояние совпадает с чеком'}
        ]
    },
    381: {
        'project': 'SWP-F02 — Безопасность выполнения',
        'title': '[SWP-F02][SWP-TC-017] Очередь кошелька сериализует подтверждения, второй параллельный свап корректно истекает без дедлока',
        'description': 'Модуль: SWP\nФункция: SWP-F02\nРиск: ВЫСОКИЙ\nКритичность бизнеса: ВЫСОКАЯ\nЦиклы тестирования: SMOKE,REGRESSION\nСтатус автоматизации: ручной кандидат\nИсточник спецификации: docs/product/3.4-wallet-transfers.md (swap sections)\nРегрессионная связка: RYO-286 [WAL-38] кошелёк отклонял все новые свапы с WALLET_EXECUTION_BUSY, хотя ничего не выполнялось — busy должен означать, что операция действительно в полёте.\nБезопасность средств: требуется подтверждение — подтверждать только небольшие запланированные суммы; заранее профинансировать две свап-ноги (например, USDT на BSC). Актуализировано 2026-10-22 (dev, Live).',
        'preconditions': 'QA-аккаунт авторизован на https://dev.app-ryochan.com (сборка dev, режим Live в чате). Подтверждать только внутри карточки свапа. Не использовать личные или производственные аккаунты.',
        'steps': [
            {'action': 'Отправить первый запрос на свап, подтвердить его и сразу отправить второй независимый свап, подтвердив его карточку, пока первый ещё выполняется', 'expected_result': 'Второе действие либо ставится в очередь, либо корректно истекает с понятным сообщением (approval window elapsed / wallet busy); без сбоя, тихого丢弃 и зависшей карточки'},
            {'action': 'После завершения первого свапа отправить свежий запрос и подтвердить его', 'expected_result': 'Новый запрос принимается обычно — очередь очистилась'},
            {'action': 'Если новое подтверждение отклоняется с WALLET_EXECUTION_BUSY, а на странице кошелька и в Task Log нет ничего ожидающего', 'expected_result': 'Это дефект: зафиксировать trace id, состояние Task Log и время попытки перед отправкой отчёта'}
        ]
    },
    168: {
        'project': 'WAL-F02 — Депозит и отображение',
        'title': '[WAL-F02][WAL-TC-010] Адрес депозита одинаков для всех поддерживаемых сетей',
        'description': 'Модуль: WAL\nФункция: WAL-F02\nРиск: КРИТИЧЕСКИЙ\nКритичность бизнеса: КРИТИЧЕСКАЯ\nЦиклы тестирования: SMOKE,REGRESSION\nСтатус автоматизации: ручной кандидат\nИсточник спецификации: docs/product/3.4-wallet-transfers.md (wallet sections)',
        'preconditions': 'QA-аккаунт авторизован на https://dev.app-ryochan.com (сборка dev, вкладка Live на странице Wallet). Не использовать личные или производственные аккаунты.',
        'steps': [
            {'action': 'Открыть сценарий депозита и запомнить адрес, показанный для первой поддерживаемой сети', 'expected_result': 'Экран открывается'},
            {'action': 'Повторить для каждой другой сети, указанной в модальном окне депозита', 'expected_result': 'Адрес депозита одинаков во всех сетях; адреса для каждой сети не появляются.'},
            {'action': 'Сверить с карточкой кошелька агента в профиле', 'expected_result': 'Тот же адрес отображается везде.'}
        ]
    },
    99: {
        'project': 'WAL-F02 — Депозит и отображение',
        'title': '[WAL-F02][WAL-TC-007] Свап из пустого кошелька отклоняется с подсказкой пополнить баланс',
        'description': 'Модуль: WAL\nФункция: WAL-F02\nРиск: ВЫСОКИЙ\nКритичность бизнеса: ВЫСОКАЯ\nСтатус автоматизации: ручной кандидат\nИсточник спецификации: docs/product/3.4-wallet-transfers.md (wallet sections)\nЦиклы тестирования: CRITICAL,REGRESSION',
        'preconditions': 'QA-аккаунт (специальный пустой аккаунт, нулевые балансы) авторизован на https://dev.app-ryochan.com (сборка dev, вкладка Live). Требуется рабочий price feed. Не использовать личные или производственные аккаунты.',
        'steps': [
            {'action': 'Запросить свап, когда соответствующий баланс равен нулю', 'expected_result': 'Запрос на свап отправлен'},
            {'action': 'Наблюдать отказ', 'expected_result': 'Свап отклоняется с подсказкой сначала пополнить кошелёк; путь от котировки к выполнению не запускается.'}
        ]
    },
    264: {
        'project': 'MCP-F07 — Протокол, авторизация и лимиты',
        'title': '[MCP-F07][MCP-TC-011] initialize и tools/list возвращают ровно 6 задокументированных инструментов',
        'description': 'Модуль: MCP\nФункция: MCP-F07\nРиск: 2\nКритичность бизнеса: 2\nЦиклы тестирования: 1,3\nСтатус автоматизации: готово (API/Playwright)\nИсточник спецификации: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-011\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts',
        'preconditions': 'MCP API key (Bearer ryo_mcp_... с областью tools:read) и доступ к endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; сначала вызвать initialize с protocolVersion 2024-11-05). Инструменты вызываются через tools/call.',
        'steps': [
            {'action': 'Вызвать initialize с protocolVersion 2024-11-05', 'expected_result': 'сервер возвращает свои capabilities и версию протокола'},
            {'action': 'Вызвать tools/list', 'expected_result': 'возвращаются ровно 6 инструментов: market_overview, scan_market, analyze_token, deep_analysis, compare_tokens, monitor_market_sentiment_shift — каждый со схемой входных параметров'}
        ]
    },
    265: {
        'project': 'MCP-F07 — Протокол, авторизация и лимиты',
        'title': '[MCP-F07][MCP-TC-012] Неизвестный инструмент и ошибки инструментов возвращают корректные ошибки',
        'description': 'Модуль: MCP\nФункция: MCP-F07\nРиск: 2\nКритичность бизнеса: 2\nЦиклы тестирования: 3\nСтатус автоматизации: готово (API/Playwright)\nИсточник спецификации: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-012\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts',
        'preconditions': 'MCP API key (Bearer ryo_mcp_... с областью tools:read) и доступ к endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; сначала вызвать initialize с protocolVersion 2024-11-05). Инструменты вызываются через tools/call.',
        'steps': [
            {'action': 'Вызвать tools/call с неизвестным именем инструмента', 'expected_result': 'возвращается код ошибки JSON-RPC -32602 (invalid params)'},
            {'action': 'Симулировать отказ инструмента (ошибка вышестоящего сервиса)', 'expected_result': 'ответ содержит isError: true и trace_id для поддержки; частичный успех не объявляется'}
        ]
    },
    267: {
        'project': 'MCP-F07 — Протокол, авторизация и лимиты',
        'title': '[MCP-F07][MCP-TC-014] Запросы без валидного bearer-ключа отклоняются',
        'description': 'Модуль: MCP\nФункция: MCP-F07\nРиск: 2\nКритичность бизнеса: 2\nЦиклы тестирования: 3\nСтатус автоматизации: готово (API/Playwright)\nИсточник спецификации: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-014\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts',
        'preconditions': 'MCP API key (Bearer ryo_mcp_... с областью tools:read) и доступ к endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; сначала вызвать initialize с protocolVersion 2024-11-05). Инструменты вызываются через tools/call.',
        'steps': [
            {'action': 'Вызвать endpoint без заголовка Authorization', 'expected_result': 'запрос отклоняется (401 unauthorized)'},
            {'action': 'Вызвать с некорректным/просроченным ключом или с ключом без области tools:read', 'expected_result': 'запрос отклоняется, данные инструментов не возвращаются'}
        ]
    }
}

QASE_CASES_UA = {
    80: {
        'project': 'POS-F01 — Блоттер',
        'title': '[POS-F01][POS-TC-001] Вкладки Open/Closed/All перемикають видимий набір рядків',
        'description': 'Модуль: POS\nФункція: POS-F01\nРизик: СЕРЕДНІЙ\nКритичність бізнесу: СЕРЕДНЯ\nСтатус автоматизації: ручний кандидат\nДжерело специфікації: docs/product/3.3-positions.md + docs/product/3.9-position-card-orders.md\nЦикли тестування: SMOKE,REGRESSION',
        'preconditions': 'QA-акаунт авторизований на https://dev.app-ryochan.com (збірка dev, режим Paper). Ніколи не підтверджувати дії з реальними коштами.',
        'steps': [
            {'action': 'Відкрити блоттер позицій', 'expected_result': 'Продовжувати тільки якщо застосунок приймає дію.'},
            {'action': 'Перемикатися між вкладками Open, Closed і All', 'expected_result': 'Кожна вкладка показує тільки свій набір рядків; лічильники збігаються з рядками, що відображаються.'}
        ]
    },
    85: {
        'project': 'POS-F02 — Відкриття позиції',
        'title': '[POS-F02][POS-TC-006] Підтвердження прев’ю відкриває позицію з підтверджувальною смугою',
        'description': 'Модуль: POS\nФункція: POS-F02\nРизик: ВИСОКИЙ\nКритичність бізнесу: ВИСОКА\nСтатус автоматизації: ручний кандидат\nДжерело специфікації: docs/product/3.3-positions.md + docs/product/3.9-position-card-orders.md\nЦикли тестування: SMOKE,CRITICAL,REGRESSION',
        'preconditions': 'QA-акаунт авторизований на https://dev.app-ryochan.com (збірка dev, режим Paper). Ніколи не підтверджувати дії з реальними коштами.',
        'steps': [
            {'action': 'Підтвердити прев’ю позиції в режимі Paper mode', 'expected_result': 'Продовжувати тільки якщо застосунок приймає дію.'},
            {'action': 'Спостерігати чат і блоттер', 'expected_result': 'У чаті з’являється зелена смуга «Position opened», а рядок позиції з’являється у вкладці Open блоттера.'}
        ]
    },
    403: {
        'project': 'POS-F02 — Відкриття позиції',
        'title': '[POS-F02][POS-TC-020] Відкриття Live-позиції на Base через сценарій у чаті',
        'description': 'Модуль: POS\nФункція: POS-F02\nРизик: ВИСОКИЙ\nКритичність бізнесу: ВИСОКА\nЦикли тестування: CRITICAL,REGRESSION\nСтатус автоматизації: ручний кандидат\nДжерело специфікації: docs/product (positions open flow)\n\nПеревірити, що Live-позиція на Base відкривається on-chain через сценарій прев’ю в чаті й з’являється у Live-блоттері з entry/mark/SL/TP, що відповідають підтвердженій картці.',
        'preconditions': 'QA-акаунт авторизований на https://dev.app-ryochan.com (збірка dev, режим Live у чаті). У гаманці невеликий баланс Base (рідна монета для gas + актив застави) — за потреби поповнити перед прогоном. Підтверджувати тільки всередині картки прев’ю позиції. Не використовувати особисті або виробничі акаунти.',
        'steps': [
            {'action': 'У режимі Live надіслати: open long ETH $5 on Base, default levels', 'expected_result': 'Картка прев’ю відображається для Base з драбиною ENTRY/STOP/TP, розміром і міткою режиму Live'},
            {'action': 'Якщо картка показує Preview expired, натиснути Get fresh quote, потім Approve & open', 'expected_result': 'З’являється смуга підтвердження «Position opened» із хешем транзакції Base'},
            {'action': 'Відкрити /app/positions (Live) і перевірити хеш у провіднику Base', 'expected_result': 'Рядок ETH/LONG/Base/LIVE присутній з entry/mark/SL/TP, що відповідають підтвердженій картці; on-chain стан збігається з чеком'}
        ]
    },
    405: {
        'project': 'POS-F02 — Відкриття позиції',
        'title': '[POS-F02][POS-TC-022] Відкриття Live-позиції на BNB Chain через сценарій у чаті',
        'description': 'Модуль: POS\nФункція: POS-F02\nРизик: ВИСОКИЙ\nКритичність бізнесу: ВИСОКА\nЦикли тестування: CRITICAL,REGRESSION\nСтатус автоматизації: ручний кандидат\nДжерело специфікації: docs/product (positions open flow)\n\nПеревірити, що Live-позиція на BNB Chain відкривається on-chain через сценарій прев’ю в чаті й з’являється у Live-блоттері з entry/mark/SL/TP, що відповідають підтвердженій картці.',
        'preconditions': 'QA-акаунт авторизований на https://dev.app-ryochan.com (збірка dev, режим Live у чаті). У гаманці невеликий баланс BNB Chain (рідна монета для gas + актив застави) — за потреби поповнити перед прогоном. Підтверджувати тільки всередині картки прев’ю позиції. Не використовувати особисті або виробничі акаунти.',
        'steps': [
            {'action': 'У режимі Live надіслати: open long BNB $5 on BNB Chain, default levels', 'expected_result': 'Картка прев’ю відображається для BNB Chain з драбиною ENTRY/STOP/TP, розміром і міткою режиму Live'},
            {'action': 'Якщо картка показує Preview expired, натиснути Get fresh quote, потім Approve & open', 'expected_result': 'З’являється смуга підтвердження «Position opened» із хешем транзакції BNB Chain'},
            {'action': 'Відкрити /app/positions (Live) і перевірити хеш у провіднику BNB Chain', 'expected_result': 'Рядок BNB/LONG/BNB Chain/LIVE присутній з entry/mark/SL/TP, що відповідають підтвердженій картці; on-chain стан збігається з чеком'}
        ]
    },
    381: {
        'project': 'SWP-F02 — Безпека виконання',
        'title': '[SWP-F02][SWP-TC-017] Черга гаманця серіалізує підтвердження, другий паралельний свап коректно спливає без дедлоку',
        'description': 'Модуль: SWP\nФункція: SWP-F02\nРизик: ВИСОКИЙ\nКритичність бізнесу: ВИСОКА\nЦикли тестування: SMOKE,REGRESSION\nСтатус автоматизації: ручний кандидат\nДжерело специфікації: docs/product/3.4-wallet-transfers.md (swap sections)\nРегресійний зв’язок: RYO-286 [WAL-38] гаманець відхиляв усі нові свапи з WALLET_EXECUTION_BUSY, хоч нічого не виконувалося — busy має означати, що операція справді в польоті.\nБезпека коштів: потрібне підтвердження — підтверджувати лише невеликі заплановані суми; заздалегідь профінансувати дві свап-ноги (наприклад, USDT на BSC). Актуалізовано 2026-10-22 (dev, Live).',
        'preconditions': 'QA-акаунт авторизований на https://dev.app-ryochan.com (збірка dev, режим Live у чаті). Підтверджувати тільки всередині картки свапа. Не використовувати особисті або виробничі акаунти.',
        'steps': [
            {'action': 'Надіслати перший запит на свап, підтвердити його й одразу надіслати другий незалежний свап, підтвердивши його картку, поки перший ще виконується', 'expected_result': 'Друга дія або стає в чергу, або коректно спливає з зрозумілим повідомленням (approval window elapsed / wallet busy); без збою, тихого скидання й завислої картки'},
            {'action': 'Після завершення першого свапа надіслати свіжий запит і підтвердити його', 'expected_result': 'Новий запит приймається звично — чергу очищено'},
            {'action': 'Якщо нове підтвердження відхиляється з WALLET_EXECUTION_BUSY, а на сторінці гаманця й у Task Log нічого немає', 'expected_result': 'Це дефект: зафіксувати trace id, стан Task Log і час спроби перед надсиланням звіту'}
        ]
    },
    168: {
        'project': 'WAL-F02 — Депозит і відображення',
        'title': '[WAL-F02][WAL-TC-010] Адреса депозиту однакова для всіх підтримуваних мереж',
        'description': 'Модуль: WAL\nФункція: WAL-F02\nРизик: КРИТИЧНИЙ\nКритичність бізнесу: КРИТИЧНА\nЦикли тестування: SMOKE,REGRESSION\nСтатус автоматизації: ручний кандидат\nДжерело специфікації: docs/product/3.4-wallet-transfers.md (wallet sections)',
        'preconditions': 'QA-акаунт авторизований на https://dev.app-ryochan.com (збірка dev, вкладка Live на сторінці Wallet). Не використовувати особисті або виробничі акаунти.',
        'steps': [
            {'action': 'Відкрити сценарій депозиту й запам’ятати адресу, показану для першої підтримуваної мережі', 'expected_result': 'Екран відкривається'},
            {'action': 'Повторити для кожної іншої мережі, зазначеної в модальному вікні депозиту', 'expected_result': 'Адреса депозиту однакова в усіх мережах; адреси для кожної мережі не з’являються.'},
            {'action': 'Звірити з карткою гаманця агента в профілі', 'expected_result': 'Та сама адреса відображається скрізь.'}
        ]
    },
    99: {
        'project': 'WAL-F02 — Депозит і відображення',
        'title': '[WAL-F02][WAL-TC-007] Свап із порожнього гаманця відхиляється з підказкою поповнити баланс',
        'description': 'Модуль: WAL\nФункція: WAL-F02\nРизик: ВИСОКИЙ\nКритичність бізнесу: ВИСОКА\nСтатус автоматизації: ручний кандидат\nДжерело специфікації: docs/product/3.4-wallet-transfers.md (wallet sections)\nЦикли тестування: CRITICAL,REGRESSION',
        'preconditions': 'QA-акаунт (окремий порожній акаунт, нульові баланси) авторизований на https://dev.app-ryochan.com (збірка dev, вкладка Live). Потрібен працюючий price feed. Не використовувати особисті або виробничі акаунти.',
        'steps': [
            {'action': 'Запитати свап, коли відповідний баланс дорівнює нулю', 'expected_result': 'Запит на свап надіслано'},
            {'action': 'Спостерігати відмову', 'expected_result': 'Свап відхиляється з підказкою спочатку поповнити гаманець; шлях від котирування до виконання не запускається.'}
        ]
    },
    264: {
        'project': 'MCP-F07 — Протокол, авторизація та ліміти',
        'title': '[MCP-F07][MCP-TC-011] initialize та tools/list повертають рівно 6 задокументованих інструментів',
        'description': 'Модуль: MCP\nФункція: MCP-F07\nРизик: 2\nКритичність бізнесу: 2\nЦикли тестування: 1,3\nСтатус автоматизації: готово (API/Playwright)\nДжерело специфікації: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-011\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts',
        'preconditions': 'MCP API key (Bearer ryo_mcp_... з область tools:read) і доступ до endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; спочатку викликати initialize з protocolVersion 2024-11-05). Інструменти викликаються через tools/call.',
        'steps': [
            {'action': 'Викликати initialize з protocolVersion 2024-11-05', 'expected_result': 'сервер повертає свої capabilities і версію протоколу'},
            {'action': 'Викликати tools/list', 'expected_result': 'повертається рівно 6 інструментів: market_overview, scan_market, analyze_token, deep_analysis, compare_tokens, monitor_market_sentiment_shift — кожен зі схемою вхідних параметрів'}
        ]
    },
    265: {
        'project': 'MCP-F07 — Протокол, авторизація та ліміти',
        'title': '[MCP-F07][MCP-TC-012] Невідомий інструмент і помилки інструментів повертають коректні помилки',
        'description': 'Модуль: MCP\nФункція: MCP-F07\nРизик: 2\nКритичність бізнесу: 2\nЦикли тестування: 3\nСтатус автоматизації: готово (API/Playwright)\nДжерело специфікації: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-012\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts',
        'preconditions': 'MCP API key (Bearer ryo_mcp_... з область tools:read) і доступ до endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; спочатку викликати initialize з protocolVersion 2024-11-05). Інструменти викликаються через tools/call.',
        'steps': [
            {'action': 'Викликати tools/call із невідомим іменем інструмента', 'expected_result': 'повертається код помилки JSON-RPC -32602 (invalid params)'},
            {'action': 'Симулювати відмову інструмента (помилка вищого сервісу)', 'expected_result': 'відповідь містить isError: true та trace_id для підтримки; часткового успіху не оголошується'}
        ]
    },
    267: {
        'project': 'MCP-F07 — Протокол, авторизація та ліміти',
        'title': '[MCP-F07][MCP-TC-014] Запити без валідного bearer-ключа відхиляються',
        'description': 'Модуль: MCP\nФункція: MCP-F07\nРизик: 2\nКритичність бізнесу: 2\nЦикли тестування: 3\nСтатус автоматизації: готово (API/Playwright)\nДжерело специфікації: docs/product/8-mcp-integrations.md\nAutomation ID: MCP-TC-014\nAutomation Path: tests/mcp/MCP-F07-protocol.spec.ts',
        'preconditions': 'MCP API key (Bearer ryo_mcp_... з область tools:read) і доступ до endpoint https://dev.app-ryochan.com/api/mcp (JSON-RPC 2.0; спочатку викликати initialize з protocolVersion 2024-11-05). Інструменти викликаються через tools/call.',
        'steps': [
            {'action': 'Викликати endpoint без заголовка Authorization', 'expected_result': 'запит відхиляється (401 unauthorized)'},
            {'action': 'Викликати з некоректним/простроченим ключем або з ключем без області tools:read', 'expected_result': 'запит відхиляється, дані інструментів не повертаються'}
        ]
    }
}
