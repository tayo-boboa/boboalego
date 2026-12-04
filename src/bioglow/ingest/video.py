"""Session-video transcription with timestamps and PII redaction."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

_VIDEO_SESSION = re.compile(r"silde[-_ ]?(intro|\d{1,2})\b", re.IGNORECASE)

_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_URL = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)
_PHONE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
_POSTCODE = re.compile(
    r"\b(?:[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}|\d{5}(?:-\d{4})?)\b",
    re.IGNORECASE,
)
_NAME = re.compile(
    r"\b(?:my name is|i am called|i'm called)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?",
    re.IGNORECASE,
)
_LOCATION = re.compile(
    r"\b(?:i live in|i'm from|we live in)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class TranscriptSegment:
    start: float
    end: float
    text: str


@dataclass(frozen=True)
class Transcript:
    doc_id: str
    source_path: str
    sha256: str
    session: int | str | None
    language: str
    model: str
    duration: float | None
    segments: tuple[TranscriptSegment, ...]
    text: str
    redactions: dict[str, int]


@dataclass(frozen=True)
class TranscriberResult:
    text: str
    segments: tuple[TranscriptSegment, ...]
    language: str
    model: str
    duration: float | None = None


class Transcriber(Protocol):
    def transcribe(self, path: Path, *, language: str | None) -> TranscriberResult: ...


class OpenAIWhisperTranscriber:
    """Call OpenAI's audio transcription endpoint with segment timestamps."""

    def __init__(
        self,
        api_key: str,
        *,
        model: str = "whisper-1",
        base_url: str = "https://api.openai.com/v1/audio/transcriptions",
        client_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self._client_factory = client_factory or self._default_client

    @staticmethod
    def _default_client() -> Any:
        import httpx

        return httpx.Client(timeout=120.0)

    def transcribe(self, path: Path, *, language: str | None) -> TranscriberResult:
        source = Path(path)
        data: dict[str, Any] = {
            "model": self.model,
            "response_format": "verbose_json",
            "timestamp_granularities[]": "segment",
        }
        if language:
            data["language"] = language
        with self._client_factory() as client:
            with source.open("rb") as stream:
                response = client.post(
                    self.base_url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    data=data,
                    files={"file": (source.name, stream, "application/octet-stream")},
                )
            response.raise_for_status()
            payload = response.json()
        segments = tuple(
            TranscriptSegment(
                start=float(segment["start"]),
                end=float(segment["end"]),
                text=str(segment["text"]).strip(),
            )
            for segment in payload.get("segments", [])
        )
        duration = payload.get("duration")
        return TranscriberResult(
            text=str(payload.get("text", "")).strip(),
            segments=segments,
            language=str(payload.get("language", "unknown")),
            model=self.model,
            duration=float(duration) if duration is not None else None,
        )


class GeminiTranscriber:
    """Transcribe audio/video through Gemini with structured JSON segments."""

    def __init__(
        self,
        api_key: str,
        *,
        model: str = "gemini-3.6-flash",
        client_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self._client_factory = client_factory or self._default_client

    @staticmethod
    def _default_client() -> Any:
        import httpx

        return httpx.Client(timeout=120.0)

    @staticmethod
    def _mime_type(path: Path) -> str:
        suffix = path.suffix.casefold()
        if suffix == ".mov":
            return "video/quicktime"
        if suffix == ".webm":
            return "video/webm"
        return "video/mp4"

    def transcribe(self, path: Path, *, language: str | None) -> TranscriberResult:
        source = Path(path)
        prompt = (
            "Transcribe the spoken audio in this video. Return only JSON matching "
            "the requested schema. Segment at natural sentence or pause boundaries. "
            "Timestamps are seconds from the start. Do not invent speech."
        )
        if language:
            prompt += f" The expected language is {language}."
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": self._mime_type(source),
                                "data": base64.b64encode(source.read_bytes()).decode(),
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
                "responseSchema": {
                    "type": "OBJECT",
                    "properties": {
                        "language": {"type": "STRING"},
                        "segments": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "start": {"type": "NUMBER"},
                                    "end": {"type": "NUMBER"},
                                    "text": {"type": "STRING"},
                                },
                                "required": ["start", "end", "text"],
                            },
                        },
                    },
                    "required": ["language", "segments"],
                },
            },
        }
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        with self._client_factory() as client:
            response = client.post(url, params={"key": self.api_key}, json=payload)
            response.raise_for_status()
            body = response.json()
        raw_text = str(body["candidates"][0]["content"]["parts"][0]["text"]).strip()
        if raw_text.startswith("```"):
            raw_text = raw_text.strip("`")
            raw_text = raw_text.removeprefix("json").strip()
        parsed = json.loads(raw_text)
        segments = tuple(
            TranscriptSegment(
                start=float(segment["start"]),
                end=float(segment["end"]),
                text=str(segment["text"]).strip(),
            )
            for segment in parsed.get("segments", [])
        )
        if not segments:
            raise ValueError("Gemini returned no timestamped segments.")
        return TranscriberResult(
            text=" ".join(segment.text for segment in segments).strip(),
            segments=segments,
            language=str(parsed.get("language", language or "unknown")),
            model=self.model,
            duration=segments[-1].end,
        )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _extract_audio_ffmpeg(source: Path) -> Path:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
        output = Path(handle.name)
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(source),
                "-ac",
                "1",
                "-ar",
                "16000",
                "-f",
                "wav",
                str(output),
            ],
            check=True,
            capture_output=True,
        )
    except Exception:
        output.unlink(missing_ok=True)
        raise
    return output


def transcribe_video(
    path: Path,
    transcriber: Transcriber,
    *,
    language: str | None = None,
    max_bytes: int = 25 * 1024 * 1024,
    audio_extractor: Callable[[Path], Path] | None = None,
) -> Transcript:
    """Transcribe one video, using a temporary mono WAV only when needed."""
    source = Path(path)
    session = video_session(source.name)
    if session is None:
        raise ValueError(f"Cannot align video filename to a session: {source.name}")
    doc_id = f"video-{session}"
    temporary_audio: Path | None = None
    input_path = source
    if source.stat().st_size > max_bytes:
        temporary_audio = (audio_extractor or _extract_audio_ffmpeg)(source)
        input_path = temporary_audio
    try:
        result = transcriber.transcribe(input_path, language=language)
    finally:
        if temporary_audio is not None:
            temporary_audio.unlink(missing_ok=True)
    segments = tuple(
        sorted(result.segments, key=lambda segment: (segment.start, segment.end))
    )
    duration = result.duration
    if duration is None and segments:
        duration = segments[-1].end
    return Transcript(
        doc_id=doc_id,
        source_path=str(source),
        sha256=_sha256(source),
        session=session,
        language=result.language,
        model=result.model,
        duration=duration,
        segments=segments,
        text=result.text,
        redactions={},
    )


def video_session(filename: str) -> int | str | None:
    """Map ``silde-Intro``/``silde-N`` filenames to a session identifier."""
    match = _VIDEO_SESSION.search(Path(filename).stem)
    if not match:
        return None
    value = match.group(1).casefold()
    if value == "intro":
        return "intro"
    number = int(value)
    return number if 1 <= number <= 10 else None


def redact_text(text: str) -> tuple[str, dict[str, int]]:
    """Replace detectable personal data and return category counts."""
    counts: dict[str, int] = {}
    output = text
    for category, pattern, replacement in (
        ("url", _URL, "[REDACTED_URL]"),
        ("email", _EMAIL, "[REDACTED_EMAIL]"),
        ("phone", _PHONE, "[REDACTED_PHONE]"),
        ("postcode", _POSTCODE, "[REDACTED_POSTCODE]"),
        ("name", _NAME, "[REDACTED_NAME]"),
        ("location", _LOCATION, "[REDACTED_LOCATION]"),
    ):
        output, count = pattern.subn(replacement, output)
        if count:
            counts[category] = count
    return output, counts


def _session_order(path: Path) -> tuple[int, int]:
    session = video_session(path.name)
    if isinstance(session, int):
        return (0, session)
    return (1, 0)


def transcribe_documents(
    video_dir: Path,
    data_dir: Path,
    transcriber: Transcriber,
    *,
    pattern: str = "*.mp4",
    language: str | None = None,
) -> tuple[Path, ...]:
    """Transcribe every matching session video and write its transcript JSON."""
    paths: list[Path] = []
    for video in sorted(Path(video_dir).glob(pattern), key=_session_order):
        transcript = transcribe_video(video, transcriber, language=language)
        paths.append(write_transcript(transcript, data_dir))
    return tuple(paths)


def run_video_cli(argv: list[str] | None = None) -> int:
    """Transcribe the session-video folder with the configured Whisper key."""
    import argparse
    import sys

    from bioglow.config import Settings

    parser = argparse.ArgumentParser(description="T-011 session video transcripts.")
    parser.add_argument("--source-dir", type=Path, default=None)
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--language", default=None)
    args = parser.parse_args(argv)
    settings = Settings.from_env()
    if settings.openai_api_key:
        transcriber: Transcriber = OpenAIWhisperTranscriber(
            settings.openai_api_key
        )
        provider = "openai-whisper"
    elif settings.gemini_api_key:
        transcriber = GeminiTranscriber(
            settings.gemini_api_key,
            model=os.environ.get("BIOGLOW_TRANSCRIBE_MODEL", "gemini-3.6-flash"),
        )
        provider = "gemini"
    else:
        print(
            "T-011 error: set OPENAI_API_KEY or GEMINI_API_KEY for transcription.",
            file=sys.stderr,
        )
        return 2
    video_dir = args.source_dir or (
        settings.source_dir / "Team-Curricullum" / "Session-Slides" / "Videos"
    )
    data_dir = args.data_dir or settings.data_dir
    paths = transcribe_documents(
        video_dir,
        data_dir,
        transcriber,
        language=args.language,
    )
    print(f"T-011: wrote {len(paths)} transcript(s) with {provider}")
    return 0


def write_transcript(transcript: Transcript, data_dir: Path) -> Path:
    """Redact and write ``data/raw/{doc_id}/transcript.json``."""
    redacted_segments: list[dict[str, object]] = []
    redactions: dict[str, int] = {}
    for segment in transcript.segments:
        text, counts = redact_text(segment.text)
        for category, count in counts.items():
            redactions[category] = redactions.get(category, 0) + count
        redacted_segments.append(
            {
                "start": float(segment.start),
                "end": float(segment.end),
                "text": text,
            }
        )
    if redacted_segments:
        text = " ".join(str(segment["text"]) for segment in redacted_segments)
    else:
        text, text_counts = redact_text(transcript.text)
        for category, count in text_counts.items():
            redactions[category] = redactions.get(category, 0) + count
    payload = {
        **asdict(transcript),
        "segments": redacted_segments,
        "text": text,
        "redactions": redactions,
    }
    path = Path(data_dir) / "raw" / transcript.doc_id / "transcript.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path
