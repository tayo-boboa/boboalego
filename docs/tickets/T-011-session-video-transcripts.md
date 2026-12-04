# T-011 - Session video transcripts

- **Milestone:** M2
- **Status:** Done
- **GitHub issue:** [#11](https://github.com/tayo-boboa/boboalego/issues/11)
- **Depends on:** T-002, T-005
- **Spec:** 0002 §4.5; 0007 §5; NFR-04
- **Estimate:** 0.5 day

## Goal

Transcribe the 11 session videos with timestamps and redaction.

## Scope

- Whisper transcription; ffmpeg fallback for large files.
- Timestamped segments and plain text.
- Align each video to its session.
- Redact names and locations before indexing.
- Delete temporary audio.

## Deliverables

- `src/bioglow/ingest/video.py`
- `scripts/transcribe_videos.py`
- `data/raw/{doc_id}/transcript.json`

## Acceptance

- [x] 11 transcripts are produced.
- [x] Every segment has start and end times.
- [x] No audio file remains after transcription.
- [x] Redaction removes detected personal data.

## Real-run evidence

- 11/11 transcripts written under `data/raw/video-*/transcript.json`.
- Total segments: 509; every segment has float `start`/`end` with `end >= start`.
- Durations range from 229.0 s to 510.5 s.
- Redactions applied: 9 URLs across videos 1, 5, and 6; no detected emails, phones, postcodes, names, or locations in the remaining transcripts.
- No `.wav` files remain under `data/raw`.
- Provider run: `gemini-3.6-flash` (structured JSON segments).

## Closeout notes

- All 11 session videos are present and each is under the 25 MB API limit.
- `transcribe_video` sends small files directly; larger files use a temporary mono 16 kHz WAV via ffmpeg and delete it in `finally`.
- `OpenAIWhisperTranscriber` requests `verbose_json` with segment timestamps.
- `GeminiTranscriber` is the owner-approved fallback: it sends the MP4 inline and requests structured JSON `{start,end,text}` segments. Gemini timestamps may be less precise than Whisper.
- `write_transcript` redacts emails, URLs, phones, postcodes, name phrases, and location phrases before writing JSON.
- `transcribe_documents` maps `silde-Intro` to `video-intro` and `silde-N` to `video-N`, in numeric session order.
- Run `python scripts/transcribe_videos.py` after setting `OPENAI_API_KEY` or `GEMINI_API_KEY`; the CLI prefers OpenAI Whisper when both are present and falls back to Gemini otherwise.

## TDD evidence

- 10 focused tests cover session filename alignment, PII redaction, name/location redaction, transcript JSON writing, large-file temporary-audio deletion, direct small-file transcription, OpenAI verbose-JSON parsing, Gemini structured-segment parsing, and multi-video orchestration.
- Full suite and focused Ruff/strict mypy checks pass.
- The real CLI run used Gemini and wrote all 11 transcripts; the earlier no-key error path remains covered by the provider-selection logic.
