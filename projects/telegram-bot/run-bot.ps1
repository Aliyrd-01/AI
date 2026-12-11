# Starts the RAG API and the Telegram bot in the background.
# Double-click Run.cmd instead of running this file directly.
$ErrorActionPreference = "Stop"

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$rag = (Resolve-Path (Join-Path $here "..\..\hub\rag")).Path
$logDir = Join-Path $here "logs"
$ragLogDir = Join-Path $rag "logs"
New-Item -ItemType Directory -Force -Path $logDir, $ragLogDir | Out-Null

function Test-Port {
    param([int]$Port)
    try {
        $client = New-Object Net.Sockets.TcpClient
        $client.Connect("127.0.0.1", $Port)
        $client.Close()
        return $true
    } catch {
        return $false
    }
}

function Get-BotProcess {
    Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match "-m\s+bot(\s|$)" }
}

Write-Host "Checking RAG API on port 8000..."
if (-not (Test-Port 8000)) {
    Start-Process -FilePath "python" `
        -ArgumentList "module_12_api.py", "--port", "8000" `
        -WorkingDirectory $rag -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $ragLogDir "api.out.log") `
        -RedirectStandardError (Join-Path $ragLogDir "api.err.log")
    Write-Host "RAG API: started"
} else {
    Write-Host "RAG API: already running"
}

Write-Host "Checking the Telegram bot..."
if (-not (Get-BotProcess)) {
    Start-Process -FilePath "python" `
        -ArgumentList "-m", "bot" `
        -WorkingDirectory $here -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logDir "bot.out.log") `
        -RedirectStandardError (Join-Path $logDir "bot.err.log")
    Write-Host "Bot: started"
} else {
    Write-Host "Bot: already running"
}

Write-Host ""
Write-Host "Waiting for the RAG API (the first start loads the models, up to 2-3 minutes)..."

$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline -and -not (Test-Port 8000)) {
    Start-Sleep -Seconds 2
}

$portOk = Test-Port 8000
$bot = Get-BotProcess
Write-Host ""
if ($bot -and $portOk) {
    Write-Host ("OK. Bot is running (PID {0}), RAG API listens on port 8000." -f $bot.ProcessId)
} else {
    if (-not $portOk) { Write-Host "ERROR: RAG API is not listening on port 8000. See hub\rag\logs\api.err.log" }
    if (-not $bot) { Write-Host "ERROR: the bot did not start. See logs\bot.err.log" }
}
if (Test-Path (Join-Path $logDir "bot.jsonl")) {
    $last = Get-Content (Join-Path $logDir "bot.jsonl") -Tail 1 -ErrorAction SilentlyContinue
    if ($last) { Write-Host ("Last event log record: {0}" -f $last) }
}
