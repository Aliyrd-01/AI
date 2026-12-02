import os
import html
import re

def load_lines(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]

def b_list(text):
    return [b.strip() for b in text.split('🔹') if b.strip()]

base_dir = os.path.dirname(os.path.abspath(__file__))

def get_project_image(project_id):
    for ext in ['.png', '.webp', '.jpg', '.jpeg']:
        rel_path = f"assets/images/project-{project_id}{ext}"
        full_path = os.path.join(base_dir, rel_path.replace('/', os.sep))
        if os.path.exists(full_path):
            return rel_path
    return f"assets/images/project-{project_id}.jpg"

def get_project_data(lang_code):
    lines = load_lines(os.path.join(base_dir, f'extracted_{lang_code.upper()}.txt'))
    
    # 1. Lunu
    lunu_bullets = b_list(lines[44])
    
    # 2. Ryo
    ryo_bullets = b_list(lines[11])
    
    # 3. ExpoFP
    expofp_bullets = b_list(lines[13])
    
    # 4. SQLBak (4 sections combined)
    sqlbak_bullets = []
    # Plat
    for i in range(16, 21):
        sqlbak_bullets.append(b_list(lines[i])[0])
    # Func
    for i in range(22, 30):
        sqlbak_bullets.append(b_list(lines[i])[0])
    # Rest
    for i in range(31, 36):
        sqlbak_bullets.append(b_list(lines[i])[0])
    # Integ
    for i in range(37, 43):
        sqlbak_bullets.append(b_list(lines[i])[0])

    sbf_bullets_ru = [
        'Тестирование десктопного GUI-интерфейса (.NET / WPF) и фоновой службы Windows Service (автономное выполнение задач без входа пользователя)',
        'Функциональное тестирование бэкапов БД: MS SQL Server (включая Express, 2012–2022), MySQL (5.7/8.0/8.4), PostgreSQL (12–17), Azure SQL и Amazon RDS',
        'Проверка типов бэкапов: полное (Full), дифференциальное (Differential), бэкап журналов транзакций (Transaction Log) и инкрементальное копирование',
        'Тестирование интеграций с хранилищами: локальные/сетевые папки (LAN/SMB/NAS), FTP, FTPS, SFTP, Google Drive, Dropbox, OneDrive, Amazon S3, Azure Blob, Wasabi, Backblaze B2',
        'Валидация алгоритмов безопасности: сжатие архивов (zip, 7z) и надежное шифрование по стандарту AES (128/256-bit) перед отправкой',
        'Тестирование автоматического и ручного восстановления баз данных из резервных копий с проверкой целостности структуры и данных',
        'Тестирование подсистемы уведомлений: доставка email-отчетов, вебхуки и нотификации в Telegram, Slack, Discord, Microsoft Teams',
        'Тестирование планировщика заданий, edge-кейсов расписаний, интервалов выполнения и перехода на летнее/зимнее время (DST)',
        'Тестирование стабильности при сетевых сбоях: обрывы связи, механизмы повторных попыток (retry-логика), докачка больших файлов',
        'Тестирование инсталлятора (MSI/EXE), silent-установки, процессов обновления версии и миграции конфигураций задач'
    ]

    sbf_bullets_en = [
        'Desktop GUI testing (.NET / WPF) and Windows background service validation (unattended backup execution independent of user logon)',
        'Database backup functional testing across versions: MS SQL Server (including Express, 2012–2022), MySQL (5.7/8.0/8.4), PostgreSQL (12–17), Azure SQL, and Amazon RDS',
        'Validation of backup types: Full, Differential, Transaction Log backups, and incremental copying workflows',
        'Destination storage testing: local/network shares (LAN/SMB/NAS), FTP, FTPS, SFTP, Google Drive, Dropbox, OneDrive, Amazon S3, Azure Blob, Wasabi, Backblaze B2',
        'Security & compression validation: archive compression (zip, 7z) and AES encryption prior to remote transmission with data integrity checks',
        'Automated and manual database restore testing from local and cloud backups with verification of schema and record consistency',
        'Notification subsystem testing: email report delivery, webhooks, and alerts in Telegram, Slack, Discord, Microsoft Teams',
        'Scheduler engine testing: interval-based and cron execution, calendar rules, and daylight saving time (DST) edge cases',
        'Network resilience testing: connection drops, retry policies, multipart uploads, and error recovery workflows',
        'Installer testing (MSI/EXE), silent installation, auto-updater mechanism, and task configuration migration between versions'
    ]

    sbf_bullets_ua = [
        'Тестування десктопного інтерфейсу (.NET / WPF) та фонової служби Windows Service (автономне виконання завдань без входу користувача в систему)',
        'Функціональне тестування бекапів БД: MS SQL Server (включно з Express, 2012–2022), MySQL (5.7/8.0/8.4), PostgreSQL (12–17), Azure SQL та Amazon RDS',
        'Перевірка типів копіювання: повне (Full), диференціальне (Differential), бекап журналів транзакцій (Transaction Log) та інкрементальні сценарії',
        'Тестування інтеграцій зі сховищами: локальні та мережеві папки (LAN/SMB/NAS), FTP, FTPS, SFTP, Google Drive, Dropbox, OneDrive, Amazon S3, Microsoft Azure, Wasabi, Backblaze B2',
        'Валідація алгоритмів безпеки: автоматичне стиснення архівів (zip, 7z) та надійне шифрування за стандартом AES перед відправкою до сховища',
        'Тестування автоматичного та ручного відновлення баз даних із резервних копій з перевіркою цілісності даних',
        'Тестування підсистеми сповіщень: відправка звітів про успіх або помилки на email, у Telegram, Slack, Discord чи Microsoft Teams',
        'Тестування планувальника завдань, edge-кейсів розкладів, інтервалів виконання та переходу на літній/зимовий час (DST)',
        'Тестування стійкості до мережевих збоїв: обриви зв’язку, retry-логіка повторних спроб, довантаження великих файлів',
        'Тестування інсталятора (MSI/EXE), silent-встановлення, механізму оновлення програми та міграції конфігурацій завдань'
    ]

    lunu_terminal_bullets_ru = [
        'Сквозное тестирование жизненного цикла криптоплатежей на аппаратном терминале: выбор валюты, расчёт курса (crypto-to-fiat), генерация динамического QR-кода на экране, подтверждение в блокчейне и мгновенная печать чека',
        'Тестирование сценариев оплаты через бесконтактный модуль NFC и сканирование QR-кодов мобильными криптокошельками (MetaMask, Trust Wallet, Binance Pay и др.)',
        'Тестирование фиксации обменного курса и защиты от волатильности (slippage protection / lock price interval) с обработкой тайм-аута платежной сессии',
        'Проверка граничных и нештатных платежных сценариев: недоплата (underpayment), переплата (overpayment), отмена транзакции покупателем, задержки подтверждения транзакции в блокчейне',
        'Тестирование устойчивости к сетевым сбоям: обрывы Wi-Fi, LTE (4G) и Ethernet в момент проведения транзакции, retry-механизмы и восстановление статусов без дублирования списаний',
        'Валидация интеграции POS-терминала с облачным бэкендом Lunu по gRPC и REST API, проверка доставки вебхуков в кассовые POS-системы и CRM мерчанта',
        'Тестирование аппаратных интерфейсов и безопасности: отклик сенсорного экрана, NFC-антенна, сканер кодов, термопринтер чеков и соответствие стандартам защиты от взлома (anti-tamper)',
        'Тестирование обновлений прошивки «по воздуху» (OTA — Over-The-Air firmware updates): проверка целостности пакетов, откат при сбоях (rollback) и сохранение настроек мерчанта',
        'Валидация журнала аудита (audit trail), локальной истории транзакций на устройстве и синхронизации с личным кабинетом мерчанта (Lunu Merchant Dashboard)',
        'Стресс- и нагрузочное тестирование: непрерывная печать чеков при интенсивном потоке покупателей, проверка температурного режима и быстродействия интерфейса'
    ]

    lunu_terminal_bullets_en = [
        'End-to-end crypto transaction lifecycle testing on POS hardware: currency selection, real-time crypto-to-fiat conversion, dynamic QR code generation, on-chain confirmation, and instant receipt printing',
        'Testing contactless NFC crypto payments and QR code scanning flows across major mobile wallets (MetaMask, Trust Wallet, Binance Pay, etc.)',
        'Testing exchange rate fixing and slippage protection within defined payment session timeout windows',
        'Validation of payment edge cases: partial payments (underpayment), overpayment, customer cancellation, network congestion, and blockchain confirmation delays',
        'Network resilience testing: Wi-Fi, LTE (4G), and Ethernet drops during active transactions, retry policies, offline recovery, and duplicate transaction prevention',
        'Integration testing between POS terminals and Lunu cloud backend via gRPC and REST APIs, including merchant cash register / POS webhook delivery',
        'Hardware and physical security validation: touchscreen UI responsiveness, NFC antenna, QR scanner, thermal printer, and anti-tamper mechanisms',
        'Over-The-Air (OTA) firmware update testing: image integrity verification, failed update rollback routines, and persistent merchant configuration',
        'Validation of local audit trails, on-device transaction history, and continuous synchronization with the Lunu Merchant Dashboard',
        'Stress and load testing: rapid high-frequency transaction processing, thermal stability, and overall UI responsiveness under heavy retail traffic'
    ]

    lunu_terminal_bullets_ua = [
        'Наскрізне тестування життєвого циклу криптоплатежів на апаратному POS-терміналі: вибір валюти, розрахунок курсу (crypto-to-fiat), генерація динамічного QR-коду на екрані, підтвердження в блокчейні та миттєвий друк чека',
        'Тестування безконтактної оплати через NFC-модуль та сканування QR-кодів мобільними криптогаманцями (MetaMask, Trust Wallet, Binance Pay тощо)',
        'Тестування фіксації обмінного курсу та захисту від волатильності (slippage protection) із валідацією тайм-аутів платіжної сесії',
        'Перевірка граничних та позаштатних сценаріїв: недоплата (underpayment), переплата (overpayment), скасування операції покупцем, затримки підтвердження в блокчейн-мережі',
        'Тестування стійкості до мережевих збоїв: обриви Wi-Fi, LTE (4G) та Ethernet під час транзакції, retry-механізми та відновлення статусів без дублювання списань',
        'Валідація взаємодії POS-терміналу з хмарним бекендом Lunu через gRPC та REST API, перевірка доставки вебхуків у касові системи мерчанта',
        'Тестування апаратних інтерфейсів та безпеки: відгук сенсорного екрана, NFC-антена, сканер кодів, термопринтер чеків та захист від стороннього втручання (anti-tamper)',
        'Тестування оновлення прошивки «по повітрю» (OTA firmware updates): перевірка цілісності пакетів, відкат у разі збоїв (rollback) та збереження налаштувань мерчанта',
        'Валідація журналу аудиту (audit trail), локальної історії транзакцій на терміналі та синхронізації з кабінетом мерчанта (Lunu Merchant Dashboard)',
        'Стрес- та навантажувальне тестування: безперервний друк чеків при інтенсивному потоці покупців, перевірка температурного режиму та швидкодії інтерфейсу'
    ]

    if lang_code == 'ru':
        projects = [
            {
                'id': 'lunu',
                'name': 'Lunu.io (Lunu Pay)',
                'tagline': 'Криптовалютный платежный шлюз и Web3-экосистема',
                'role': 'QA (Senior) / AI Automation Engineer',
                'company': 'Lunu Solutions GmbH (Германия, lunu.io)',
                'period': 'Сентябрь 2020 — июль 2026',
                'description': 'Lunu — платежный шлюз и экосистема криптовалютных платежей Web3, позволяющая принимать и оплачивать покупки криптовалютой онлайн и в розничных магазинах (терминалы Lunu POS, виджет Lunu Pay, мобильные кошельки).',
                'platform': 'Web, iOS, Android, POS-терминалы',
                'url': 'https://lunu.io',
                'image': 'assets/images/project-lunu.jpg',
                'tags': ['Blockchain', 'Cryptocurrency', 'Crypto Wallet', 'KYC/AML', 'Anti-fraud', 'Postman', 'gRPC', 'SQL', 'n8n Automation', 'RAG (Qdrant)', 'GitLab CI'],
                'bullets': lunu_bullets
            },
            {
                'id': 'lunu-terminal',
                'name': 'Lunu POS Terminal (lunu.io/terminal)',
                'tagline': 'Аппаратный криптотерминал для розничных платежей в магазинах',
                'role': 'QA (Senior) / Embedded & Payment Systems',
                'company': 'Lunu Solutions GmbH (Германия, lunu.io)',
                'period': 'Сентябрь 2020 — июль 2026',
                'description': 'Lunu Terminal — инновационный автономный POS-терминал для розничной торговли, позволяющий мерчантам принимать оплату криптовалютой (BTC, ETH, USDT и др.) в офлайн-магазинах с мгновенной конвертацией в фиат, генерацией динамических QR-кодов и поддержкой NFC.',
                'platform': 'Hardware POS Terminal (Custom Android OS / Linux), NFC, QR Scanner',
                'url': 'https://lunu.io/terminal',
                'image': 'assets/images/project-lunu-terminal.jpg',
                'tags': ['POS Terminal', 'Hardware / Embedded', 'Cryptocurrency', 'NFC Payments', 'Dynamic QR Code', 'Crypto-to-Fiat', 'OTA Firmware Updates', 'gRPC / REST API', 'Transaction Lifecycle'],
                'bullets': lunu_terminal_bullets_ru
            },
            {
                'id': 'ryo',
                'name': 'RYO Digital (ryochan.com)',
                'tagline': 'Интеллектуальный диалоговый AI-терминал для трейдинга',
                'role': 'Lead QA',
                'company': 'RYO Digital (Япония, ryochan.com)',
                'period': 'Июль 2026 — настоящее время',
                'description': 'Инновационный диалоговый AI-терминал для трейдинга (Conversational AI), сканирование рисков смарт-контрактов, валидация рыночных данных, система геймификации и токен-кошелек.',
                'platform': 'Web, Telegram Bot, REST API',
                'url': 'https://ryochan.com',
                'image': 'assets/images/project-ryo.jpg',
                'tags': ['Conversational AI', 'MCP Protocol', 'Playwright', 'Python', 'pytest', 'Supabase', 'PostgreSQL', 'Gamification', 'CoinMarketCap API'],
                'bullets': ryo_bullets
            },
            {
                'id': 'expofp',
                'name': 'ExpoFP (expofp.com)',
                'tagline': 'SaaS-платформа интерактивных карт выставок и конференций',
                'role': 'QA Engineer',
                'company': 'Pranas.net (США)',
                'period': 'Март 2018 — октябрь 2025',
                'description': 'Ведущая мировая SaaS-платформа для планирования мероприятий и создания интерактивных планов залов (floor plans), используемая крупнейшими международными выставками, экспо и конференциями.',
                'platform': 'Web (Desktop, Mobile, Tablet)',
                'url': 'https://expofp.com',
                'image': 'assets/images/project-expofp.jpg',
                'tags': ['Interactive Floor Plans', 'SaaS', 'Map Editor', 'Playwright', 'API Automation', 'LLM Test Generation', 'MCP Server', 'Grafana AI Log Analysis'],
                'bullets': expofp_bullets
            },
            {
                'id': 'sqlbak',
                'name': 'SQLBak (sqlbak.com)',
                'tagline': 'Облачный сервис автоматизации резервного копирования баз данных',
                'role': 'QA Engineer',
                'company': 'Pranas.net (США)',
                'period': 'Март 2018 — октябрь 2025',
                'description': 'Надежный облачный сервис для автоматического создания, шифрования, сжатия и восстановления резервных копий баз данных MS SQL, MySQL, PostgreSQL в Amazon S3, Google Drive, Wasabi, Azure.',
                'platform': 'Windows, Linux (Ubuntu, Debian, CentOS), Web SaaS',
                'url': 'https://sqlbak.com',
                'image': 'assets/images/project-sqlbak.jpg',
                'tags': ['Cloud Backups', 'MS SQL Server', 'PostgreSQL', 'MySQL', 'Linux Daemons', 'Windows Service', 'AES Encryption', 'S3 / MinIO / Backblaze', 'PITR'],
                'bullets': sqlbak_bullets
            },
            {
                'id': 'sbf',
                'name': 'SQLBackupAndFTP (sqlbackupandftp.com)',
                'tagline': 'Десктопное приложение для автоматизации резервного копирования баз данных под Windows',
                'role': 'QA Engineer',
                'company': 'Pranas.net (США)',
                'period': 'Март 2018 — октябрь 2025',
                'description': 'SQLBackupAndFTP (SBF) — популярное десктопное Windows-приложение для автоматического создания бэкапов MS SQL Server, MySQL, PostgreSQL, Azure SQL и Amazon RDS с шифрованием, сжатием и выгрузкой в локальные/сетевые хранилища, FTP/SFTP и облака.',
                'platform': 'Windows Desktop (.NET / WPF), Windows Service',
                'url': 'https://sqlbackupandftp.com',
                'image': 'assets/images/project-sbf.jpg',
                'tags': ['Windows Desktop', '.NET / WPF', 'Windows Service', 'MS SQL Server', 'MySQL', 'PostgreSQL', 'AES Encryption', 'FTP / SFTP', 'Cloud Storage (S3 / Azure / GDrive)', 'Automated Restore'],
                'bullets': sbf_bullets_ru
            }
        ]
    elif lang_code == 'en':
        projects = [
            {
                'id': 'lunu',
                'name': 'Lunu.io (Lunu Pay)',
                'tagline': 'Cryptocurrency Payment Gateway & Web3 Ecosystem',
                'role': 'QA (Senior) / AI Automation Engineer',
                'company': 'Lunu Solutions GmbH (Germany, lunu.io)',
                'period': 'September 2020 — July 2026',
                'description': 'Lunu is a cryptocurrency payment gateway and ecosystem focused on Web3, enabling merchants to accept and customers to pay with crypto online and in-store (Lunu POS terminals, Lunu Pay widget, crypto wallets).',
                'platform': 'Web, iOS, Android, POS Terminals',
                'url': 'https://lunu.io',
                'image': 'assets/images/project-lunu.jpg',
                'tags': ['Blockchain', 'Cryptocurrency', 'Crypto Wallet', 'KYC/AML', 'Anti-fraud', 'Postman', 'gRPC', 'SQL', 'n8n Automation', 'RAG (Qdrant)', 'GitLab CI'],
                'bullets': lunu_bullets
            },
            {
                'id': 'lunu-terminal',
                'name': 'Lunu POS Terminal (lunu.io/terminal)',
                'tagline': 'Cutting-Edge Crypto POS Terminal for In-Store Retail Payments',
                'role': 'QA (Senior) / Embedded & Payment Systems',
                'company': 'Lunu Solutions GmbH (Germany, lunu.io)',
                'period': 'September 2020 — July 2026',
                'description': 'Lunu Terminal is an advanced standalone retail POS terminal that enables merchants to accept in-store cryptocurrency payments (BTC, ETH, USDT, etc.) with real-time crypto-to-fiat conversion, dynamic QR codes, and NFC support.',
                'platform': 'Hardware POS Terminal (Custom Android OS / Linux), NFC, QR Scanner',
                'url': 'https://lunu.io/terminal',
                'image': 'assets/images/project-lunu-terminal.jpg',
                'tags': ['POS Terminal', 'Hardware / Embedded', 'Cryptocurrency', 'NFC Payments', 'Dynamic QR Code', 'Crypto-to-Fiat', 'OTA Firmware Updates', 'gRPC / REST API', 'Transaction Lifecycle'],
                'bullets': lunu_terminal_bullets_en
            },
            {
                'id': 'ryo',
                'name': 'RYO Digital (ryochan.com)',
                'tagline': 'Conversational AI Trading Terminal & Crypto Ecosystem',
                'role': 'Lead QA',
                'company': 'RYO Digital (Japan, ryochan.com)',
                'period': 'July 2026 — Present',
                'description': 'First conversational AI trading terminal and Web3 platform: automated market intelligence, smart contract risk scanner, gamification system, and token wallet.',
                'platform': 'Web, Telegram Bot, REST API',
                'url': 'https://ryochan.com',
                'image': 'assets/images/project-ryo.jpg',
                'tags': ['Conversational AI', 'MCP Protocol', 'Playwright', 'Python', 'pytest', 'Supabase', 'PostgreSQL', 'Gamification', 'CoinMarketCap API'],
                'bullets': ryo_bullets
            },
            {
                'id': 'expofp',
                'name': 'ExpoFP (expofp.com)',
                'tagline': 'SaaS Interactive Floor Plans & Event Planning Platform',
                'role': 'QA Engineer',
                'company': 'Pranas.net (USA)',
                'period': 'March 2018 — October 2025',
                'description': 'Leading global SaaS platform for interactive floor plan management, booth reservations, exhibitor portals, and event navigation across international expos and conferences.',
                'platform': 'Web (Desktop, Mobile, Tablet)',
                'url': 'https://expofp.com',
                'image': 'assets/images/project-expofp.jpg',
                'tags': ['Interactive Floor Plans', 'SaaS', 'Map Editor', 'Playwright', 'API Automation', 'LLM Test Generation', 'MCP Server', 'Grafana AI Log Analysis'],
                'bullets': expofp_bullets
            },
            {
                'id': 'sqlbak',
                'name': 'SQLBak (sqlbak.com)',
                'tagline': 'Cloud Database Backup Automation Service',
                'role': 'QA Engineer',
                'company': 'Pranas.net (USA)',
                'period': 'March 2018 — October 2025',
                'description': 'Automated database backup solution for MS SQL Server, MySQL, and PostgreSQL to S3, Google Drive, Dropbox, Azure, and MinIO with AES encryption, compression, and restore validation.',
                'platform': 'Windows, Linux (Ubuntu, Debian, CentOS), Web SaaS',
                'url': 'https://sqlbak.com',
                'image': 'assets/images/project-sqlbak.jpg',
                'tags': ['Cloud Backups', 'MS SQL Server', 'PostgreSQL', 'MySQL', 'Linux Daemons', 'Windows Service', 'AES Encryption', 'S3 / MinIO / Backblaze', 'PITR'],
                'bullets': sqlbak_bullets
            },
            {
                'id': 'sbf',
                'name': 'SQLBackupAndFTP (sqlbackupandftp.com)',
                'tagline': 'Windows Desktop Application for Database Backup Automation',
                'role': 'QA Engineer',
                'company': 'Pranas.net (USA)',
                'period': 'March 2018 — October 2025',
                'description': 'SQLBackupAndFTP (SBF) is a widely-used Windows desktop application for automated backup of MS SQL Server, MySQL, PostgreSQL, Azure SQL, and Amazon RDS with encryption, compression, and delivery to local/network folders, FTP/SFTP, and cloud storages.',
                'platform': 'Windows Desktop (.NET / WPF), Windows Service',
                'url': 'https://sqlbackupandftp.com',
                'image': 'assets/images/project-sbf.jpg',
                'tags': ['Windows Desktop', '.NET / WPF', 'Windows Service', 'MS SQL Server', 'MySQL', 'PostgreSQL', 'AES Encryption', 'FTP / SFTP', 'Cloud Storage (S3 / Azure / GDrive)', 'Automated Restore'],
                'bullets': sbf_bullets_en
            }
        ]
    else: # ua
        projects = [
            {
                'id': 'lunu',
                'name': 'Lunu.io (Lunu Pay)',
                'tagline': 'Криптовалютний платіжний шлюз та Web3-екосистема',
                'role': 'QA (Senior) / AI Automation Engineer',
                'company': 'Lunu Solutions GmbH (Німеччина, lunu.io)',
                'period': 'Вересень 2020 — липень 2026',
                'description': 'Lunu — платіжний шлюз та екосистема криптовалютних платежів Web3, що дозволяє приймати та оплачувати покупки криптовалютою онлайн і в роздрібних точках (термінали Lunu POS, віджет Lunu Pay, криптогаманці).',
                'platform': 'Web, iOS, Android, POS-термінали',
                'url': 'https://lunu.io',
                'image': 'assets/images/project-lunu.jpg',
                'tags': ['Blockchain', 'Cryptocurrency', 'Crypto Wallet', 'KYC/AML', 'Anti-fraud', 'Postman', 'gRPC', 'SQL', 'n8n Automation', 'RAG (Qdrant)', 'GitLab CI'],
                'bullets': lunu_bullets
            },
            {
                'id': 'lunu-terminal',
                'name': 'Lunu POS Terminal (lunu.io/terminal)',
                'tagline': 'Апаратний криптотермінал для роздрібних платежів у магазинах',
                'role': 'QA (Senior) / Embedded & Payment Systems',
                'company': 'Lunu Solutions GmbH (Німеччина, lunu.io)',
                'period': 'Вересень 2020 — липень 2026',
                'description': 'Lunu Terminal — інноваційний автономний POS-термінал для роздрібної торгівлі, що дозволяє мерчантам приймати оплату криптовалютою (BTC, ETH, USDT тощо) в офлайн-магазинах із миттєвою конвертацією у фіат, генерацією динамічних QR-кодів та підтримкою NFC.',
                'platform': 'Hardware POS Terminal (Custom Android OS / Linux), NFC, QR Scanner',
                'url': 'https://lunu.io/terminal',
                'image': 'assets/images/project-lunu-terminal.jpg',
                'tags': ['POS Terminal', 'Hardware / Embedded', 'Cryptocurrency', 'NFC Payments', 'Dynamic QR Code', 'Crypto-to-Fiat', 'OTA Firmware Updates', 'gRPC / REST API', 'Transaction Lifecycle'],
                'bullets': lunu_terminal_bullets_ua
            },
            {
                'id': 'ryo',
                'name': 'RYO Digital (ryochan.com)',
                'tagline': 'Інтелектуальний діалоговий AI-термінал для трейдингу',
                'role': 'Lead QA',
                'company': 'RYO Digital (Японія, ryochan.com)',
                'period': 'Липень 2026 — теперішній час',
                'description': 'Перший розмовний AI-термінал для трейдингу (Conversational AI), сканування ризиків смарт-контрактів, валідація ринкових даних, система гейміфікації та токен-гаманець.',
                'platform': 'Web, Telegram Bot, REST API',
                'url': 'https://ryochan.com',
                'image': 'assets/images/project-ryo.jpg',
                'tags': ['Conversational AI', 'MCP Protocol', 'Playwright', 'Python', 'pytest', 'Supabase', 'PostgreSQL', 'Gamification', 'CoinMarketCap API'],
                'bullets': ryo_bullets
            },
            {
                'id': 'expofp',
                'name': 'ExpoFP (expofp.com)',
                'tagline': 'SaaS-платформа інтерактивних карт виставок та конференцій',
                'role': 'QA Engineer',
                'company': 'Pranas.net (США)',
                'period': 'Березень 2018 — жовтень 2025',
                'description': 'Провідна глобальна SaaS-платформа для планування подій та створення інтерактивних карт виставкових просторів (floor plans), бронювання стендів та навігації на міжнародних виставках.',
                'platform': 'Web (Desktop, Mobile, Tablet)',
                'url': 'https://expofp.com',
                'image': 'assets/images/project-expofp.jpg',
                'tags': ['Interactive Floor Plans', 'SaaS', 'Map Editor', 'Playwright', 'API Automation', 'LLM Test Generation', 'MCP Server', 'Grafana AI Log Analysis'],
                'bullets': expofp_bullets
            },
            {
                'id': 'sqlbak',
                'name': 'SQLBak (sqlbak.com)',
                'tagline': 'Хмарний сервіс автоматизації резервного копіювання баз даних',
                'role': 'QA Engineer',
                'company': 'Pranas.net (США)',
                'period': 'Березень 2018 — жовтень 2025',
                'description': 'Хмарний сервіс для автоматичного створення, шифрування, стиснення та відновлення резервних копій баз даних MS SQL, MySQL, PostgreSQL у Amazon S3, Google Drive, Wasabi, Azure.',
                'platform': 'Windows, Linux (Ubuntu, Debian, CentOS), Web SaaS',
                'url': 'https://sqlbak.com',
                'image': 'assets/images/project-sqlbak.jpg',
                'tags': ['Cloud Backups', 'MS SQL Server', 'PostgreSQL', 'MySQL', 'Linux Daemons', 'Windows Service', 'AES Encryption', 'S3 / MinIO / Backblaze', 'PITR'],
                'bullets': sqlbak_bullets
            },
            {
                'id': 'sbf',
                'name': 'SQLBackupAndFTP (sqlbackupandftp.com)',
                'tagline': 'Десктопна програма для автоматизації резервного копіювання баз даних під Windows',
                'role': 'QA Engineer',
                'company': 'Pranas.net (США)',
                'period': 'Березень 2018 — жовтень 2025',
                'description': 'SQLBackupAndFTP (SBF) — популярна десктопна програма під Windows для автоматичного резервного копіювання MS SQL Server, MySQL, PostgreSQL, Azure SQL та Amazon RDS із шифруванням, стисненням та відправкою у локальні/мережеві папки, FTP/SFTP і хмари.',
                'platform': 'Windows Desktop (.NET / WPF), Windows Service',
                'url': 'https://sqlbackupandftp.com',
                'image': 'assets/images/project-sbf.jpg',
                'tags': ['Windows Desktop', '.NET / WPF', 'Windows Service', 'MS SQL Server', 'MySQL', 'PostgreSQL', 'AES Encryption', 'FTP / SFTP', 'Cloud Storage (S3 / Azure / GDrive)', 'Automated Restore'],
                'bullets': sbf_bullets_ua
            }
        ]

    for p in projects:
        p['image'] = get_project_image(p['id'])
        p['short_name'] = re.sub(r'\s*\([^)]*\)', '', p['name']).strip()
    return projects

def generate_portfolio_html(lang_code):
    projects = get_project_data(lang_code)
    
    if lang_code == 'ru':
        html_lang = 'ru'
        doc_title = 'Александр Сиротенко — Портфолио проектов QA & AI'
        nav_brand_name = 'Александр Сиротенко'
        nav_brand_role = 'Lead QA & AI Автоматизация'
        nav_home = 'Главная'
        nav_portfolio = 'Портфолио'
        nav_resume = 'Резюме'
        nav_docs = 'Документация'
        nav_ai = 'AI'
        link_home = 'index.html'
        link_portfolio = 'portfolio.html'
        link_resume = 'resume.html'
        link_docs = 'docs.html'
        link_ai = 'ai.html'
        header_title = 'Портфолио проектов'
        header_desc = 'Коммерческие IT-продукты, сложные интеграции и комплексное обеспечение качества'
        lbl_my_role = 'Моя роль'
        lbl_proj_desc = 'Описание проекта'
        lbl_skills = 'Навыки и технологии'
        lbl_platform = 'Платформа'
        lbl_visit = 'Перейти на сайт'
        lbl_responsibilities = 'Обязанности и выполненная работа'
        lbl_more_projects = 'Другие проекты'
        lbl_explore_case = 'Смотреть кейс'
        footer_rights = 'Все права защищены.'
    elif lang_code == 'en':
        html_lang = 'en'
        doc_title = 'Alexander Syrotenko — Project Portfolio QA & AI'
        nav_brand_name = 'Alexander Syrotenko'
        nav_brand_role = 'Lead QA & AI Automation'
        nav_home = 'Home'
        nav_portfolio = 'Portfolio'
        nav_resume = 'Resume'
        nav_docs = 'Documentation'
        nav_ai = 'AI'
        link_home = 'index-en.html'
        link_portfolio = 'portfolio-en.html'
        link_resume = 'resume-en.html'
        link_docs = 'docs-en.html'
        link_ai = 'ai-en.html'
        header_title = 'Project Portfolio'
        header_desc = 'Commercial IT products, complex integrations, and end-to-end quality assurance'
        lbl_my_role = 'My Role'
        lbl_proj_desc = 'Project Description'
        lbl_skills = 'Skills & Technologies'
        lbl_platform = 'Platform'
        lbl_visit = 'Visit Website'
        lbl_responsibilities = 'Responsibilities & Deliverables'
        lbl_more_projects = 'Other Projects'
        lbl_explore_case = 'View Case Study'
        footer_rights = 'All rights reserved.'
    else: # ua
        html_lang = 'uk'
        doc_title = 'Олександр Сиротенко — Портфоліо проєктів QA & AI'
        nav_brand_name = 'Олександр Сиротенко'
        nav_brand_role = 'Lead QA & AI Автоматизація'
        nav_home = 'Головна'
        nav_portfolio = 'Портфоліо'
        nav_resume = 'Резюме'
        nav_docs = 'Документація'
        nav_ai = 'AI'
        link_home = 'index-ua.html'
        link_portfolio = 'portfolio-ua.html'
        link_resume = 'resume-ua.html'
        link_docs = 'docs-ua.html'
        link_ai = 'ai-ua.html'
        header_title = 'Портфоліо проєктів'
        header_desc = 'Комерційні IT-продукти, складні інтеграції та комплексне забезпечення якості'
        lbl_my_role = 'Моя роль'
        lbl_proj_desc = 'Опис проєкту'
        lbl_skills = 'Навички та технології'
        lbl_platform = 'Платформа'
        lbl_visit = 'Перейти на сайт'
        lbl_responsibilities = "Обов'язки та виконана робота"
        lbl_more_projects = 'Інші проєкти'
        lbl_explore_case = 'Дивитися кейс'
        footer_rights = 'Всі права захищені.'

    out = []
    out.append(f'''<!DOCTYPE html>
<html lang="{html_lang}"> 
<head>
	<title>{html.escape(doc_title)}</title>
	
	<!-- Meta -->
	<meta charset="utf-8">
	<meta http-equiv="X-UA-Compatible" content="IE=edge">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<link rel="shortcut icon" href="favicon.ico"> 
	
	<!-- Google Fonts -->
	<link href="https://fonts.googleapis.com/css?family=Roboto:300,400,500,700,900" rel="stylesheet">
	
	<!-- FontAwesome JS-->
	<script defer src="assets/fontawesome/js/all.min.js"></script>
	
	<!-- DevResume Theme CSS -->  
	<link id="theme-style" rel="stylesheet" href="assets/css/devresume.css">
	
	<!-- Global Navigation CSS -->
	<link rel="stylesheet" href="assets/css/site-nav.css">

	<style>
		.project-nav-btn {{
			font-weight: 600;
			font-size: 0.9rem;
			padding: 8px 18px;
			border-radius: 6px;
			transition: all 0.2s ease;
		}}
		.project-nav-btn.active {{
			background-color: #434e5e !important;
			color: #ffffff !important;
			border-color: #434e5e !important;
			box-shadow: 0 2px 6px rgba(0,0,0,0.12);
		}}
		.project-hero-frame {{
			position: relative;
			border-radius: 12px;
			overflow: hidden;
			border: 1px solid #e1e7ee;
			box-shadow: 0 4px 20px rgba(0,0,0,0.08);
			background-color: #0e1117;
			display: flex;
			align-items: center;
			justify-content: center;
			height: 100%;
			min-height: 320px;
			width: 100%;
		}}
		.project-hero-frame img {{
			width: 100%;
			height: 100%;
			display: block;
			object-fit: cover;
			object-position: center top;
			transition: transform 0.3s ease;
		}}
		.project-hero-frame:hover img {{
			transform: scale(1.02);
		}}
		.image-zoom-btn {{
			position: absolute;
			top: 14px;
			right: 14px;
			width: 36px;
			height: 36px;
			background: rgba(14, 17, 23, 0.75);
			backdrop-filter: blur(4px);
			color: #ffffff;
			border: 1px solid rgba(255, 255, 255, 0.2);
			border-radius: 8px;
			display: flex;
			align-items: center;
			justify-content: center;
			font-size: 0.9rem;
			text-decoration: none;
			transition: all 0.2s ease;
			z-index: 10;
		}}
		.image-zoom-btn:hover {{
			background: #434e5e;
			color: #ffffff;
			transform: scale(1.1);
		}}
		.slider-btn {{
			position: absolute;
			top: 50%;
			transform: translateY(-50%);
			width: 44px;
			height: 44px;
			background: rgba(255, 255, 255, 0.92);
			color: #434e5e;
			border: 1px solid rgba(0, 0, 0, 0.1);
			border-radius: 50%;
			display: flex;
			align-items: center;
			justify-content: center;
			cursor: pointer;
			font-size: 1.15rem;
			box-shadow: 0 3px 12px rgba(0, 0, 0, 0.2);
			transition: all 0.2s ease;
			z-index: 10;
		}}
		.slider-btn:hover {{
			background: #434e5e;
			color: #ffffff;
			transform: translateY(-50%) scale(1.08);
			box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
		}}
		.slider-btn--prev {{
			left: 16px;
		}}
		.slider-btn--next {{
			right: 16px;
		}}
		.slider-indicators {{
			position: absolute;
			bottom: 14px;
			left: 50%;
			transform: translateX(-50%);
			background: rgba(14, 17, 23, 0.82);
			backdrop-filter: blur(4px);
			color: #ffffff;
			padding: 4px 16px;
			border-radius: 20px;
			font-size: 0.8rem;
			font-weight: 600;
			letter-spacing: 0.03em;
			z-index: 5;
			box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
			white-space: nowrap;
		}}
		.thumb-card {{
			cursor: pointer;
			transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
		}}
		.thumb-card:hover {{
			transform: translateY(-3px);
			box-shadow: 0 6px 18px rgba(0,0,0,0.1) !important;
			border-color: #434e5e !important;
		}}
		.thumb-card.active {{
			border: 2px solid #434e5e !important;
			background-color: #f8fafc;
		}}
		/* Lightbox overlay */
		.lightbox-overlay {{
			display: none;
			position: fixed;
			top: 0;
			left: 0;
			width: 100%;
			height: 100%;
			background: rgba(0, 0, 0, 0.88);
			backdrop-filter: blur(6px);
			z-index: 9999;
			justify-content: center;
			align-items: center;
			cursor: zoom-out;
			animation: lightboxFadeIn 0.25s ease;
		}}
		.lightbox-overlay.active {{
			display: flex;
		}}
		@keyframes lightboxFadeIn {{
			from {{ opacity: 0; }}
			to {{ opacity: 1; }}
		}}
		.lightbox-overlay img {{
			max-width: 92vw;
			max-height: 90vh;
			border-radius: 8px;
			box-shadow: 0 8px 40px rgba(0, 0, 0, 0.5);
			cursor: default;
			animation: lightboxZoomIn 0.3s ease;
		}}
		@keyframes lightboxZoomIn {{
			from {{ transform: scale(0.85); opacity: 0; }}
			to {{ transform: scale(1); opacity: 1; }}
		}}
		.lightbox-close {{
			position: absolute;
			top: 20px;
			right: 24px;
			width: 44px;
			height: 44px;
			background: rgba(255, 255, 255, 0.15);
			backdrop-filter: blur(4px);
			color: #ffffff;
			border: 1px solid rgba(255, 255, 255, 0.25);
			border-radius: 50%;
			display: flex;
			align-items: center;
			justify-content: center;
			font-size: 1.3rem;
			cursor: pointer;
			transition: all 0.2s ease;
			z-index: 10000;
		}}
		.lightbox-close:hover {{
			background: rgba(255, 255, 255, 0.3);
			transform: scale(1.1);
		}}
		.lightbox-title {{
			position: absolute;
			bottom: 20px;
			left: 50%;
			transform: translateX(-50%);
			color: #ffffff;
			background: rgba(0, 0, 0, 0.6);
			backdrop-filter: blur(4px);
			padding: 6px 20px;
			border-radius: 20px;
			font-size: 0.85rem;
			font-weight: 500;
			white-space: nowrap;
		}}
	</style>
</head> 

<body>

	<!-- ===== Global Site Navigation ===== -->
	<nav class="site-nav">
		<div class="site-nav__container">
			<a href="{link_home}" class="site-nav__brand">
				<div class="site-nav__badge">AS</div>
				<div>
					<div class="site-nav__name">{html.escape(nav_brand_name)}</div>
					<div class="site-nav__role">{html.escape(nav_brand_role)}</div>
				</div>
			</a>

			<ul class="site-nav__menu">
				<li><a href="{link_home}"      class="site-nav__link">{html.escape(nav_home)}</a></li>
				<li><a href="{link_portfolio}" class="site-nav__link active">{html.escape(nav_portfolio)}</a></li>
				<li><a href="{link_resume}"    class="site-nav__link">{html.escape(nav_resume)}</a></li>
				<li><a href="{link_docs}"      class="site-nav__link">{html.escape(nav_docs)}</a></li>
				<li><a href="{link_ai}"        class="site-nav__link">{html.escape(nav_ai)}</a></li>
			</ul>

			<div class="site-nav__controls">
				<div class="lang-switch">
					<a href="portfolio-en.html" class="lang-btn {'active' if lang_code == 'en' else ''}">EN</a>
					<a href="portfolio.html"    class="lang-btn {'active' if lang_code == 'ru' else ''}">RU</a>
					<a href="portfolio-ua.html" class="lang-btn {'active' if lang_code == 'ua' else ''}">UA</a>
				</div>
				<button class="site-nav__burger" aria-label="Toggle menu">
					<i class="fas fa-bars"></i>
				</button>
			</div>
		</div>
	</nav>

	<!-- ===== Main Wrapper ===== -->
	<div class="main-wrapper">
		<div class="container px-3 px-lg-5">

			<article class="resume-wrapper mx-auto theme-bg-light p-4 p-md-5 mb-5 shadow-lg">
				
				<!-- Header Title -->
				<div class="resume-header mb-4">
					<h2 class="resume-name mb-1 text-uppercase fw-bold" style="color: #434e5e;">{html.escape(header_title)}</h2>
					<div class="resume-tagline text-muted">{html.escape(header_desc)}</div>
				</div>

				<!-- Top Project Navigation Tabs -->
				<div class="d-flex flex-wrap gap-2 mb-4">''')

    for i, p in enumerate(projects):
        active_cls = 'active' if i == 0 else ''
        out.append(f'''					<button class="btn btn-outline-secondary project-nav-btn {active_cls}" data-target="{p['id']}">
						{html.escape(p['short_name'])}
					</button>''')

    out.append('''				</div>

				<hr class="my-4">

				<!-- Project Showcases -->
				<div id="project-container">''')

    for i, p in enumerate(projects):
        hidden_cls = '' if i == 0 else 'd-none'
        prev_p = projects[(i - 1) % len(projects)]
        next_p = projects[(i + 1) % len(projects)]
        out.append(f'''
					<!-- Showcase: {p['id']} -->
					<div class="project-showcase {hidden_cls}" id="showcase-{p['id']}">
						
						<!-- Row 1: Sidebar Meta + Hero Screenshot -->
						<div class="row g-4 align-items-stretch mb-4">
							
							<!-- Left Meta Column (4 cols) -->
							<div class="col-12 col-lg-4 d-flex flex-column">
								<div class="p-4 rounded border bg-white shadow-sm h-100 d-flex flex-column justify-content-between">
									<div>
										<div class="mb-3">
											<span class="badge bg-primary px-3 py-1 text-uppercase small">{html.escape(p['role'])}</span>
										</div>
										
										<h4 class="fw-bold mb-1" style="color: #434e5e;">{html.escape(p['name'])}</h4>
										<div class="text-muted small mb-3">{html.escape(p['company'])} • {html.escape(p['period'])}</div>

										<div class="mb-3">
											<div class="fw-bold small text-dark text-uppercase mb-1">{html.escape(lbl_proj_desc)}:</div>
											<p class="small text-muted mb-0" style="line-height: 1.6;">{html.escape(p['description'])}</p>
										</div>

										<div class="mb-3">
											<div class="fw-bold small text-dark text-uppercase mb-1">{html.escape(lbl_skills)}:</div>
											<div class="d-flex flex-wrap gap-1">''')
        for t in p['tags']:
            out.append(f'\t\t\t\t\t\t\t\t\t\t\t<span class="badge bg-light text-dark border small">{html.escape(t)}</span>')
        out.append(f'''										</div>
									</div>

									<div class="mb-3">
										<div class="fw-bold small text-dark text-uppercase mb-1">{html.escape(lbl_platform)}:</div>
										<div class="small text-muted"><i class="fas fa-desktop me-1 text-primary"></i>{html.escape(p['platform'])}</div>
									</div>
									</div>

									<div class="pt-3">
										<a href="{p['url']}" target="_blank" class="btn btn-sm btn-outline-primary w-100">
											<i class="fas fa-external-link-alt me-1"></i> {html.escape(lbl_visit)}
										</a>
									</div>
								</div>
							</div>

							<!-- Right Hero Screenshot Column (8 cols) -->
							<div class="col-12 col-lg-8 d-flex flex-column">
								<div class="project-hero-frame shadow-sm position-relative h-100 flex-grow-1">
									<img src="{p['image']}" alt="{html.escape(p['name'])}">

									<!-- Zoom / Lightbox -->
									<button class="image-zoom-btn" data-lightbox-src="{p['image']}" data-lightbox-alt="{html.escape(p['name'])}" title="Open full image" aria-label="Open full image">
										<i class="fas fa-expand"></i>
									</button>

									<!-- Slider Controls -->
									<button class="slider-btn slider-btn--prev" data-target="{prev_p['id']}" aria-label="Предыдущий проект" title="{prev_p['short_name']}">
										<i class="fas fa-chevron-left"></i>
									</button>
									<button class="slider-btn slider-btn--next" data-target="{next_p['id']}" aria-label="Следующий проект" title="{next_p['short_name']}">
										<i class="fas fa-chevron-right"></i>
									</button>

									<!-- Slide Info Indicator -->
									<div class="slider-indicators">
										<span><i class="fas fa-layer-group me-1"></i> {i + 1} / {len(projects)} • {html.escape(p['short_name'])}</span>
									</div>
								</div>
							</div>

						</div>

						<!-- Row 2: Responsibilities -->
						<div class="p-4 rounded border bg-white shadow-sm mb-4">
							<h5 class="fw-bold text-uppercase mb-3" style="color: #434e5e; border-bottom: 2px solid #58677c; padding-bottom: 0.5rem; letter-spacing: 0.05rem;">
								<i class="fas fa-tasks me-2 text-primary"></i>{html.escape(lbl_responsibilities)}
							</h5>
							<ul class="ps-3 mb-0 small" style="color: #4a5568; line-height: 1.75;">''')
        for b in p['bullets']:
            out.append(f'\t\t\t\t\t\t\t\t<li class="mb-2">{html.escape(b)}</li>')
        out.append(f'''							</ul>
						</div>

					</div>''')

    out.append(f'''
				</div>

				<hr class="my-4">

				<!-- Bottom: More Projects Gallery -->
				<section class="mt-4">
					<h5 class="fw-bold text-uppercase mb-3" style="color: #434e5e; letter-spacing: 0.05rem;">
						<i class="fas fa-th-large me-2 text-primary"></i>{html.escape(lbl_more_projects)}
					</h5>

					<div class="row g-3">''')

    for i, p in enumerate(projects):
        active_cls = 'active' if i == 0 else ''
        out.append(f'''
						<div class="col-12 col-sm-6 col-lg-4">
							<div class="card h-100 border shadow-sm thumb-card {active_cls}" data-target="{p['id']}">
								<div style="height: 140px; overflow: hidden; background: #0e1117;" class="rounded-top">
									<img src="{p['image']}" alt="{html.escape(p['name'])}" style="width: 100%; height: 100%; object-fit: cover;">
								</div>
								<div class="card-body p-3">
									<h6 class="fw-bold mb-1" style="color: #434e5e; font-size: 0.95rem;">{html.escape(p['short_name'])}</h6>
									<div class="text-primary small fw-semibold mb-2">{html.escape(p['role'])}</div>
									<p class="card-text text-muted small mb-0" style="font-size: 0.8rem; line-height: 1.4;">
										{html.escape(p['tagline'])}
									</p>
								</div>
							</div>
						</div>''')

    out.append(f'''
					</div>
				</section>

			</article>

		</div>
	</div>

	<!-- ===== Modern Deep-Slate Footer ===== -->
	<footer class="site-footer">
		<div class="site-footer__container">
			<div class="site-footer__top">
				<div>
					<div class="site-footer__brand-title">{html.escape(nav_brand_name)}</div>
					<div class="site-footer__brand-subtitle">{html.escape(nav_brand_role)}</div>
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
				<div>&copy; 2026 {html.escape(nav_brand_name)}. {html.escape(footer_rights)}</div>
				<ul class="site-footer__nav">
					<li><a href="{link_home}">{html.escape(nav_home)}</a></li>
					<li><a href="{link_portfolio}">{html.escape(nav_portfolio)}</a></li>
					<li><a href="{link_resume}">{html.escape(nav_resume)}</a></li>
					<li><a href="{link_docs}">{html.escape(nav_docs)}</a></li>
					<li><a href="{link_ai}">{html.escape(nav_ai)}</a></li>
				</ul>
			</div>
		</div>
	</footer>''')

    out.append('''
	<!-- ===== Lightbox Modal ===== -->
	<div class="lightbox-overlay" id="lightboxOverlay">
		<button class="lightbox-close" aria-label="Close"><i class="fas fa-times"></i></button>
		<img src="" alt="" id="lightboxImage">
		<div class="lightbox-title" id="lightboxTitle"></div>
	</div>

	<script>
		// Lightbox
		const lightboxOverlay = document.getElementById('lightboxOverlay');
		const lightboxImage = document.getElementById('lightboxImage');
		const lightboxTitle = document.getElementById('lightboxTitle');

		document.querySelectorAll('.image-zoom-btn').forEach(btn => {
			btn.addEventListener('click', (e) => {
				e.stopPropagation();
				const src = btn.getAttribute('data-lightbox-src');
				const alt = btn.getAttribute('data-lightbox-alt') || '';
				lightboxImage.src = src;
				lightboxImage.alt = alt;
				lightboxTitle.textContent = alt;
				lightboxOverlay.classList.add('active');
				document.body.style.overflow = 'hidden';
			});
		});

		function closeLightbox() {
			lightboxOverlay.classList.remove('active');
			document.body.style.overflow = '';
			lightboxImage.src = '';
		}

		lightboxOverlay.querySelector('.lightbox-close').addEventListener('click', closeLightbox);
		lightboxOverlay.addEventListener('click', (e) => {
			if (e.target === lightboxOverlay) closeLightbox();
		});
		document.addEventListener('keydown', (e) => {
			if (e.key === 'Escape' && lightboxOverlay.classList.contains('active')) closeLightbox();
		});

		// Interactive Project Switcher
		const navBtns = document.querySelectorAll('.project-nav-btn');
		const thumbCards = document.querySelectorAll('.thumb-card');
		const showcases = document.querySelectorAll('.project-showcase');

		function switchProject(targetId) {
			// Update nav buttons
			navBtns.forEach(btn => {
				btn.classList.toggle('active', btn.getAttribute('data-target') === targetId);
			});
			// Update thumb cards
			thumbCards.forEach(card => {
				card.classList.toggle('active', card.getAttribute('data-target') === targetId);
			});
			// Update showcase views
			showcases.forEach(sc => {
				if (sc.id === 'showcase-' + targetId) {
					sc.classList.remove('d-none');
				} else {
					sc.classList.add('d-none');
				}
			});
			// Scroll slightly to showcase top if user clicked from bottom
			const showcaseContainer = document.getElementById('project-container');
			if (showcaseContainer) {
				const rect = showcaseContainer.getBoundingClientRect();
				if (rect.top < 0 || rect.top > window.innerHeight / 2) {
					showcaseContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
				}
			}
		}

		navBtns.forEach(btn => {
			btn.addEventListener('click', () => {
				switchProject(btn.getAttribute('data-target'));
			});
		});

		thumbCards.forEach(card => {
			card.addEventListener('click', () => {
				switchProject(card.getAttribute('data-target'));
			});
		});

		// Hero Slider Arrow Navigation
		document.querySelectorAll('.slider-btn').forEach(btn => {
			btn.addEventListener('click', (e) => {
				e.stopPropagation();
				const target = btn.getAttribute('data-target');
				if (target) switchProject(target);
			});
		});

		// Keyboard Arrow Navigation
		document.addEventListener('keydown', (e) => {
			const projectIds = Array.from(document.querySelectorAll('.project-showcase')).map(el => el.id.replace('showcase-', ''));
			const activeBtn = document.querySelector('.project-nav-btn.active');
			if (!activeBtn) return;
			const currentId = activeBtn.getAttribute('data-target');
			const currentIndex = projectIds.indexOf(currentId);
			if (e.key === 'ArrowRight') {
				const nextIndex = (currentIndex + 1) % projectIds.length;
				switchProject(projectIds[nextIndex]);
			} else if (e.key === 'ArrowLeft') {
				const prevIndex = (currentIndex - 1 + projectIds.length) % projectIds.length;
				switchProject(projectIds[prevIndex]);
			}
		});

		// Mobile Burger
		const burger = document.querySelector('.site-nav__burger');
		const menu = document.querySelector('.site-nav__menu');
		if (burger && menu) {
			burger.addEventListener('click', () => menu.classList.toggle('open'));
		}
	</script>
</body>
</html>''')

    return '\n'.join(out)

# Generate and save all 3
for lang, out_name in [('ru', 'portfolio.html'), ('en', 'portfolio-en.html'), ('ua', 'portfolio-ua.html')]:
    full_html = generate_portfolio_html(lang)
    target_path = os.path.join(base_dir, out_name)
    with open(target_path, 'w', encoding='utf-8') as f:
        f.write(full_html)
    print(f'Successfully generated {out_name}: {len(full_html)} bytes')
