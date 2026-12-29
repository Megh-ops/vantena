"""Draft new languages with Sarvam. Run from vantena/: python generate_languages.py"""
import json
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
from sarvam_client import translate, transliterate

NEW = {"ta-IN": "Chennai", "kn-IN": "Bengaluru", "ml-IN": "Kochi", "bn-IN": "Kolkata"}
END = {"ta-IN": (660, 505), "kn-IN": (600, 500), "ml-IN": (560, 510), "bn-IN": (850, 260)}
PATH = Path(__file__).parent / "data" / "lessons.json"

data = json.loads(PATH.read_text(encoding="utf-8"))
concepts = [c for u in data["units"] for c in u["concepts"]]
base = data["journeys"]["hi-IN:te-IN"]["hubs"]


def ask(fn, *args):
    for attempt in range(3):
        try:
            result = fn(*args)
            time.sleep(0.5)
            return result
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)


def route(start, end, origin, destination):
    hubs = []
    for i, old in enumerate(base):
        t = i / (len(base) - 1)
        ids = old["concept_ids"] or ["greet-hello", "intro-my-name", "ride-fare",
                                     "food-water", "market-price", "dir-bus-stand"]
        city = origin if i == 0 else destination if i == len(base) - 1 else f"Checkpoint {i}"
        last = i == len(base) - 1
        hubs.append({
            "id": f"stop-{i}", "lesson_id": f"stop-{i}-lesson", "city": city,
            "title": "Journey recap" if last else old["title"],
            "context": "Say the key phrases from your flight once more." if last else old["context"],
            "concept_ids": ids,
            "map_x": round(start[0] + (end[0] - start[0]) * t),
            "map_y": round(start[1] + (end[1] - start[1]) * t),
        })
    return {"origin": origin, "destination": destination, "mode": "flight", "hubs": hubs}


for code, city in NEW.items():
    for c in concepts:
        langs = c["languages"]
        hindi = langs["hi-IN"]
        if code not in langs:
            text = ask(translate, hindi["text"], "hi-IN", code)
            langs[code] = {
                "text": text,
                "romanization": ask(transliterate, text, code, "en-IN"),
                "pronunciation_hints": {"hi-IN": ask(transliterate, text, code, "hi-IN")},
            }
            c["needs_review"] = True
        hindi["pronunciation_hints"][code] = ask(transliterate, hindi["text"], "hi-IN", code)
    delhi = (590, 100)
    data["journeys"][f"hi-IN:{code}"] = route(delhi, END[code], "Delhi", city)
    data["journeys"][f"{code}:hi-IN"] = route(END[code], delhi, city, "Delhi")
    PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("done", code)
