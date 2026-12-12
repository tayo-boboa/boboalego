import { useEffect, useState } from 'react'
import QRCode from 'qrcode'
import { ApiRequestError, getCoachNetwork, type CoachNetwork } from '../api'

type CoachQrProps = {
  onClose: () => void
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message
  return 'The share address could not be loaded. Try again.'
}

export default function CoachQr({ onClose }: CoachQrProps) {
  const [network, setNetwork] = useState<CoachNetwork | null>(null)
  const [selected, setSelected] = useState<string>('')
  const [qr, setQr] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    let cancelled = false
    getCoachNetwork()
      .then((body) => {
        if (cancelled) return
        setNetwork(body)
        setSelected(body.origin)
      })
      .catch((caught) => {
        if (!cancelled) setError(errorMessage(caught))
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!selected) return
    let cancelled = false
    QRCode.toDataURL(selected, {
      margin: 1,
      width: 260,
      errorCorrectionLevel: 'M',
    })
      .then((url) => {
        if (!cancelled) setQr(url)
      })
      .catch(() => {
        if (!cancelled) setQr(null)
      })
    return () => {
      cancelled = true
    }
  }, [selected])

  async function copy() {
    if (!selected) return
    try {
      await navigator.clipboard.writeText(selected)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2500)
    } catch {
      setError('Copy failed. Read the address out loud instead.')
    }
  }

  const addresses = network
    ? Array.from(new Set([network.origin, ...network.lan_urls]))
    : []
  const isTunnel =
    network !== null &&
    (network.scheme === 'https' || !network.host.startsWith('127.0.0.1'))

  return (
    <main className="site-width coach-main">
      <div className="coach-head">
        <div>
          <p className="eyebrow">Coach</p>
          <h1>Share this app</h1>
          <p className="coach-sub">
            Open the address on a room device. Members need the team code;
            guests can join without one; coaches still need the PIN.
          </p>
        </div>
        <div className="coach-head__actions">
          <button className="button button--quiet" type="button" onClick={onClose}>
            Workspace
          </button>
        </div>
      </div>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      <div className="coach-split">
        <section className="coach-detail">
          <h2>Address</h2>
          <div className="share-addresses">
            {addresses.map((address) => (
              <label className="share-address" key={address}>
                <input
                  type="radio"
                  name="share-address"
                  checked={selected === address}
                  onChange={() => setSelected(address)}
                />
                <code>{address}</code>
              </label>
            ))}
            {network && network.lan_urls.length === 0 ? (
              <p className="capture-meta">
                No private LAN address detected. Start the server with
                `serve.ps1` (binds `0.0.0.0`) and connect this laptop to the
                room network.
              </p>
            ) : null}
          </div>
          <div className="capture-actions">
            <button
              className="button button--primary"
              type="button"
              onClick={() => void copy()}
              disabled={!selected}
            >
              {copied ? 'Copied' : 'Copy address'}
            </button>
          </div>
          <p className="sr-only" role="status" aria-live="polite">
            {copied ? 'Address copied.' : ''}
          </p>

          {isTunnel ? (
            <p className="error-banner" role="status">
              This looks like a tunnel or remote address. Free ngrok changes the
              URL on every restart and shows an interstitial, so use it for
              testing only, and re-open this page after a restart to get a fresh
              QR code.
            </p>
          ) : null}
        </section>

        <section className="coach-detail share-qr">
          <h2>QR code</h2>
          {qr ? (
            <img
              src={qr}
              alt={`QR code for ${selected}`}
              width={260}
              height={260}
            />
          ) : (
            <p className="coach-empty">QR generation is unavailable.</p>
          )}
          <p className="coach-mono">{selected}</p>
          <p className="capture-meta">
            Scan with a phone camera. The code is generated on this laptop; no
            address leaves it.
          </p>
        </section>
      </div>

      <section className="coach-detail share-notes">
        <h2>Before a session</h2>
        <ul>
          <li>Use the LAN address for room devices; it needs no internet.</li>
          <li>
            Windows Firewall: allow Python on private networks only. Public
            networks should warn and be avoided.
          </li>
          <li>
            A tunnel exposes the app to the internet, including guest mode. It
            does not expose avatars, profiles, or projects, but anyone with the
            URL can browse sessions and builds. Turn it off when the session
            ends and rotate the team code if it was shared.
          </li>
          <li>
            Rate limits and no-index headers are always on; they are not a
            substitute for the team code and coach PIN.
          </li>
        </ul>
      </section>
    </main>
  )
}
