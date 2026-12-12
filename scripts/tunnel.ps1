# Expose the local server through ngrok (testing only).
#
# The free tier rotates the URL on every restart and shows an interstitial
# warning page. Use it for testing, not for a session with children. The team
# code and coach PIN still apply; rate limits and no-index headers are always on.

param(
    [int]$Port = 8000,
    [string]$Domain = ""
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
if ($Domain -and $Domain -notmatch "^https?://") {
    $Domain = "https://$Domain"
}
if ($Domain) {
    Write-Host "Reserved domain: $Domain" -ForegroundColor Cyan
    Write-Host "  Open the coach Share page through that URL to get a stable QR code."
} else {
    Write-Host "  No reserved domain given. The free URL changes on every restart; regenerate the QR after each start." -ForegroundColor Yellow
}
Write-Host "  The app must be listening on port $Port (serve.ps1 uses 8000, not 8080)." -ForegroundColor Yellow
Write-Host ""

if ($Domain) {
    & ngrok http $Port --url $Domain
} else {
    & ngrok http $Port
}
