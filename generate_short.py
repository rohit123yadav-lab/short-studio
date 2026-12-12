"""Build a vertical 9:16 Short: Groq script -> voice -> Pexels clips -> FFmpeg."""
import asyncio
import json
import os
import random
import subprocess
import textwrap
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
MODELS = [os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b", "openai/gpt-oss-20b"]


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def write_script(cfg, topic, used):
    prompt = f"""Write a YouTube Short in {cfg['language']} for the niche "{cfg['niche']}".
Topic area: {topic}. Do not repeat these earlier titles: {used[-60:]}.
Use only well-established, verifiable facts. No myths, no invented numbers.
100-120 words in total, 5 or 6 scenes, a strong hook first.
Reply with JSON only:
{{"title": "under 80 characters", "description": "2 sentences",
"tags": ["..."], "scenes": [{{"text": "narration", "search": "2-3 English words for stock video"}}]}}"""
    error = None
    for model in MODELS:
        for _ in range(2):
            try:
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
                    json={"model": model, "temperature": 0.8,
                          "response_format": {"type": "json_object"},
                          "messages": [{"role": "user", "content": prompt}]},
                    timeout=90)
                r.raise_for_status()
                data = json.loads(r.json()["choices"][0]["message"]["content"])
                assert data["title"] and data["scenes"]
                assert all(s["text"] and s["search"] for s in data["scenes"])
                return data
            except Exception as e:  # try again, then the fallback model
                error = e
                print(f"{model} failed: {e}")
    raise SystemExit(f"Could not get a script from Groq: {error}")


def speak(text, voice, path):
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, voice, rate="+8%").save(str(path)))


def get_clip(query, path, used_ids):
    for q in (query, "nature"):
        r = requests.get("https://api.pexels.com/videos/search",
                         headers={"Authorization": os.environ["PEXELS_API_KEY"]},
                         params={"query": q, "orientation": "portrait", "per_page": 15},
                         timeout=60)
        r.raise_for_status()
        videos = [v for v in r.json().get("videos", []) if v["id"] not in used_ids]
        random.shuffle(videos)
        for v in videos:
            files = [f for f in v["video_files"]
                     if f.get("file_type") == "video/mp4" and (f.get("height") or 0) >= 960]
            if not files:
                continue
            best = min(files, key=lambda f: abs(f["height"] - 1920))
            with requests.get(best["link"], stream=True, timeout=120) as d:
                d.raise_for_status()
                with open(path, "wb") as fh:
                    for chunk in d.iter_content(1 << 20):
                        fh.write(chunk)
            used_ids.add(v["id"])
            return v.get("user", {}).get("name", "Pexels")
    key = os.getenv("PIXABAY_API_KEY")
    if key:
        r = requests.get("https://pixabay.com/api/videos/",
                         params={"key": key, "q": query[:100], "per_page": 10}, timeout=60)
        r.raise_for_status()
        for v in r.json().get("hits", []):
            f = v["videos"].get("medium") or {}
            if f.get("url"):
                with requests.get(f["url"], stream=True, timeout=120) as d:
                    d.raise_for_status()
                    path.write_bytes(d.content)
                return f"{v.get('user', 'creator')} (Pixabay)"
    raise SystemExit(f"No stock video found for '{query}'")


def duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)])
    return float(out)


def stamp(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def captions(text, seconds, path):
    words = text.replace("{", "(").replace("}", ")").split()
    chunks = [" ".join(words[i:i + 4]) for i in range(0, len(words), 4)]
    total = sum(len(c) for c in chunks)
    lines, t = [], 0.0
    for c in chunks:
        end = t + seconds * len(c) / total
        wrapped = "\\N".join(textwrap.wrap(c, 16))
        lines.append(f"Dialogue: 0,{stamp(t)},{stamp(end)},D,,0,0,0,,{wrapped}")
        t = end
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: D,DejaVu Sans,86,&H0000FFFF,&H00000000,&H00000000,-1,1,6,0,2,80,80,520

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def render_scene(i):
    seconds = duration(OUT / f"{i}.mp3")
    vf = ("scale=1080:1920:force_original_aspect_ratio=increase,"
          f"crop=1080:1920,fps=30,ass={i}.ass,format=yuv420p")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", f"{i}.mp4",
         "-i", f"{i}.mp3", "-map", "0:v:0", "-map", "1:a:0", "-vf", vf,
         "-t", f"{seconds:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", f"scene{i}.mp4"],
        cwd=OUT, check=True)


def main():
    OUT.mkdir(exist_ok=True)
    cfg, history = load("config.json"), load("history.json")
    topic = random.choice(cfg["topics"])
    script = write_script(cfg, topic, history)

    used_ids, credits = set(), []
    for i, scene in enumerate(script["scenes"]):
        speak(scene["text"], cfg["voice"], OUT / f"{i}.mp3")
        credits.append(get_clip(scene["search"], OUT / f"{i}.mp4", used_ids))
        captions(scene["text"], duration(OUT / f"{i}.mp3"), OUT / f"{i}.ass")
        render_scene(i)

    (OUT / "list.txt").write_text(
        "".join(f"file 'scene{i}.mp4'\n" for i in range(len(script["scenes"]))))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", "list.txt", "-c", "copy", "short.mp4"], cwd=OUT, check=True)

    meta = {
        "title": script["title"].replace("<", "").replace(">", "")[:90] + " #Shorts",
        "description": (f"{script.get('description', '')}\n\nStock video: "
                        f"{', '.join(sorted(set(credits)))}").replace("<", "").replace(">", ""),
        "tags": [str(t)[:30] for t in script.get("tags", [])][:10],
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    history.append(script["title"])
    (ROOT / "history.json").write_text(json.dumps(history[-300:], indent=1), encoding="utf-8")
    print(f"Built {OUT / 'short.mp4'} ({duration(OUT / 'short.mp4'):.0f}s): {meta['title']}")


if __name__ == "__main__":
    main()
