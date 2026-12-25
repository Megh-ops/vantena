import importlib
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

os.environ.setdefault("SARVAM_API_KEY", "test-key")

app_module = importlib.import_module("app")


class SpeechMatchScoreTests(unittest.TestCase):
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

    def test_listen_endpoint_passes_lenient_match_without_feedback(self):
        with (
            patch("app.sarvam.listen", return_value="na"),
            patch("app.sarvam.tutor_feedback") as feedback,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/listen?target=namaskaaram",
                files={"file": ("clip.webm", b"audio", "audio/webm")},
            )

        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["score"], app_module.PASS_THRESHOLD)
        self.assertTrue(response.json()["passed"])
        self.assertIsNone(response.json()["feedback"])
        feedback.assert_not_called()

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
        feedback.assert_called_once()


if __name__ == "__main__":
    unittest.main()
