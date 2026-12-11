$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js 20+ is required for the web app."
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

$api = Start-Process `
    -FilePath $python `
    -ArgumentList "-m", "uvicorn", "bioglow.api.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $root `
    -PassThru `
    -NoNewWindow

Write-Host "API: http://127.0.0.1:8000"
Write-Host "Web: http://127.0.0.1:5173"

try {
    Push-Location web
    npm run dev
} finally {
    Pop-Location
    if ($api -and -not $api.HasExited) {
        taskkill /PID $api.Id /T /F | Out-Null
    }
}
