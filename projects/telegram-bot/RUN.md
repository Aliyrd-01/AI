# Run — запуск Telegram-бота

## Одним кликом

Двойной клик по файлу:

```
Run.cmd
```

Он поднимает в фоне два процесса и пишет статус:

| Что | Файл | Где |
|---|---|---|
| RAG API (порт 8000) | `module_12_api.py` | `D:\AI\portfolio\hub\rag` |
| Telegram-бот | `python -m bot` | эта папка |

`Run.cmd` вызывает `run-bot.ps1` — его отдельно запускать не нужно.

Окно со статусом можно закрыть: процессы остаются работать в фоне.
Если бот уже запущен, второй экземпляр не создаётся.

Первый запуск RAG API занимает 1–3 минуты (загружаются модели) — скрипт ждёт
до 3 минут и только потом пишет `OK` или `ERROR`. Не закрывай окно раньше.

## Вручную (без скрипта)

Два окна PowerShell, оба не закрывать:

```powershell
cd D:\AI\portfolio\hub\rag
python module_12_api.py --port 8000
```

```powershell
cd D:\AI\portfolio\projects\telegram-bot
python -m bot
```

## Проверка

В Telegram: `/health` — состояние базы знаний, `/stats` — остаток лимита.

Или в PowerShell:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match '-m bot' }
```

## Логи

- `logs\bot.jsonl` — события бота (JSON на строку)
- `logs\bot.out.log`, `logs\bot.err.log` — вывод процесса
- `hub\rag\logs\api.out.log`, `hub\rag\logs\api.err.log` — RAG API

## Остановить

```powershell
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "-m bot|module_12_api.py" } | ForEach-Object { Stop-Process -Id $_.ProcessId }
```

## Если компьютер перезагрузился

Запустить `Run.cmd` снова. Для автозапуска можно положить ярлык на `Run.cmd` в папку автозагрузки Windows.

На VPS оба процесса ставятся системными службами — `Run.cmd` там не нужен, бот стартует сам.
