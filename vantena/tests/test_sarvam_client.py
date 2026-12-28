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
                "namaskaaram", "namaskaaram", "Hindi", True, 82.4
            )

        self.assertEqual(result, "A playful pronunciation cue")
        system_prompt = completions.call_args.kwargs["messages"][0]["content"]
        user_prompt = completions.call_args.kwargs["messages"][1]["content"]
        self.assertIn("name one specific thing that went right", system_prompt)
        self.assertIn("pronunciation improvement", system_prompt)
        self.assertIn("do not invent what the learner's mouth did", system_prompt)
        self.assertIn("not acoustic pronunciation accuracy", system_prompt)
        self.assertIn("text-match score is 82.4%", user_prompt)

    def test_translate_uses_native_modern_colloquial_output(self):
        response = SimpleNamespace(translated_text="मेरे पिताजी चिंतित हैं")
        with patch.object(
            sarvam_client.client.text, "translate", return_value=response
        ) as translate:
            result = sarvam_client.translate(
                "నా నాన్నగారు चिंतగా ఉన్నారు", "te-IN", "hi-IN"
            )

        self.assertEqual(result, "मेरे पिताजी चिंतित हैं")
        translate.assert_called_once_with(
            input="నా నాన్నగారు चिंतగా ఉన్నారు",
            source_language_code="te-IN",
            target_language_code="hi-IN",
            model="mayura:v1",
            mode="modern-colloquial",
            output_script="fully-native",
        )

    def test_document_ai_reads_handwriting_and_returns_text_blocks(self):
        job = SimpleNamespace(job_id="job-1")
        status = SimpleNamespace(status="completed")
        result = SimpleNamespace(
            documents=[
                SimpleNamespace(
                    pages=[
                        SimpleNamespace(
                            blocks=[
                                SimpleNamespace(text=" क "),
                                SimpleNamespace(text=""),
                            ]
                        )
                    ]
                )
            ]
        )
        with (
            patch.object(sarvam_client.client.doc_ai, "parse", return_value=job) as parse,
            patch.object(sarvam_client.client.doc_ai, "get_status", return_value=status),
            patch.object(sarvam_client.client.doc_ai, "get_results", return_value=result),
        ):
            recognized = sarvam_client.read_handwriting(b"png-bytes", "hi-IN")

        self.assertEqual(recognized, "क")
        args = parse.call_args.kwargs
        self.assertEqual(args["language"], "hi-IN")
        self.assertEqual(args["content_type"], "handwritten")
        self.assertEqual(args["output_format"], "md")
        file_info = args["file"][0]
        self.assertEqual(file_info[0], "writing.png")
        self.assertEqual(file_info[1].read(), b"png-bytes")
        self.assertEqual(file_info[2], "image/png")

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
