import importlib
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

os.environ.setdefault("SARVAM_API_KEY", "test-key")

app_module = importlib.import_module("app")


class SpeechMatchScoreTests(unittest.TestCase):
    def test_lessons_endpoint_can_select_reverse_language_pair(self):
        with TestClient(app_module.app) as client:
            response = client.get("/api/lessons?target=hi-IN")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["mother_tongue"], "te-IN")
        self.assertEqual(response.json()["target"], "hi-IN")
        self.assertEqual(response.json()["target_name"], "Hindi")

    def test_speak_endpoint_passes_selected_telugu_voice_to_bulbul(self):
        with (
            patch("app.sarvam.speak", return_value="audio-data") as speak,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/speak",
                json={
                    "text": "నమస్కారం",
                    "language_code": "te-IN",
                    "speaker": "tarun_te_narration",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"audio_b64": "audio-data"})
        speak.assert_called_once_with(
            "నమస్కారం", "te-IN", "tarun_te_narration"
        )

    def test_exact_match_ignores_case_and_punctuation(self):
        self.assertEqual(app_module.speech_match_score("Namaskaaram!", "namaskaaram"), 1.0)

    def test_close_transliteration_reaches_lenient_threshold(self):
        self.assertGreaterEqual(
            app_module.speech_match_score("namaskaram", "namaskaaram"),
            app_module.PASS_THRESHOLD,
        )

    def test_unrelated_or_empty_transcript_does_not_match(self):
        self.assertLess(
            app_module.speech_match_score("hello", "namaskaaram"),
            app_module.PASS_THRESHOLD,
        )
        self.assertEqual(app_module.speech_match_score("", "namaskaaram"), 0.0)

    def test_listen_endpoint_passes_lenient_match_with_feedback(self):
        with (
            patch("app.sarvam.listen", return_value="na"),
            patch("app.sarvam.tutor_feedback", return_value="Good pronunciation cue") as feedback,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/listen?target=namaskaaram",
                files={"file": ("clip.webm", b"audio", "audio/webm")},
            )

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["score"], app_module.PASS_THRESHOLD)
        self.assertTrue(response.json()["passed"])
        self.assertEqual(response.json()["feedback"], "Good pronunciation cue")
        feedback.assert_called_once_with("namaskaaram", "na", "Hindi", True)

    def test_listen_endpoint_uses_selected_target_and_feedback_languages(self):
        with (
            patch("app.sarvam.listen", return_value="namaste") as listen,
            patch("app.sarvam.tutor_feedback", return_value="చక్కగా చెప్పారు") as feedback,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/listen?target=namaste&target_language=hi-IN&mother_tongue=te-IN",
                files={"file": ("clip.webm", b"audio", "audio/webm")},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["feedback"], "చక్కగా చెప్పారు")
        listen.assert_called_once()
        self.assertEqual(listen.call_args.args[1], "hi-IN")
        feedback.assert_called_once_with("namaste", "namaste", "Telugu", True)

    def test_listen_endpoint_returns_feedback_below_threshold(self):
        with (
            patch("app.sarvam.listen", return_value="hello"),
            patch("app.sarvam.tutor_feedback", return_value="Gentle tip") as feedback,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/listen?target=namaskaaram",
                files={"file": ("clip.webm", b"audio", "audio/webm")},
            )

        self.assertEqual(response.status_code, 200)
        self.assertLess(response.json()["score"], app_module.PASS_THRESHOLD)
        self.assertFalse(response.json()["passed"])
        self.assertEqual(response.json()["feedback"], "Gentle tip")
        feedback.assert_called_once_with("namaskaaram", "hello", "Hindi", False)


if __name__ == "__main__":
    unittest.main()
