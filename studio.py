"""Draft -> you personalise -> render.
  python studio.py draft
  python studio.py render <draft_id>
"""
import difflib
import json
import os
import random
import subprocess
import sys
import time

import requests

import generate_short as g

DRAFTS, REC = g.ROOT / "drafts", g.ROOT / "recordings"
FORMATS = {
    "myth_or_fact": "Pose a claim, make the viewer guess, then reveal what the source says.",
    "countdown": "Count down three surprising points, best one last.",
    "story": "Tell it as a short story with a beginning, turn and payoff.",
    "question": "Open with one curious question and answer it step by step.",
}


def source(title):
    r = requests.get("https://en.wikipedia.org/w/api.php",
                     headers={"User-Agent": "shorts-studio/1.0 (personal project)"},
                     params={"action": "query", "format": "json", "prop": "extracts",
                             "explaintext": 1, "redirects": 1, "titles": title},
                     timeout=60)
    r.raise_for_status()
    text = next(iter(r.json()["query"]["pages"].values())).get("extract", "")
    if not text:
        raise SystemExit(f"No Wikipedia article called '{title}'")
    return text[:6000]


def draft():
    cfg, history = g.load("config.json"), g.load("history.json")
    topic, fmt = random.choice(cfg["topics"]), random.choice(list(FORMATS))
    cfg["niche"] += (f". Format: {FORMATS[fmt]} Use ONLY facts from this source, "
                     f"in your own words:\n<source>{source(topic)}</source>\n")
    for _ in range(3):
        s = g.write_script(cfg, topic, history)
        if not any(difflib.SequenceMatcher(None, s["title"].lower(), h.lower()).ratio() > 0.7
                   for h in history):
            break
    else:
        raise SystemExit("Drafts were too similar to earlier videos. Add more topics.")
    DRAFTS.mkdir(exist_ok=True)
    did = time.strftime("%Y%m%d-%H%M%S")
    data = {"approved": False, "title": s["title"], "my_opening": "", "my_take": "",
            "scenes": s["scenes"], "description": s.get("description", ""),
            "tags": s.get("tags", []), "format": fmt,
            "source": "https://en.wikipedia.org/wiki/" + topic.replace(" ", "_")}
    (DRAFTS / f"{did}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    print(f"Draft ready: {did}. Check facts at {data['source']}, then edit drafts/{did}.json")


def render(did):
    d = g.load(f"drafts/{did}.json")
    if d.get("approved") is not True or not d.get("my_take", "").strip():
        raise SystemExit("Fill in my_take in your own words and set approved to true.")
    scenes, mine = list(d["scenes"]), {}
    if d.get("my_opening", "").strip():
        scenes.insert(0, {"text": d["my_opening"], "search": scenes[0]["search"]})
        mine[0] = "opening"
    scenes.append({"text": d["my_take"], "search": scenes[-1]["search"]})
    mine[len(scenes) - 1] = "take"

    real_speak, count = g.speak, iter(range(len(scenes)))

    def speak(text, voice, path):
        part = mine.get(next(count))
        found = sorted(REC.glob(f"{did}-{part}.*")) if part else []
        if found:  # your own recording replaces the computer voice
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(found[0]),
                            "-af", "loudnorm", str(path)], check=True)
        else:
            real_speak(text, voice, path)

    g.speak = speak
    script = {**d, "scenes": scenes,
              "description": f"{d['description']}\nSource: {d['source']}"}
    g.write_script = lambda *a: script
    g.main()


if __name__ == "__main__":
    if sys.argv[1:] == ["draft"]:
        draft()
    elif len(sys.argv) == 3 and sys.argv[1] == "render":
        render(sys.argv[2].strip())
    else:
        raise SystemExit(__doc__)
