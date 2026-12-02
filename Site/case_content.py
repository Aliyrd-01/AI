# -*- coding: utf-8 -*-
"""Readable presentation text for the RYO test cases.

The original Qase fields stay in generate_docs.py / case_translations.py;
this module only replaces the wording shown on the site.
"""

CASE_CONTENT = {
    'en': {
        80: {
            'description': "Checks that the positions blotter splits rows by status correctly: Open shows only open positions, Closed shows only closed ones, and All shows both. The counters on each tab must match the number of rows actually displayed.",
            'steps': [
                {'action': "Open the Positions section (blotter).", 'expected_result': "The positions table opens with the Open, Closed and All tabs."},
                {'action': "Switch between Open, Closed and All.", 'expected_result': "Each tab shows only its own rows; the counter matches the number of positions displayed."},
            ],
        },
        85: {
            'description': "Covers the main position-opening flow in Paper mode: after the preview card is approved, the position must open, a confirmation must appear in chat, and the new row must show up in the blotter.",
            'steps': [
                {'action': "Request a position in chat and wait for the preview card.", 'expected_result': "The preview card appears with the position parameters and the Approve & open button."},
                {'action': "Click Approve & open in Paper mode.", 'expected_result': "A green \"Position opened\" strip appears in chat."},
                {'action': "Open the blotter (Open tab).", 'expected_result': "The new position is listed among open positions with the parameters from the approved card."},
            ],
        },
        403: {
            'description': "Covers the full Live flow for opening a position on Base through chat: from the preview card to the on-chain confirmation and the row in the Live blotter.",
            'steps': [
                {'action': "In Live mode send: open long ETH $5 on Base, default levels.", 'expected_result': "The preview card is scoped to Base and shows the ENTRY/STOP/TP ladder, position size and the Live mode pill."},
                {'action': "If the card shows Preview expired, click Get fresh quote, then Approve & open.", 'expected_result': "The Position opened confirmation appears with the Base transaction hash."},
                {'action': "Open /app/positions (Live) and verify the hash in the Base explorer.", 'expected_result': "The ETH/LONG/Base/LIVE row is present; entry, mark, SL and TP match the approved card, and the on-chain state matches the receipt."},
            ],
        },
        405: {
            'description': "Covers the full Live flow for opening a position on BNB Chain through chat: from the preview card to the on-chain confirmation and the row in the Live blotter.",
            'steps': [
                {'action': "In Live mode send: open long BNB $5 on BNB Chain, default levels.", 'expected_result': "The preview card is scoped to BNB Chain and shows the ENTRY/STOP/TP ladder, position size and the Live mode pill."},
                {'action': "If the card shows Preview expired, click Get fresh quote, then Approve & open.", 'expected_result': "The Position opened confirmation appears with the BNB Chain transaction hash."},
                {'action': "Open /app/positions (Live) and verify the hash in the BNB Chain explorer.", 'expected_result': "The BNB/LONG/BNB Chain/LIVE row is present; entry, mark, SL and TP match the approved card, and the on-chain state matches the receipt."},
            ],
        },
        381: {
            'description': "Checks that the wallet does not lose or block concurrent actions: while the first swap is executing, a second swap must either queue or expire cleanly with a readable message. Once the first swap settles, the queue must clear.",
            'steps': [
                {'action': "Send the first swap, approve it, then immediately send a second independent swap and approve its card while the first is still executing.", 'expected_result': "The second action is either queued or expires cleanly with a readable message (approval window elapsed / wallet busy); there is no crash, silent drop or stuck card."},
                {'action': "After the first swap settles, send a fresh swap and approve it.", 'expected_result': "The new request is accepted normally - the queue has cleared."},
                {'action': "If a new swap is rejected with WALLET_EXECUTION_BUSY while the wallet page and Task Log show nothing pending.", 'expected_result': "This is a defect: record the trace id, Task Log state and attempt time before reporting."},
            ],
        },
        168: {
            'description': "Checks that deposits use a single address for every supported network: the user must not receive different addresses per chain. The same address must also match the wallet card in the profile.",
            'steps': [
                {'action': "Open the deposit modal and note the address for the first supported network.", 'expected_result': "The deposit modal opens and shows an address."},
                {'action': "Check the address for every other network listed in the deposit modal.", 'expected_result': "The deposit address is identical on every network; no per-chain addresses appear."},
                {'action': "Compare it with the agent wallet card in the profile.", 'expected_result': "The same address is shown everywhere."},
            ],
        },
        99: {
            'description': "Checks how a swap is handled with a zero balance: the app must refuse immediately and ask the user to fund the wallet, without showing a fabricated quote or starting execution.",
            'steps': [
                {'action': "Request a swap while the relevant balance is zero.", 'expected_result': "The swap request is submitted."},
                {'action': "Wait for the app response.", 'expected_result': "The swap is refused with guidance to fund the wallet first; ESTIMATED RECEIVE shows a dash, and no quote-to-execution path starts."},
            ],
        },
        264: {
            'description': "Checks that the MCP server completes initialization and exposes exactly the six tools documented in the spec, each with a valid input schema.",
            'steps': [
                {'action': "Call initialize with protocolVersion 2024-11-05.", 'expected_result': "The server responds with its capabilities and protocol version."},
                {'action': "Call tools/list.", 'expected_result': "Exactly six tools are listed: market_overview, scan_market, analyze_token, deep_analysis, compare_tokens, monitor_market_sentiment_shift, each with its input schema."},
            ],
        },
        265: {
            'description': "Checks MCP error handling: an unknown tool must return JSON-RPC -32602, while a tool failure must return isError: true with a trace_id and no false partial success.",
            'steps': [
                {'action': "Call tools/call with an unknown tool name.", 'expected_result': "JSON-RPC error -32602 (invalid params) is returned."},
                {'action': "Force a tool failure (upstream error).", 'expected_result': "The response carries isError: true together with a trace_id for support; no partial success is claimed."},
            ],
        },
        267: {
            'description': "Checks MCP endpoint protection: requests without Authorization, with a malformed or expired key, or without the tools:read scope must be rejected without returning tool data.",
            'steps': [
                {'action': "Call the endpoint with no Authorization header.", 'expected_result': "The request is rejected with 401 Unauthorized."},
                {'action': "Call with a malformed or expired key, or a key without the tools:read scope.", 'expected_result': "The request is rejected and no tool data is returned."},
            ],
        },
    },
    'ru': {
        80: {
            'description': "Проверяем, что блоттер — таблица позиций — корректно делит строки по статусу: во вкладке Open только открытые позиции, в Closed только закрытые, в All все. Счётчики на вкладках должны совпадать с фактическим количеством отображаемых строк.",
            'steps': [
                {'action': "Открыть раздел Positions (блоттер).", 'expected_result': "Открывается таблица позиций с вкладками Open, Closed и All."},
                {'action': "Переключить вкладки Open, Closed и All.", 'expected_result': "Каждая вкладка показывает только свои строки; счётчик совпадает с количеством отображаемых позиций."},
            ],
        },
        85: {
            'description': "Проверяем основной сценарий открытия позиции в Paper-режиме: после подтверждения карточки превью позиция должна открыться, в чате появиться подтверждение, а новая строка — в блоттере.",
            'steps': [
                {'action': "Запросить позицию в чате и дождаться карточки превью.", 'expected_result': "Появляется карточка превью с параметрами позиции и кнопкой Approve & open."},
                {'action': "Нажать Approve & open в Paper-режиме.", 'expected_result': "В чате появляется зелёная полоса «Position opened»."},
                {'action': "Открыть блоттер (вкладка Open).", 'expected_result': "Новая позиция отображается среди открытых с параметрами из подтверждённой карточки."},
            ],
        },
        403: {
            'description': "Проверяем полный Live-сценарий открытия позиции на Base через чат: от карточки превью до on-chain подтверждения и появления строки в Live-блоттере.",
            'steps': [
                {'action': "В Live-режиме отправить в чат: open long ETH $5 on Base, default levels.", 'expected_result': "Карточка превью ограничена сетью Base: видны ENTRY/STOP/TP, размер позиции и метка Live."},
                {'action': "Если карточка показывает Preview expired — нажать Get fresh quote, затем Approve & open.", 'expected_result': "Появляется подтверждение «Position opened» с хешем транзакции Base."},
                {'action': "Открыть /app/positions (Live) и проверить хеш в Base explorer.", 'expected_result': "Строка ETH/LONG/Base/LIVE присутствует; entry, mark, SL и TP совпадают с подтверждённой карточкой, on-chain состояние совпадает с чеком."},
            ],
        },
        405: {
            'description': "Проверяем полный Live-сценарий открытия позиции на BNB Chain через чат: от карточки превью до on-chain подтверждения и появления строки в Live-блоттере.",
            'steps': [
                {'action': "В Live-режиме отправить в чат: open long BNB $5 on BNB Chain, default levels.", 'expected_result': "Карточка превью ограничена сетью BNB Chain: видны ENTRY/STOP/TP, размер позиции и метка Live."},
                {'action': "Если карточка показывает Preview expired — нажать Get fresh quote, затем Approve & open.", 'expected_result': "Появляется подтверждение «Position opened» с хешем транзакции BNB Chain."},
                {'action': "Открыть /app/positions (Live) и проверить хеш в BNB Chain explorer.", 'expected_result': "Строка BNB/LONG/BNB Chain/LIVE присутствует; entry, mark, SL и TP совпадают с подтверждённой карточкой, on-chain состояние совпадает с чеком."},
            ],
        },
        381: {
            'description': "Проверяем, что кошелёк не теряет и не блокирует параллельные действия: пока первый свап выполняется, второй должен либо встать в очередь, либо корректно истечь с понятным сообщением. После завершения первого свапа очередь должна очищаться.",
            'steps': [
                {'action': "Отправить первый свап, подтвердить его и сразу отправить второй независимый свап, подтвердив карточку, пока первый ещё выполняется.", 'expected_result': "Второе действие либо встаёт в очередь, либо корректно истекает с сообщением (approval window elapsed / wallet busy). Нет падения, тихой потери или зависшей карточки."},
                {'action': "После завершения первого свапа отправить новый свап и подтвердить его.", 'expected_result': "Запрос принимается штатно — очередь очищена."},
                {'action': "Если новый свап отклонён с WALLET_EXECUTION_BUSY, хотя в кошельке и Task Log ничего не выполняется.", 'expected_result': "Это дефект: зафиксировать trace id, состояние Task Log и время попытки перед отправкой отчёта."},
            ],
        },
        168: {
            'description': "Проверяем, что для депозита используется один адрес на все поддерживаемые сети: пользователь не должен получать разные адреса для разных сетей. Этот же адрес должен совпадать с адресом в карточке кошелька в профиле.",
            'steps': [
                {'action': "Открыть окно депозита и записать адрес для первой поддерживаемой сети.", 'expected_result': "Окно депозита открывается и показывает адрес."},
                {'action': "Проверить адрес для каждой другой сети в окне депозита.", 'expected_result': "Адрес депозита одинаков для всех сетей; отдельные адреса по сетям не появляются."},
                {'action': "Сверить адрес с карточкой кошелька агента в профиле.", 'expected_result': "Везде отображается один и тот же адрес."},
            ],
        },
        99: {
            'description': "Проверяем обработку свапа при нулевом балансе: приложение должно сразу отказать и предложить пополнить кошелёк, не показывая фиктивную котировку и не запуская выполнение.",
            'steps': [
                {'action': "Запросить свап, когда соответствующий баланс равен нулю.", 'expected_result': "Запрос на свап отправлен."},
                {'action': "Дождаться ответа приложения.", 'expected_result': "Свап отклонён с подсказкой пополнить кошелёк; ESTIMATED RECEIVE показывает прочерк, выполнение не запускается."},
            ],
        },
        264: {
            'description': "Проверяем, что MCP-сервер корректно проходит инициализацию и публикует ровно 6 инструментов из документации, каждый с валидной схемой входных параметров.",
            'steps': [
                {'action': "Вызвать initialize с protocolVersion 2024-11-05.", 'expected_result': "Сервер возвращает capabilities и версию протокола."},
                {'action': "Вызвать tools/list.", 'expected_result': "Ровно 6 инструментов: market_overview, scan_market, analyze_token, deep_analysis, compare_tokens, monitor_market_sentiment_shift — каждый со схемой входных параметров."},
            ],
        },
        265: {
            'description': "Проверяем обработку ошибок MCP: неизвестный инструмент должен возвращать JSON-RPC -32602, а сбой инструмента — isError: true и trace_id без ложного частичного успеха.",
            'steps': [
                {'action': "Вызвать tools/call с несуществующим именем инструмента.", 'expected_result': "Возвращается ошибка JSON-RPC -32602 (invalid params)."},
                {'action': "Спровоцировать сбой инструмента (ошибка upstream).", 'expected_result': "Ответ содержит isError: true и trace_id для поддержки; частичный успех не заявляется."},
            ],
        },
        267: {
            'description': "Проверяем защиту MCP-эндпоинта: запросы без Authorization, с некорректным или просроченным ключом либо без scope tools:read должны отклоняться без возврата данных инструментов.",
            'steps': [
                {'action': "Вызвать endpoint без заголовка Authorization.", 'expected_result': "Запрос отклонён с 401 Unauthorized."},
                {'action': "Вызвать с некорректным или просроченным ключом либо с ключом без scope tools:read.", 'expected_result': "Запрос отклонён, данные инструментов не возвращаются."},
            ],
        },
    },
    'ua': {
        80: {
            'description': "Перевіряємо, що блоттер — таблиця позицій — коректно розділяє рядки за статусом: у вкладці Open лише відкриті позиції, у Closed лише закриті, у All усі. Лічильники на вкладках мають збігатися з фактичною кількістю рядків.",
            'steps': [
                {'action': "Відкрити розділ Positions (блоттер).", 'expected_result': "Відкривається таблиця позицій із вкладками Open, Closed і All."},
                {'action': "Перемкнути вкладки Open, Closed і All.", 'expected_result': "Кожна вкладка показує лише свої рядки; лічильник збігається з кількістю відображених позицій."},
            ],
        },
        85: {
            'description': "Перевіряємо основний сценарій відкриття позиції в Paper-режимі: після підтвердження картки прев’ю позиція має відкритися, у чаті з’явитися підтвердження, а новий рядок — у блоттері.",
            'steps': [
                {'action': "Запросити позицію в чаті та дочекатися картки прев’ю.", 'expected_result': "З’являється картка прев’ю з параметрами позиції та кнопкою Approve & open."},
                {'action': "Натиснути Approve & open у Paper-режимі.", 'expected_result': "У чаті з’являється зелена смуга «Position opened»."},
                {'action': "Відкрити блоттер (вкладка Open).", 'expected_result': "Нова позиція відображається серед відкритих із параметрами з підтвердженої картки."},
            ],
        },
        403: {
            'description': "Перевіряємо повний Live-сценарій відкриття позиції на Base через чат: від картки прев’ю до on-chain підтвердження та появи рядка в Live-блоттері.",
            'steps': [
                {'action': "У Live-режимі надіслати в чат: open long ETH $5 on Base, default levels.", 'expected_result': "Картка прев’ю обмежена мережею Base: видно ENTRY/STOP/TP, розмір позиції та мітку Live."},
                {'action': "Якщо картка показує Preview expired — натиснути Get fresh quote, потім Approve & open.", 'expected_result': "З’являється підтвердження «Position opened» із хешем транзакції Base."},
                {'action': "Відкрити /app/positions (Live) і перевірити хеш у Base explorer.", 'expected_result': "Рядок ETH/LONG/Base/LIVE присутній; entry, mark, SL і TP збігаються з підтвердженою карткою, on-chain стан збігається з чеком."},
            ],
        },
        405: {
            'description': "Перевіряємо повний Live-сценарій відкриття позиції на BNB Chain через чат: від картки прев’ю до on-chain підтвердження та появи рядка в Live-блоттері.",
            'steps': [
                {'action': "У Live-режимі надіслати в чат: open long BNB $5 on BNB Chain, default levels.", 'expected_result': "Картка прев’ю обмежена мережею BNB Chain: видно ENTRY/STOP/TP, розмір позиції та мітку Live."},
                {'action': "Якщо картка показує Preview expired — натиснути Get fresh quote, потім Approve & open.", 'expected_result': "З’являється підтвердження «Position opened» із хешем транзакції BNB Chain."},
                {'action': "Відкрити /app/positions (Live) і перевірити хеш у BNB Chain explorer.", 'expected_result': "Рядок BNB/LONG/BNB Chain/LIVE присутній; entry, mark, SL і TP збігаються з підтвердженою карткою, on-chain стан збігається з чеком."},
            ],
        },
        381: {
            'description': "Перевіряємо, що гаманець не втрачає і не блокує паралельні дії: поки перший свап виконується, другий має або стати в чергу, або коректно спливти зі зрозумілим повідомленням. Після завершення першого свапу черга має очиститися.",
            'steps': [
                {'action': "Надіслати перший свап, підтвердити його й одразу надіслати другий незалежний свап, підтвердивши картку, поки перший ще виконується.", 'expected_result': "Друга дія або стає в чергу, або коректно спливає з повідомленням (approval window elapsed / wallet busy). Немає збою, тихої втрати чи завислої картки."},
                {'action': "Після завершення першого свапу надіслати новий свап і підтвердити його.", 'expected_result': "Запит приймається штатно — чергу очищено."},
                {'action': "Якщо новий свап відхилено з WALLET_EXECUTION_BUSY, хоча в гаманці й Task Log нічого не виконується.", 'expected_result': "Це дефект: зафіксувати trace id, стан Task Log і час спроби перед надсиланням звіту."},
            ],
        },
        168: {
            'description': "Перевіряємо, що для депозиту використовується одна адреса для всіх підтримуваних мереж: користувач не повинен отримувати різні адреси для різних мереж. Ця сама адреса має збігатися з адресою в картці гаманця в профілі.",
            'steps': [
                {'action': "Відкрити вікно депозиту й записати адресу для першої підтримуваної мережі.", 'expected_result': "Вікно депозиту відкривається й показує адресу."},
                {'action': "Перевірити адресу для кожної іншої мережі у вікні депозиту.", 'expected_result': "Адреса депозиту однакова для всіх мереж; окремі адреси за мережами не з’являються."},
                {'action': "Звірити адресу з карткою гаманця агента в профілі.", 'expected_result': "Скрізь відображається та сама адреса."},
            ],
        },
        99: {
            'description': "Перевіряємо обробку свапу з нульовим балансом: застосунок має одразу відмовити й запропонувати поповнити гаманець, не показуючи вигадану котировку та не запускаючи виконання.",
            'steps': [
                {'action': "Запросити свап, коли відповідний баланс дорівнює нулю.", 'expected_result': "Запит на свап надіслано."},
                {'action': "Дочекатися відповіді застосунку.", 'expected_result': "Свап відхилено з підказкою поповнити гаманець; ESTIMATED RECEIVE показує прочерк, виконання не запускається."},
            ],
        },
        264: {
            'description': "Перевіряємо, що MCP-сервер коректно проходить ініціалізацію та публікує рівно 6 інструментів із документації, кожен із валідною схемою вхідних параметрів.",
            'steps': [
                {'action': "Викликати initialize з protocolVersion 2024-11-05.", 'expected_result': "Сервер повертає capabilities і версію протоколу."},
                {'action': "Викликати tools/list.", 'expected_result': "Рівно 6 інструментів: market_overview, scan_market, analyze_token, deep_analysis, compare_tokens, monitor_market_sentiment_shift — кожен зі схемою вхідних параметрів."},
            ],
        },
        265: {
            'description': "Перевіряємо обробку помилок MCP: невідомий інструмент має повертати JSON-RPC -32602, а збій інструмента — isError: true і trace_id без хибного часткового успіху.",
            'steps': [
                {'action': "Викликати tools/call із невідомим іменем інструмента.", 'expected_result': "Повертається помилка JSON-RPC -32602 (invalid params)."},
                {'action': "Спровокувати збій інструмента (помилка upstream).", 'expected_result': "Відповідь містить isError: true і trace_id для підтримки; частковий успіх не заявляється."},
            ],
        },
        267: {
            'description': "Перевіряємо захист MCP-ендпоінта: запити без Authorization, з некоректним або простроченим ключем чи без scope tools:read мають відхилятися без повернення даних інструментів.",
            'steps': [
                {'action': "Викликати endpoint без заголовка Authorization.", 'expected_result': "Запит відхилено з 401 Unauthorized."},
                {'action': "Викликати з некоректним або простроченим ключем чи з ключем без scope tools:read.", 'expected_result': "Запит відхилено, дані інструментів не повертаються."},
            ],
        },
    },
}
