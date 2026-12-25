import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

os.environ.setdefault("SARVAM_API_KEY", "test-key")

import app as app_module
import sarvam_client


class SarvamClientTests(unittest.TestCase):
    def test_speak_uses_bulbul_v4_flash_with_requested_voice(self):
        response = SimpleNamespace(audios=["audio-data"])
        with patch.object(
            sarvam_client.client.text_to_speech,
            "convert",
            return_value=response,
        ) as convert:
            audio = sarvam_client.speak(
                "నమస్కారం", "te-IN", "tarun_te_narration"
            )

        self.assertEqual(audio, "audio-data")
        convert.assert_called_once_with(
            text="నమస్కారం",
            language_code="te-IN",
            model="bulbul:v4-flash",
            speaker="tarun_te_narration",
            temperature=0.8,
            pace=0.95,
        )

    def test_tutor_feedback_opens_with_phrase_specific_playfulness(self):
        response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="A playful pronunciation cue")
                )
            ]
        )
        with patch.object(
            sarvam_client.client.chat, "completions", return_value=response
        ) as completions:
            result = sarvam_client.tutor_feedback(
                "namaskaaram", "namaskaaram", "Hindi", True
            )

        self.assertEqual(result, "A playful pronunciation cue")
        system_prompt = completions.call_args.kwargs["messages"][0]["content"]
        self.assertIn("phrase-specific reaction", system_prompt)
        self.assertIn("'Nice work'", system_prompt)

    def test_indic_to_indic_transliteration_chains_through_english(self):
        responses = [
            SimpleNamespace(transliterated_text="Namaskar"),
            SimpleNamespace(transliterated_text="नमस्कार"),
        ]
        with patch.object(
            sarvam_client.client.text,
            "transliterate",
            side_effect=responses,
        ) as transliterate:
            result = sarvam_client.transliterate("నమస్కారం", "te-IN", "hi-IN")

        self.assertEqual(result, "नमस्कार")
        self.assertEqual(transliterate.call_count, 2)
        self.assertEqual(
            transliterate.call_args_list[0].kwargs,
            {
                "input": "నమస్కారం",
                "source_language_code": "te-IN",
                "target_language_code": "en-IN",
            },
        )
        self.assertEqual(
            transliterate.call_args_list[1].kwargs,
            {
                "input": "Namaskar",
                "source_language_code": "en-IN",
                "target_language_code": "hi-IN",
            },
        )

    def test_same_language_transliteration_returns_original_text(self):
        with patch.object(sarvam_client.client.text, "transliterate") as transliterate:
            result = sarvam_client.transliterate("నమస్కారం", "te-IN", "te-IN")

        self.assertEqual(result, "నమస్కారం")
        transliterate.assert_not_called()

    def test_transliteration_route_returns_pronunciation_guide(self):
        with (
            patch("app.sarvam.transliterate", return_value="नमस्कारम"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/transliterate",
                json={
                    "text": "namaskaaram",
                    "source": "en-IN",
                    "target": "hi-IN",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"text": "नमस्कारम"})


if __name__ == "__main__":
    unittest.main()
