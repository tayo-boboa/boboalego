# 0007 — Media and Video Specification

- **Status:** Complete — ready for tickets
- **Version:** 1.0
- **Date:** 2026-11-28
- **Depends on:** design §10, ADR-0005
- **Umbrella requirements:** FR-11–FR-13, NFR-04

## 1. Scope

Project upload, transcription, keyframe captioning, GoHighLevel hosting, in-app playback, project memory, and the light editor.

## 2. Upload

| Constraint | Value |
|---|---|
| Duration | ≤ 120 s |
| Size | ≤ 100 MB |
| Formats | MP4, WebM, MOV |
| Resolution | ≤ 1080p |
| Audio | required for transcript |
| Recording | webcam or file picker |
| Client trim | MediaRecorder or `<video>` bounds; server fallback |

Flow:

1. Record or choose.
2. Trim.
3. Title, session, skill chips.
4. Preview.
5. Submit → `status=pending`.
6. Coach approval → `approved` → gallery.

Validation: MIME sniffing, `ffprobe` duration and codec check, size check, malware scan optional.

## 3. Local storage

```
data/media/{project_id}/source.{ext}
data/media/{project_id}/audio.wav
data/media/{project_id}/transcript.json
data/media/{project_id}/keyframe-{1,2,3}.jpg
data/media/{project_id}/captions.srt
data/media/{project_id}/render.mp4
```

Working copies remain local; GHL is the playback host.

## 4. GoHighLevel adapter

The adapter isolates GHL so the vendor can be replaced.

```python
class MediaHost(Protocol):
    def upload(self, path: Path, title: str) -> UploadResult: ...
    def delete(self, ghl_id: str) -> None: ...
    def playback_url(self, ghl_id: str) -> str: ...
```

Implementation notes:

- Base host: `services.leadconnectorhq.com`.
- Auth: location-scoped bearer token; location ID in configuration.
- API version header as required by the current GHL API; confirm paths against live docs at implementation.
- Upload multipart, then attach to the media library.
- Store `ghl_id` and `playback_url` in `projects`.
- On failure: keep the local file, set `status=pending_upload`, show a coach retry action.
- Never write the URL to logs or docs outside the database.
- Embed with a plain `<video>` or the GHL player URL; if embedding is blocked, open the player in a coach-approved frame.

**Accepted risk:** GHL media URLs may be shareable CDN links. Mitigations: coach approval, no public gallery, no indexing, short retention, delete-on-request.

## 5. Transcription

- Extract mono 16 kHz WAV with ffmpeg.
- Send to Whisper; request segment timestamps.
- Store `transcript.json` with `{start, end, text}` segments and a plain-text form.
- Redaction pass: replace detected child names, school names, and locations with "a team member" before storing or indexing.
- If transcription fails, keep the clip `pending` and show "Transcript failed — retry".
- Do not retain audio after transcript generation; delete `audio.wav`.

## 6. Keyframes and captions

- Extract frames at 10%, 50%, and 90% of duration.
- Vision prompt: "Describe what the team built and what is visible. Do not identify people. Do not invent parts."
- Store three captions in `keyframes_json`.
- Captions: generate SRT from transcript segments; auto-wrap at 42 characters per line, max 2 lines.
- The child can edit caption text in the editor.

## 7. Project memory

Index into `bioglow_v1`:

- One chunk per transcript segment group (30–60 s), `doc_type=project` with `project_id` metadata.
- One chunk per keyframe caption.
- Metadata: `project_id`, `session`, `visibility=kid` (team-level), `approved` follows the project.
- No member attribution in the retrieved text; recall is team-level.
- On project delete, remove its chunks.

## 8. Light editor

### v1

- Trim start/end.
- Auto-captions, editable.
- Title card: text, colour, icon.
- Export to MP4 (H.264/AAC, 720p, 30 fps).

Render pipeline:

1. Validate edits.
2. Write SRT.
3. Generate title card image.
4. ffmpeg filter graph: trim, scale, overlay title for 2 s, burn or sidecar captions.
5. Output `render.mp4`; update project.
6. Job states: `queued`, `running`, `done`, `failed`; progress percentage.

### v1.1

- One transition (crossfade 0.5 s) between two clips using `xfade`.
- No multi-track, effects library, or colour grading.

## 9. Moderation and approval

- Coach sees pending clips with thumbnail, transcript excerpt, and duration.
- Actions: approve, reject with reason, delete.
- Rejected clips are hidden from kids and deletable.
- Optional image moderation on keyframes; flag rather than auto-reject.
- No clip appears in the kid gallery before approval.

## 10. Privacy

- Guardian consent notice at club onboarding (owner responsibility).
- No faces required; the app does not identify people.
- Team-private by default.
- Delete on request removes SQLite row, Chroma chunks, local files, and GHL asset.
- Retention: season end + 30 days.

## 11. Failure modes

| Failure | Behavior |
|---|---|
| File too large | Reject with "Trim it to 2 minutes or 100 MB" |
| Unsupported codec | Transcode attempt; if it fails, reject with format guidance |
| GHL unavailable | Keep local; `pending_upload`; coach retry |
| Transcription fails | Keep clip pending; retry action |
| Render fails | Preserve source; show error; retry |
| Keyframe extraction fails | Use a placeholder; flag for coach |
| Quota exceeded | Block new uploads; coach warning |

## 12. Acceptance criteria

| ID | Criterion |
|---|---|
| MED-01 | Upload enforces duration, size, and format |
| MED-02 | Local working copy is created before upload |
| MED-03 | GHL upload failure preserves the local file and offers retry |
| MED-04 | Transcript has timestamps and plain text |
| MED-05 | Three keyframes and captions are stored |
| MED-06 | Project chunks are retrievable by session and title |
| MED-07 | No project chunk contains a child's name |
| MED-08 | Only approved clips appear in the kid gallery |
| MED-09 | Trim, captions, and title card render to a playable MP4 |
| MED-10 | Render job reports progress and failure |
| MED-11 | Delete removes local files, Chroma chunks, and GHL asset |
| MED-12 | Audio WAV is deleted after transcription |
| MED-13 | No GHL URL appears in logs or docs |
| MED-14 | Retention job removes expired media |
