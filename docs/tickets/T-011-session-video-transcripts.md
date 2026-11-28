# T-011 - Session video transcripts

- **Milestone:** M2
- **Status:** Todo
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
- `data/raw/{doc_id}/transcript.json`

## Acceptance

- [ ] 11 transcripts are produced.
- [ ] Every segment has start and end times.
- [ ] No audio file remains after transcription.
- [ ] Redaction removes detected personal data.
