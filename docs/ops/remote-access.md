# Remote and room access

Three ways to reach the app: this laptop (`127.0.0.1`), the room LAN, or a temporary tunnel. LAN is the default for a session; a tunnel is for testing.

## LAN mode

`scripts/serve.ps1` builds the web app and binds `0.0.0.0:8000`, so other devices on the same network can reach it.

1. Connect the laptop and the devices to the room Wi-Fi.
2. Run `.\scripts\serve.ps1`. It prints the LAN addresses and warns if the network is marked **Public**.
3. On Windows, allow Python on **private networks only** once per network:

```powershell
New-NetFirewallRule -DisplayName "BIOGLOW 8000" -Direction Inbound `
  -Protocol TCP -LocalPort 8000 -Profile Private -Action Allow
```

4. Open the printed `http://192.168.x.x:8000` on a phone or tablet.
5. Coach → **Share** shows the reachable addresses, a QR code, and a copy button.

Four clients is the supported room size. There is no WebSocket requirement; each device is an ordinary browser.

Never expose port 8000 on a public network. If `serve.ps1` warns about a Public profile, switch the network to Private before continuing.

## Run detached

For a session where you want to close the terminal, start everything in the background:

```powershell
.\scripts\start-background.ps1 -Domain tattle-bonnet-chapter.ngrok-free.dev
```

- Starts uvicorn and ngrok detached, with logs and PID files under `data\status\`.
- The server survives closing the terminal window.
- Check `data\status\server.log` and `data\status\ngrok.log` if something looks wrong.
- Stop both with `.\scripts\stop-background.ps1`.

It does **not** survive a Windows logoff or reboot. If you want that, register `start-background.ps1` with Task Scheduler at logon (or run uvicorn under a service wrapper such as NSSM). Auto-start the LAN server, not the tunnel: a public URL should exist only while you are deliberately testing.

## Share page and QR

Coach → **Share** lists the current origin and every private LAN address, and generates the QR **on this laptop**; nothing is uploaded.

- Pick the address a phone can reach, then scan.
- A tunnel address rotates, so regenerate the QR after every tunnel restart. There is no stable printed code on the free tier.
- Children still need the team code; coaches still need the PIN. A QR is a shortcut, not access.

## Tunnel mode (testing only)

`scripts/tunnel.ps1` wraps ngrok. Authentication is configured once per machine:

```powershell
ngrok config add-authtoken <token>
```

Then, with `serve.ps1` running in another terminal:

```powershell
.\scripts\tunnel.ps1
```

The free tier:

- shows an ngrok interstitial warning page;
- rotates the public URL on every restart unless you reserve a free static domain;
- is acceptable for testing, **not** for a session with children.

### Reserved free domain

Free ngrok includes one static domain. Pass it to the script and the public
address stops changing:

```powershell
.\scripts\tunnel.ps1 -Domain tattle-bonnet-chapter.ngrok-free.dev
# equivalent to: ngrok http 8000 --url https://tattle-bonnet-chapter.ngrok-free.dev
```

The port must match the server. This app listens on **8000**; `ngrok http 8080`
tunnels an empty port. With a reserved domain the QR is stable: open the coach
**Share** page once through the public URL and reuse that code.

Rotate the team code after sharing a tunnel URL (coach panel → **Sign-in codes**), and stop ngrok when the test ends. For regular remote use, use a paid reserved domain or Cloudflare Tunnel with Access; the requirements are the same: HTTPS only, team code + coach PIN, rate limits, no indexing.

## What is always on

- **Security headers**: `X-Robots-Tag: noindex, nofollow`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, a restrictive CSP, `Permissions-Policy` (microphone only for this origin), and HSTS when the request arrives over HTTPS.
- **Proxy awareness**: `serve.ps1` runs uvicorn with `--proxy-headers --forwarded-allow-ips=127.0.0.1`, so `X-Forwarded-Proto: https` from ngrok produces HTTPS cookies and HSTS.
- **Rate limits**: 30 questions per minute per kid session; five wrong coach PINs lock sign-in for about a minute.
- **Idle logout**: 15 minutes without real user input for members, pending sessions, and coaches; 2 hours for visitors.
- **Guest entry**: visitors join without a code and can open session boards, games, and builds. Avatars, profiles, projects, and every coach surface stay behind the team code and PIN. Guest creation is limited to 10 per minute per client.
- **No-store** on the HTML shell and every `/api/` response.

A tunnel does not weaken the team code or coach PIN, but it does publish guest mode: anyone with the URL can browse sessions and builds without a code, while member data stays gated. Stop the tunnel after testing.

## Manual acceptance

These need a human and devices:

- [ ] Four LAN clients load the app and sign in with the team code.
- [ ] The QR opens the app on a phone.
- [ ] A tunnel URL prompts for the team code; no page works without it.
- [ ] `curl -I http://<lan-ip>:8000/` shows `X-Robots-Tag: noindex, nofollow`.
- [ ] 31 questions from one session inside a minute return `429 RATE_LIMITED`.

## Troubleshooting

| Symptom | Action |
|---|---|
| Phone cannot reach the LAN address | Check the laptop and phone are on the same network; allow Python on Private; disable client isolation on guest Wi-Fi. |
| Tunnel returns 502 | ngrok is pointed at the wrong port. The app listens on 8000, not 8080. |
| `serve.ps1` warns Public | Switch the network profile to Private; do not continue on Public. |
| QR scans to the wrong host | Pick the LAN address in **Share**, or reopen Share after a tunnel restart. |
| Tunnel page shows an ngrok warning | Expected on the free tier; continue through it for testing. |
| Cookies rejected over the tunnel | Confirm uvicorn is running with `--proxy-headers`; the `secure` flag follows `X-Forwarded-Proto`. |
| HSTS missing | Requests are arriving over HTTP; HSTS is only sent for HTTPS. |
| No read-aloud audio on iPhone | The app claims a playback audio session on tap, which normally bypasses the ringer switch. If it is still silent: turn the side switch off silent, raise media volume, disconnect Bluetooth, and confirm another video plays sound in Safari. Older iOS versions may still mute Web Speech. |
| 429 during a demo | That is the per-session rate limit; wait a minute or use another session. |
