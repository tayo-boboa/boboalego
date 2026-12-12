$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js 20+ is required for the web build."
}

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Python environment missing. Run .\scripts\setup.ps1 first."
}

if (-not (Test-Path "web\node_modules")) {
    Push-Location web
    try {
        if (Test-Path "package-lock.json") {
            npm ci
        } else {
            npm install
        }
    } finally {
        Pop-Location
    }
}

Push-Location web
try {
    npm run build
} finally {
    Pop-Location
}

$addresses = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
        $_.InterfaceAlias -notmatch "vEthernet|Loopback|WSL|Hyper-V|VirtualBox|VMware" -and
        $_.IPAddress -notlike "127.*" -and
        ($_.IPAddress -like "10.*" -or $_.IPAddress -like "192.168.*" -or $_.IPAddress -match "^172\.(1[6-9]|2[0-9]|3[01])\.")
    } |
    Select-Object -ExpandProperty IPAddress

$profiles = Get-NetConnectionProfile -ErrorAction SilentlyContinue
$public = @($profiles | Where-Object { $_.NetworkCategory -eq "Public" })

Write-Host "Serving BIOGLOW on http://0.0.0.0:8000" -ForegroundColor Cyan
if ($addresses) {
    Write-Host "LAN addresses:" -ForegroundColor Cyan
    foreach ($address in $addresses) {
        Write-Host "  http://${address}:8000"
    }
} else {
    Write-Host "No private LAN address detected; connect this laptop to the room network." -ForegroundColor Yellow
}

if ($public.Count -gt 0) {
    Write-Host "WARNING: a network is marked Public. Switch it to Private before a session." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "First time on a new network, allow Python on private networks (admin PowerShell):" -ForegroundColor Yellow
Write-Host '  New-NetFirewallRule -DisplayName "BIOGLOW 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Profile Private -Action Allow'
Write-Host ""

& $python -m uvicorn bioglow.api.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips=127.0.0.1
