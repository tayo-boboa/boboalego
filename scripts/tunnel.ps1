# Expose the local server through ngrok (testing only).
#
# The free tier rotates the URL on every restart and shows an interstitial
# warning page. Use it for testing, not for a session with children. The team
# code and coach PIN still apply; rate limits and no-index headers are always on.

param(
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
    throw "ngrok is not installed. Install it from https://ngrok.com/download and run: ngrok config add-authtoken <token>"
}

Write-Host "Starting ngrok for http://127.0.0.1:$Port" -ForegroundColor Cyan
Write-Host "Keep scripts/serve.ps1 running in another terminal." -ForegroundColor Yellow
Write-Host ""
Write-Host "Warnings:" -ForegroundColor Yellow
Write-Host "  - Free ngrok shows an interstitial and changes the URL on every restart."
Write-Host "  - The tunnel exposes this laptop to the internet; stop it after the test."
Write-Host "  - Rotate the team code after sharing a tunnel URL (coach panel -> Sign-in codes)."
Write-Host "  - Open the coach Share page after ngrok starts to get a QR for the current URL."
Write-Host ""

& ngrok http $Port
