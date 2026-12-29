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

    def test_call_is_hindi_to_telugu_only(self):
        response = self.client.get(
            "/api/call", params={"mother_tongue": "te-IN", "target": "hi-IN"}
        )

        self.assertEqual(response.status_code, 404)

    def test_hyderabad_finale_is_a_playable_call_only_for_hindi_to_telugu(self):
        def hubs(mother_tongue, target):
            response = self.client.get(
                "/api/lessons",
                params={"mother_tongue": mother_tongue, "target": target},
            )
            return response.json()["journey"]["hubs"]

        finale = hubs("hi-IN", "te-IN")[-1]
        self.assertEqual(finale["id"], "hyderabad")
        self.assertEqual(finale["activity"], "call")
        self.assertTrue(finale["available"])
        self.assertEqual(finale["phrase_count"], 4)
        self.assertFalse(
            any(hub.get("activity") == "call" for hub in hubs("te-IN", "hi-IN"))
        )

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
