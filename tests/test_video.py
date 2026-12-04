from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bioglow.ingest.video import (  # noqa: E402
    GeminiTranscriber,
    OpenAIWhisperTranscriber,
    TranscriberResult,
    Transcript,
    TranscriptSegment,
    redact_text,
    transcribe_documents,
    transcribe_video,
    video_session,
    write_transcript,
)


class VideoSessionTests(unittest.TestCase):
    def test_aligns_video_filenames_to_sessions(self) -> None:
        self.assertEqual(video_session("Facilatator Videos-silde-Intro.mp4"), "intro")
        self.assertEqual(video_session("Facilatator Videos-silde-3.mp4"), 3)
        self.assertEqual(video_session("Facilatator Videos-silde-10.mp4"), 10)

    def test_unknown_video_name_is_not_aligned(self) -> None:
        self.assertIsNone(video_session("random-video.mp4"))


class RedactionTests(unittest.TestCase):
    def test_redacts_detected_personal_data(self) -> None:
        text = (
            "Email ada@example.com or call 555-123-4567. "
            "Visit https://example.com/profile and use postcode SW1A 1AA."
        )

        redacted, categories = redact_text(text)

        self.assertNotIn("ada@example.com", redacted)
        self.assertNotIn("555-123-4567", redacted)
        self.assertNotIn("https://example.com/profile", redacted)
        self.assertNotIn("SW1A 1AA", redacted)
        self.assertEqual(
            categories,
            {
                "email": 1,
                "phone": 1,
                "url": 1,
                "postcode": 1,
            },
        )

    def test_redacts_name_and_location_phrases(self) -> None:
        text = "My name is Ada Lovelace and I live in London."

        redacted, categories = redact_text(text)

        self.assertNotIn("Ada Lovelace", redacted)
        self.assertNotIn("London", redacted)
        self.assertEqual(categories, {"name": 1, "location": 1})


class FakeWhisperResponse:
    status_code = 200

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            "text": "Welcome to session three.",
            "language": "english",
            "duration": 4.0,
            "segments": [
                {"start": 0.0, "end": 4.0, "text": "Welcome to session three."}
            ],
        }


class FakeWhisperClient:
    def __init__(self) -> None:
        self.posts: list[dict] = []

    def __enter__(self) -> FakeWhisperClient:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def post(self, url: str, **kwargs: object) -> FakeWhisperResponse:
        self.posts.append({"url": url, **kwargs})
        return FakeWhisperResponse()


class OpenAIWhisperTranscriberTests(unittest.TestCase):
    def test_parses_verbose_json_segments(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "video.mp4"
            path.write_bytes(b"video")
            client = FakeWhisperClient()
            transcriber = OpenAIWhisperTranscriber(
                "test-key",
                client_factory=lambda: client,
            )

            result = transcriber.transcribe(path, language="en")

            self.assertEqual(result.text, "Welcome to session three.")
            self.assertEqual(result.language, "english")
            self.assertEqual(result.model, "whisper-1")
            self.assertEqual(len(result.segments), 1)
            self.assertEqual(result.segments[0].start, 0.0)
            self.assertEqual(result.segments[0].end, 4.0)
            self.assertEqual(len(client.posts), 1)


class FakeGeminiResponse:
    status_code = 200

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "language": "en",
                                        "segments": [
                                            {
                                                "start": 0.0,
                                                "end": 4.0,
                                                "text": "Welcome to session three.",
                                            },
                                            {
                                                "start": 4.0,
                                                "end": 8.0,
                                                "text": "Today we build.",
                                            },
                                        ],
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }


class FakeGeminiClient:
    def __init__(self) -> None:
        self.posts: list[dict] = []

    def __enter__(self) -> FakeGeminiClient:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def post(self, url: str, **kwargs: object) -> FakeGeminiResponse:
        self.posts.append({"url": url, **kwargs})
        return FakeGeminiResponse()


class GeminiTranscriberTests(unittest.TestCase):
    def test_parses_structured_json_segments(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "video.mp4"
            path.write_bytes(b"video")
            client = FakeGeminiClient()
            transcriber = GeminiTranscriber(
                "test-key",
                client_factory=lambda: client,
            )

            result = transcriber.transcribe(path, language="en")

            self.assertEqual(result.text, "Welcome to session three. Today we build.")
            self.assertEqual(result.language, "en")
            self.assertEqual(len(result.segments), 2)
            self.assertEqual(result.segments[1].start, 4.0)
            self.assertEqual(result.segments[1].end, 8.0)
            self.assertEqual(len(client.posts), 1)


class FakeTranscriber:
    def __init__(self) -> None:
        self.paths: list[Path] = []

    def transcribe(self, path: Path, *, language: str | None) -> TranscriberResult:
        self.paths.append(path)
        return TranscriberResult(
            text="Welcome to session three. Email coach@example.com for help.",
            segments=(
                TranscriptSegment(0.0, 4.0, "Welcome to session three."),
                TranscriptSegment(4.0, 12.5, "Email coach@example.com for help."),
            ),
            language=language or "en",
            model="whisper-1",
        )


class TranscribeVideoTests(unittest.TestCase):
    def test_large_video_uses_temporary_audio_and_deletes_it(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            video = root / "Facilatator Videos-silde-3.mp4"
            video.write_bytes(b"video")
            audio_paths: list[Path] = []

            def extract_audio(source: Path) -> Path:
                audio = root / "temp-audio.wav"
                audio.write_bytes(b"wav")
                audio_paths.append(audio)
                return audio

            transcriber = FakeTranscriber()

            transcript = transcribe_video(
                video,
                transcriber,
                max_bytes=1,
                audio_extractor=extract_audio,
            )

            self.assertEqual(transcript.doc_id, "video-3")
            self.assertEqual(transcript.session, 3)
            self.assertEqual(len(transcript.segments), 2)
            self.assertEqual(transcriber.paths[0].suffix, ".wav")
            self.assertFalse(audio_paths[0].exists())

    def test_small_video_is_sent_directly_and_not_deleted(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            video = root / "Facilatator Videos-silde-Intro.mp4"
            video.write_bytes(b"video")
            transcriber = FakeTranscriber()

            transcript = transcribe_video(video, transcriber)

            self.assertEqual(transcript.doc_id, "video-intro")
            self.assertEqual(transcript.session, "intro")
            self.assertEqual(transcriber.paths, [video])
            self.assertTrue(video.is_file())


class TranscribeDocumentsTests(unittest.TestCase):
    def test_transcribes_every_matching_video_to_its_doc_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            videos = root / "videos"
            videos.mkdir()
            (videos / "Facilatator Videos-silde-3.mp4").write_bytes(b"video3")
            (videos / "Facilatator Videos-silde-Intro.mp4").write_bytes(b"intro")
            transcriber = FakeTranscriber()

            paths = transcribe_documents(videos, root / "data", transcriber)

            self.assertEqual(
                [path.parent.name for path in paths],
                ["video-3", "video-intro"],
            )
            self.assertTrue(all(path.is_file() for path in paths))
            payload = json.loads(paths[0].read_text(encoding="utf-8"))
            self.assertEqual(payload["session"], 3)
            self.assertNotIn("coach@example.com", payload["text"])


class WriteTranscriptTests(unittest.TestCase):
    def test_writes_timestamped_redacted_transcript_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            transcript = Transcript(
                doc_id="video-3",
                source_path="Session-Slides/Videos/Facilatator Videos-silde-3.mp4",
                sha256="abc",
                session=3,
                language="en",
                model="whisper-1",
                duration=12.5,
                segments=(
                    TranscriptSegment(0.0, 4.0, "Welcome to session three."),
                    TranscriptSegment(4.0, 12.5, "Email coach@example.com for help."),
                ),
                text=(
                    "Welcome to session three. "
                    "Email coach@example.com for help."
                ),
                redactions={},
            )

            path = write_transcript(transcript, data_dir)
            payload = json.loads(path.read_text(encoding="utf-8"))

            self.assertEqual(path, data_dir / "raw" / "video-3" / "transcript.json")
            self.assertEqual(payload["doc_id"], "video-3")
            self.assertEqual(payload["session"], 3)
            self.assertEqual(len(payload["segments"]), 2)
            self.assertEqual(payload["segments"][0]["start"], 0.0)
            self.assertEqual(payload["segments"][0]["end"], 4.0)
            self.assertNotIn("coach@example.com", payload["text"])
            self.assertEqual(payload["redactions"], {"email": 1})
