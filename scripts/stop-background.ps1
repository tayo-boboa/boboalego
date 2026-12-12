# Stop the background server and ngrok started by start-background.ps1.

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$status = Join-Path $root "data\status"

function Stop-FromPidFile([string]$name) {
    $file = Join-Path $status "$name.pid"
    if (-not (Test-Path $file)) {
        Write-Host "$name is not running (no PID file)."
        return
    }
    $processId = [int](Get-Content $file)
    $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
    if ($process) {
        Stop-Process -Id $processId -Force
        Write-Host "Stopped $name (PID $processId)."
    } else {
        Write-Host "$name was not running; removed stale PID file."
    }
    Remove-Item $file -ErrorAction SilentlyContinue
}

Stop-FromPidFile "ngrok"
Stop-FromPidFile "server"
