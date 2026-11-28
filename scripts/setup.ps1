$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Python launcher not found. Install Python 3.12 first."
}

$version = py -3.12 --version 2>$null
if (-not $version) {
    throw "Python 3.12 not found. Run: winget install -e --id Python.Python.3.12 --scope user"
}

if (-not (Test-Path ".venv")) {
    py -3.12 -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

Write-Host ""
Write-Host "Environment ready."
Write-Host "Activate with: .venv\Scripts\Activate.ps1"
