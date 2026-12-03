$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$pidPath = Join-Path $projectRoot '.local/server.pid'
if (!(Test-Path -LiteralPath $pidPath)) { Write-Output 'Фоновый сервер проекта не найден'; return }
$serverProcessId = [int](Get-Content -LiteralPath $pidPath)
$serverProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$serverProcessId"
if ($serverProcess -and $serverProcess.CommandLine.Contains($projectRoot) -and $serverProcess.CommandLine.Contains('ru.parkly.server.ApplicationKt')) {
    Stop-Process -Id $serverProcessId
    Write-Output 'Фоновый сервер проекта остановлен'
} elseif ($serverProcess) {
    throw 'PID уже принадлежит другому процессу; он не будет остановлен'
} else { Write-Output 'Сервер уже остановлен' }
