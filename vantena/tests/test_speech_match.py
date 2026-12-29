import importlib
import base64
from copy import deepcopy
import os
import unicodedata
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

os.environ.setdefault("SARVAM_API_KEY", "test-key")

app_module = importlib.import_module("app")


class SpeechMatchScoreTests(unittest.TestCase):
    def test_health_is_available_without_sarvam_api_key(self):
        with (
            patch("app.sarvam.client", None),
            TestClient(app_module.app) as client,
        ):
            health = client.get("/api/health")
            speech = client.post(
                "/api/speak",
                json={
                    "text": "నమస్కారం",
                    "language_code": "te-IN",
                    "speaker": "tarun_te_narration",
                },
            )
            handwriting = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": "data:image/png;base64,iVBORw0KGgpw",
                    "language_code": "hi-IN",
                    "expected_character": "क",
                },
            )

        self.assertEqual(health.status_code, 200)
        self.assertEqual(
            health.json(), {"status": "degraded", "sarvam_configured": False}
        )
        self.assertEqual(speech.status_code, 503)
        self.assertIn("SARVAM_API_KEY", speech.json()["detail"])
        self.assertEqual(handwriting.status_code, 503)
        self.assertIn("SARVAM_API_KEY", handwriting.json()["detail"])

    def test_try_phrase_connects_translation_transliteration_and_speech(self):
        with (
            patch("app.sarvam.translate", return_value="मुझे चाय चाहिए") as translate,
            patch("app.sarvam.transliterate", return_value="mujhe chaay chaahiye") as transliterate,
            patch("app.sarvam.speak", return_value="audio-data") as speak,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/try-phrase",
                json={
                    "text": "నాకు టీ కావాలి",
                    "mother_tongue": "te-IN",
                    "target": "hi-IN",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "target_text": "मुझे चाय चाहिए",
                "sound_focus": "mujhe chaay chaahiye",
                "audio_b64": "audio-data",
            },
        )
        translate.assert_called_once_with("నాకు టీ కావాలి", "te-IN", "hi-IN")
        transliterate.assert_called_once_with("मुझे चाय चाहिए", "hi-IN", "en-IN")
        speak.assert_called_once_with(
            "मुझे चाय चाहिए", "hi-IN", "simran_hi_social_energetic"
        )

    def test_try_phrase_transliterates_romanized_input_before_translation(self):
        with (
            patch("app.sarvam.transliterate", side_effect=[
                "నా నాన్నగారు నా గురించి చాలా టెన్షన్ పడుతున్నారు రేపు ఫ్యూచర్ గురించి",
                "naa nannagaaru naa gurinchi chaalaa tension padutunnaaru",
            ]) as transliterate,
            patch("app.sarvam.translate", return_value="मेरे पिताजी मेरी चिंता कर रहे हैं") as translate,
            patch("app.sarvam.speak", return_value="audio-data"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/try-phrase",
                json={
                    "text": "naa nannagaru naa gurunchi chaala tension paduthunaru repu future gurunchi",
                    "mother_tongue": "te-IN",
                    "target": "hi-IN",
                    "input_script": "romanized",
                },
            )

        self.assertEqual(response.status_code, 200)
        translate.assert_called_once_with(
            "నా నాన్నగారు నా గురించి చాలా టెన్షన్ పడుతున్నారు రేపు ఫ్యూచర్ గురించి",
            "te-IN",
            "hi-IN",
        )
        self.assertEqual(
            transliterate.call_args_list[0].args,
            (
                "naa nannagaru naa gurunchi chaala tension paduthunaru repu future gurunchi",
                "en-IN",
                "te-IN",
            ),
        )
        self.assertEqual(transliterate.call_count, 2)

    def test_script_practice_check_returns_document_ai_recognition(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting", return_value="क") as read_handwriting,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "hi-IN",
                    "expected_character": "क",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {
                "recognized_text": "क", "correct": True, "close_match": False
            }
        )
        read_handwriting.assert_called_once_with(b"\x89PNG\r\n\x1a\npractice", "hi-IN")

    def test_script_practice_rejects_character_from_wrong_script(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting") as read_handwriting,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "hi-IN",
                    "expected_character": "క",
                },
            )

        self.assertEqual(response.status_code, 400)
        read_handwriting.assert_not_called()

    def test_script_practice_does_not_pass_a_different_recognized_letter(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting", return_value="ख"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "hi-IN",
                    "expected_character": "क",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {
                "recognized_text": "ख", "correct": False, "close_match": False
            }
        )

    def test_script_practice_accepts_exact_telugu_character(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting", return_value="అ"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "te-IN",
                    "expected_character": "అ",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"recognized_text": "అ", "correct": True, "close_match": False}
        )

    def test_script_practice_accepts_matching_kannada_letter_for_telugu(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting", return_value="\u0c96"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "te-IN",
                    "expected_character": "\u0c16",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {
                "recognized_text": "\u0c96", "correct": True, "close_match": True
            }
        )

    def test_script_practice_accepts_telugu_vowel_mark_ocr_variation(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting", return_value="\u0c39\u0c3e"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "te-IN",
                    "expected_character": "\u0c39",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {
                "recognized_text": "\u0c39\u0c3e",
                "correct": True,
                "close_match": True,
            }
        )

    def test_script_practice_does_not_treat_different_vowel_marks_as_equal(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting", return_value="\u0c39\u0c40"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "te-IN",
                    "expected_character": "\u0c39\u0c3e",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {
                "recognized_text": "\u0c39\u0c40",
                "correct": False,
                "close_match": False,
            }
        )

    def test_script_practice_does_not_accept_a_different_kannada_letter(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        with (
            patch("app.sarvam.read_handwriting", return_value="\u0c95"),
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/script-practice/check",
                json={
                    "image_data": f"data:image/png;base64,{image_data}",
                    "language_code": "te-IN",
                    "expected_character": "\u0c16",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {
                "recognized_text": "\u0c95", "correct": False, "close_match": False
            }
        )

    def test_languages_endpoint_lists_the_supported_map_languages(self):
        with TestClient(app_module.app) as client:
            response = client.get("/api/languages")

        self.assertEqual(response.status_code, 200)
        languages = response.json()
        self.assertGreaterEqual(len(languages), 10)
        self.assertIn({"code": "ta-IN", "name": "Tamil"}, languages)
        self.assertIn({"code": "ur-IN", "name": "Urdu"}, languages)

    def test_scenarios_endpoint_returns_real_world_stops(self):
        with TestClient(app_module.app) as client:
            response = client.get(
                "/api/scenarios?mother_tongue=hi-IN&target=ta-IN"
            )

        self.assertEqual(response.status_code, 200)
        scenario_ids = [scenario["id"] for scenario in response.json()]
        self.assertIn("sugarcane", scenario_ids)
        self.assertIn("coconut", scenario_ids)
        self.assertIn("vehicles", scenario_ids)
        self.assertIn("metro", scenario_ids)
        self.assertIn("hospital", scenario_ids)
        self.assertIn("school", scenario_ids)

    def test_scenario_endpoint_generates_three_practice_nodes(self):
        with (
            patch("app.sarvam.translate", side_effect=[
                "Tamil phrase 1",
                "Hindi meaning 1",
                "Tamil phrase 2",
                "Hindi meaning 2",
                "Tamil phrase 3",
                "Hindi meaning 3",
            ]),
            patch(
                "app.sarvam.transliterate",
                side_effect=[
                    "Tamil phrase 1 romanized",
                    "तमिल वाक्य 1",
                    "Tamil phrase 2 romanized",
                    "तमिल वाक्य 2",
                    "Tamil phrase 3 romanized",
                    "तमिल वाक्य 3",
                ],
            ),
            TestClient(app_module.app) as client,
        ):
            response = client.get(
                "/api/scenario",
                params={
                    "scenario_id": "sugarcane",
                    "mother_tongue": "hi-IN",
                    "target": "ta-IN",
                },
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["target"], "ta-IN")
        self.assertEqual(data["target_name"], "Tamil")
        self.assertEqual(len(data["nodes"]), 3)
        self.assertEqual(data["nodes"][0]["target_text"], "Tamil phrase 1")
        self.assertEqual(data["nodes"][0]["meaning"], "Hindi meaning 1")

    def test_lessons_endpoint_builds_hindi_to_telugu_response(self):
        with TestClient(app_module.app) as client:
            response = client.get(
                "/api/lessons?mother_tongue=hi-IN&target=te-IN"
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["mother_tongue"], "hi-IN")
        self.assertEqual(data["target"], "te-IN")
        self.assertEqual(data["units"][0]["nodes"][0]["target_text"], "నమస్కారం")
        self.assertEqual(data["units"][0]["nodes"][0]["meaning"], "नमस्ते")
        self.assertEqual(data["units"][0]["nodes"][0]["sound_focus"], "namaskaaram")
        self.assertEqual(data["units"][0]["nodes"][0]["pronunciation_hint"], "नमस्कारम्")
        self.assertEqual(
            [len(unit["nodes"]) for unit in data["units"]],
            [5, 5, 5, 3, 3],
        )

    def test_lessons_endpoint_builds_telugu_to_hindi_response(self):
        with TestClient(app_module.app) as client:
            response = client.get(
                "/api/lessons?mother_tongue=te-IN&target=hi-IN"
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["mother_tongue"], "te-IN")
        self.assertEqual(data["target"], "hi-IN")
        self.assertEqual(data["units"][0]["nodes"][0]["target_text"], "नमस्ते")
        self.assertEqual(data["units"][0]["nodes"][0]["meaning"], "నమస్కారం")
        self.assertEqual(data["units"][0]["nodes"][0]["pronunciation_hint"], "నమస్తే")

    def test_lessons_endpoint_returns_pair_specific_airport_routes(self):
        with TestClient(app_module.app) as client:
            hindi_to_telugu = client.get(
                "/api/lessons?mother_tongue=hi-IN&target=te-IN"
            ).json()["journey"]
            telugu_to_hindi = client.get(
                "/api/lessons?mother_tongue=te-IN&target=hi-IN"
            ).json()["journey"]

        self.assertEqual(
            (hindi_to_telugu["origin"], hindi_to_telugu["destination"]),
            ("Delhi", "Hyderabad"),
        )
        self.assertEqual(
            (telugu_to_hindi["origin"], telugu_to_hindi["destination"]),
            ("Hyderabad", "Delhi"),
        )
        self.assertEqual(
            [hub["city"] for hub in hindi_to_telugu["hubs"]],
            ["Delhi", "Agra", "Bhopal", "Nagpur", "Warangal", "Hyderabad"],
        )
        self.assertEqual(
            [hub["city"] for hub in telugu_to_hindi["hubs"]],
            ["Hyderabad", "Warangal", "Nagpur", "Bhopal", "Agra", "Delhi"],
        )
        self.assertEqual(
            [hub["available"] for hub in hindi_to_telugu["hubs"]],
            [True] * 6,
        )

    def test_pair_without_a_valid_journey_is_not_offered_or_served(self):
        lesson_data = deepcopy(app_module.LESSON_DATA)
        del lesson_data["journeys"]["te-IN:hi-IN"]
        with (
            patch.object(app_module, "LESSON_DATA", lesson_data),
            TestClient(app_module.app) as client,
        ):
            pairs_response = client.get("/api/lesson-pairs")
            lessons_response = client.get(
                "/api/lessons?mother_tongue=te-IN&target=hi-IN"
            )

        offered = {
            (pair["mother_tongue"], pair["target"])
            for pair in pairs_response.json()
        }
        self.assertIn(("hi-IN", "te-IN"), offered)
        self.assertNotIn(("te-IN", "hi-IN"), offered)
        self.assertEqual(lessons_response.status_code, 404)

    def test_pair_with_unknown_journey_concept_is_not_offered(self):
        lesson_data = deepcopy(app_module.LESSON_DATA)
        lesson_data["journeys"]["hi-IN:te-IN"]["hubs"][0]["concept_ids"].append(
            "unknown-concept"
        )
        with (
            patch.object(app_module, "LESSON_DATA", lesson_data),
            TestClient(app_module.app) as client,
        ):
            pairs_response = client.get("/api/lesson-pairs")
            lessons_response = client.get(
                "/api/lessons?mother_tongue=hi-IN&target=te-IN"
            )

        self.assertNotIn(
            ("hi-IN", "te-IN"),
            {
                (pair["mother_tongue"], pair["target"])
                for pair in pairs_response.json()
            },
        )
        self.assertEqual(lessons_response.status_code, 404)

    def test_incomplete_language_pair_is_not_returned_or_served(self):
        lesson_data = deepcopy(app_module.LESSON_DATA)
        del lesson_data["units"][0]["concepts"][0]["languages"]["hi-IN"]
        with (
            patch.object(app_module, "LESSON_DATA", lesson_data),
            TestClient(app_module.app) as client,
        ):
            pairs_response = client.get("/api/lesson-pairs")
            lessons_response = client.get(
                "/api/lessons?mother_tongue=hi-IN&target=te-IN"
            )

        self.assertEqual(pairs_response.status_code, 200)
        self.assertNotIn(
            ("hi-IN", "te-IN"),
            [
                (pair["mother_tongue"], pair["target"])
                for pair in pairs_response.json()
            ],
        )
        self.assertEqual(lessons_response.status_code, 404)

    def test_supported_language_without_curated_lesson_data_is_unavailable(self):
        # Pronunciation hints only exist to and from Hindi.
        with TestClient(app_module.app) as client:
            response = client.get(
                "/api/lessons?mother_tongue=te-IN&target=ta-IN"
            )

        self.assertEqual(response.status_code, 404)

    def test_offered_pairs_flag_flight_routes_as_beta(self):
        with TestClient(app_module.app) as client:
            pairs = client.get("/api/lesson-pairs").json()
            journeys = {
                (pair["mother_tongue"], pair["target"]): client.get(
                    f"/api/lessons?mother_tongue={pair['mother_tongue']}"
                    f"&target={pair['target']}"
                ).json()["journey"]
                for pair in pairs
            }

        others = ("ta-IN", "kn-IN", "ml-IN", "bn-IN")
        beta = {("hi-IN", code) for code in others} | {(code, "hi-IN") for code in others}
        railway = {("hi-IN", "te-IN"), ("te-IN", "hi-IN")}
        self.assertEqual(set(journeys), beta | railway)
        for pair in pairs:
            key = (pair["mother_tongue"], pair["target"])
            self.assertEqual(pair["beta"], key in beta)
            self.assertEqual(journeys[key].get("mode") == "flight", key in beta)

    def test_listen_endpoint_scores_against_native_phrase_when_romanization_is_wrong(self):
        with (
            patch("app.sarvam.listen", side_effect=["idu eshtu", "ಇದು ಎಷ್ಟು"]) as listen,
            patch("app.sarvam.tutor_feedback", return_value="Tip") as feedback,
            TestClient(app_module.app) as client,
        ):
            response = client.post(
                "/api/listen?target=Eha kitna&target_language=kn-IN&native_text=ಇದು ಎಷ್ಟು?",
                files={"file": ("clip.webm", b"audio", "audio/webm")},
            )

        self.assertEqual(response.json()["score"], 1.0)
        self.assertEqual(response.json()["heard"], "idu eshtu")
        self.assertEqual(listen.call_args.kwargs["mode"], "transcribe")
        self.assertEqual(feedback.call_args.args[:2], ("ಇದು ಎಷ್ಟು?", "ಇದು ಎಷ್ಟು"))

    def test_listen_endpoint_keeps_lesson_score_if_native_transcription_fails(self):
        with (
            patch("app.sarvam.listen", side_effect=["namaste", RuntimeError("down")]),
            patch("app.sarvam.tutor_feedback", return_value="Tip"),
            TestClient(app_module.app) as client,
            self.assertLogs("app", "WARNING"),
        ):
            response = client.post(
                "/api/listen?target=namaste&target_language=kn-IN&native_text=ನಮಸ್ತೆ",
                files={"file": ("clip.webm", b"audio", "audio/webm")},
            )

        self.assertEqual(response.json()["score"], 1.0)

    def test_beta_hints_and_romanizations_use_only_the_expected_script(self):
        scripts = {
            "hi-IN": "DEVANAGARI", "ta-IN": "TAMIL", "kn-IN": "KANNADA",
            "ml-IN": "MALAYALAM", "bn-IN": "BENGALI",
        }
        for unit in app_module.LESSON_DATA["units"]:
            for concept in unit["concepts"]:
                for language in ("ta-IN", "kn-IN", "ml-IN", "bn-IN"):
                    entry = concept["languages"][language]
                    self.assertTrue(entry["romanization"].isascii(), concept["id"])
                    hints = (
                        ("hi-IN", entry["pronunciation_hints"]["hi-IN"]),
                        (language, concept["languages"]["hi-IN"]["pronunciation_hints"][language]),
                    )
                    for script, hint in hints:
                        stray = [
                            char for char in hint
                            if char.isalpha()
                            and not unicodedata.name(char).startswith(scripts[script])
                        ]
                        self.assertEqual(stray, [], f"{concept['id']} {language}: {hint}")

    def test_script_practice_checks_each_new_script(self):
        image_data = base64.b64encode(b"\x89PNG\r\n\x1a\npractice").decode("ascii")
        cases = [
            ("ta-IN", "க", "க", True, False),
            ("bn-IN", "ক", "ক", True, False),
            ("ml-IN", "ക", "ക", True, False),
            ("kn-IN", "ಖ", "ఖ", True, True),
            ("kn-IN", "ಖ", "గ", False, False),
        ]
        with TestClient(app_module.app) as client:
            for language, expected, recognized, correct, close in cases:
                with patch("app.sarvam.read_handwriting", return_value=recognized):
                    result = client.post(
                        "/api/script-practice/check",
                        json={
                            "image_data": f"data:image/png;base64,{image_data}",
                            "language_code": language,
                            "expected_character": expected,
                        },
                    ).json()
                self.assertEqual(
                    (result["correct"], result["close_match"]), (correct, close), language
                )

    def test_flight_routes_name_their_stops_in_travel_order(self):
        with TestClient(app_module.app) as client:
            cities = [
                [
                    hub["city"]
                    for hub in client.get(
                        f"/api/lessons?mother_tongue={mother}&target={target}"
                    ).json()["journey"]["hubs"]
                ]
                for mother, target in (("hi-IN", "bn-IN"), ("bn-IN", "hi-IN"))
            ]

        self.assertEqual(
            cities[0], ["Delhi", "Agra", "Lucknow", "Varanasi", "Patna", "Kolkata"]
        )
        self.assertEqual(cities[1], cities[0][::-1])

    def test_lessons_reject_identical_language_pair(self):
        with TestClient(app_module.app) as client:
            response = client.get(
                "/api/lessons?mother_tongue=hi-IN&target=hi-IN"
            )

        self.assertEqual(response.status_code, 400)
        self.assertIn("different languages", response.json()["detail"])

    def test_lessons_reject_unsupported_language_codes(self):
        with TestClient(app_module.app) as client:
            response = client.get(
                "/api/lessons?mother_tongue=hi-IN&target=xx-IN"
            )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Unsupported", response.json()["detail"])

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
        self.assertEqual(
            response.json()["match_percentage"],
            round(response.json()["score"] * 100, 1),
        )
        self.assertTrue(response.json()["passed"])
        self.assertEqual(response.json()["feedback"], "Good pronunciation cue")
        feedback.assert_called_once_with(
            "namaskaaram", "na", "Hindi", True, response.json()["match_percentage"]
        )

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
        self.assertEqual(response.json()["match_percentage"], 100.0)
        listen.assert_called_once()
        self.assertEqual(listen.call_args.args[1], "hi-IN")
        feedback.assert_called_once_with("namaste", "namaste", "Telugu", True, 100.0)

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
        self.assertEqual(
            response.json()["match_percentage"],
            round(response.json()["score"] * 100, 1),
        )
        feedback.assert_called_once_with(
            "namaskaaram", "hello", "Hindi", False, response.json()["match_percentage"]
        )


if __name__ == "__main__":
    unittest.main()
