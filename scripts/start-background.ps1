# Start the server (and optionally ngrok) detached from the terminal.
#
# Closing the terminal no longer stops them. Logs and PID files live under
# data/status/. Use stop-background.ps1 to stop cleanly.
#
# This does not survive a Windows logoff or reboot. For that, see the
# Task Scheduler note in docs/ops/remote-access.md.

param(
    [int]$Port = 8000,
    [string]$Domain = "",
    [switch]$SkipBuild,
    [switch]$NoTunnel
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$status = Join-Path $root "data\status"
New-Item -ItemType Directory -Force -Path $status | Out-Null

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Python environment missing. Run .\scripts\setup.ps1 first."
}

function Get-PidFile([string]$name) {
    Join-Path $status "$name.pid"
}

function Stop-Existing([string]$name) {
    $file = Get-PidFile $name
    if (-not (Test-Path $file)) { return }
    $existing = [int](Get-Content $file -ErrorAction SilentlyContinue)
    if ($existing) {
        $process = Get-Process -Id $existing -ErrorAction SilentlyContinue
        if ($process) {
            throw "$name is already running (PID $existing). Run .\scripts\stop-background.ps1 first."
        }
    }
    Remove-Item $file -ErrorAction SilentlyContinue
}

Stop-Existing "server"
Stop-Existing "ngrok"

if (-not $SkipBuild) {
    if (-not (Test-Path "web\node_modules")) {
        Push-Location web
        try { npm ci } finally { Pop-Location }
    }
    Push-Location web
    try { npm run build } finally { Pop-Location }
}

$serverLog = Join-Path $status "server.log"
$serverErr = Join-Path $status "server.err.log"
$server = Start-Process `
    -FilePath $python `
    -ArgumentList @(
        "-m", "uvicorn", "bioglow.api.main:app",
        "--host", "0.0.0.0",
        "--port", "$Port",
        "--proxy-headers",
        "--forwarded-allow-ips=127.0.0.1"
    ) `
    -WorkingDirectory $root `
    -RedirectStandardOutput $serverLog `
    -RedirectStandardError $serverErr `
    -WindowStyle Hidden `
    -PassThru
Set-Content (Get-PidFile "server") $server.Id

$healthy = $false
for ($attempt = 0; $attempt -lt 40; $attempt++) {
    Start-Sleep -Milliseconds 500
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/health" -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) { $healthy = $true; break }
    } catch {
        # still starting
    }
}
if (-not $healthy) {
    throw "Server did not become healthy. See $serverErr"
}

$addresses = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
        $_.InterfaceAlias -notmatch "vEthernet|Loopback|WSL|Hyper-V|VirtualBox|VMware" -and
        $_.IPAddress -notlike "127.*" -and
        ($_.IPAddress -like "10.*" -or $_.IPAddress -like "192.168.*" -or $_.IPAddress -match "^172\.(1[6-9]|2[0-9]|3[01])\.")
    } |
    Select-Object -ExpandProperty IPAddress

Write-Host "Server running in the background (PID $($server.Id))." -ForegroundColor Cyan
Write-Host "  Local: http://127.0.0.1:$Port"
foreach ($address in $addresses) {
    Write-Host "  LAN:   http://${address}:$Port"
}
Write-Host "  Logs:  $serverLog"

if (-not $NoTunnel) {
    if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
        Write-Host "ngrok is not installed; server only." -ForegroundColor Yellow
    } else {
        if ($Domain -and $Domain -notmatch "^https?://") {
            $Domain = "https://$Domain"
        }
        $ngrokArgs = @("http", "$Port", "--log", "stdout")
        if ($Domain) { $ngrokArgs += @("--url", $Domain) }
        $ngrokLog = Join-Path $status "ngrok.log"
        $ngrokErr = Join-Path $status "ngrok.err.log"
        $ngrok = Start-Process `
            -FilePath "ngrok" `
            -ArgumentList $ngrokArgs `
            -WorkingDirectory $root `
            -RedirectStandardOutput $ngrokLog `
            -RedirectStandardError $ngrokErr `
            -WindowStyle Hidden `
            -PassThru
        Set-Content (Get-PidFile "ngrok") $ngrok.Id
        Write-Host "ngrok running in the background (PID $($ngrok.Id))." -ForegroundColor Cyan
        if ($Domain) {
            Write-Host "  Public: $Domain"
        } else {
            Write-Host "  Public URL rotates; read it from $ngrokLog"
        }
        Write-Host "  Logs:   $ngrokLog"
    }
}

Write-Host ""
Write-Host "Stop with: .\scripts\stop-background.ps1" -ForegroundColor Yellow
