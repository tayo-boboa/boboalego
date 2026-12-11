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

Write-Host "Serving BIOGLOW on http://0.0.0.0:8000"
& $python -m uvicorn bioglow.api.main:app --host 0.0.0.0 --port 8000
