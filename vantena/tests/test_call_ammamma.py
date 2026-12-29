import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

os.environ.setdefault("SARVAM_API_KEY", "test-key")

import app as app_module


class CallAmmammaTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app_module.app)

    def test_call_resolves_reused_phrases_and_flags_new_telugu(self):
        turns = self.client.get("/api/call").json()["turns"]

        self.assertEqual(len(turns), 4)
        self.assertEqual(turns[0]["line"]["text"], "నమస్కారం! మీరు ఎలా ఉన్నారు?")
        self.assertEqual(turns[0]["reply"]["romanization"], "nenu baagunnaanu")
        self.assertFalse(turns[0]["reply"]["needs_review"])
        self.assertTrue(turns[1]["reply"]["needs_review"])
        self.assertTrue(turns[2]["line"]["needs_review"])
        for turn in turns:
            for field in ("text", "romanization", "meaning"):
                self.assertTrue(turn["line"][field].strip())
                self.assertTrue(turn["reply"][field].strip())
            self.assertTrue(turn["reply"]["hint"].strip())

    def test_every_pair_has_a_complete_call(self):
        pairs = self.client.get("/api/lesson-pairs").json()
        self.assertEqual(len(pairs), 10)
        for pair in pairs:
            params = {"mother_tongue": pair["mother_tongue"], "target": pair["target"]}
            with self.subTest(**params):
                turns = self.client.get("/api/call", params=params).json()["turns"]
                self.assertEqual(len(turns), 4)
                for turn in turns:
                    for field in ("text", "romanization", "meaning"):
                        self.assertTrue(turn["line"][field].strip())
                        self.assertTrue(turn["reply"][field].strip())
                    self.assertTrue(turn["reply"]["hint"].strip())

                lessons = self.client.get("/api/lessons", params=params).json()
                finale = lessons["journey"]["hubs"][-1]
                self.assertEqual(finale["activity"], "call")
                self.assertTrue(finale["available"])
                self.assertEqual(finale["phrase_count"], 4)
                name = lessons["grandmother"]["romanization"]
                self.assertIn(name, finale["context"])

    def test_call_reply_names_the_route_origin(self):
        turns = self.client.get(
            "/api/call", params={"mother_tongue": "ta-IN", "target": "hi-IN"}
        ).json()["turns"]

        self.assertEqual(turns[1]["reply"]["text"], "मैं चेन्नई से आया हूँ")

    def test_call_rejects_unknown_pairs(self):
        response = self.client.get(
            "/api/call", params={"mother_tongue": "te-IN", "target": "ta-IN"}
        )

        self.assertEqual(response.status_code, 404)

    def test_slow_repeat_passes_pace_to_speech(self):
        with patch("app.sarvam.speak", return_value="audio-data") as speak:
            response = self.client.post(
                "/api/speak",
                json={
                    "text": "భోజనం ఎలా ఉంది?",
                    "language_code": "te-IN",
                    "speaker": "kavitha_te_conversation",
                    "pace": 0.7,
                },
            )

        self.assertEqual(response.status_code, 200)
        speak.assert_called_once_with(
            "భోజనం ఎలా ఉంది?", "te-IN", "kavitha_te_conversation", 0.7
        )


if __name__ == "__main__":
    unittest.main()
