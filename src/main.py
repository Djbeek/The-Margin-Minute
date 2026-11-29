import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
WIDTH, HEIGHT = 1080, 1920
VOICE = "en_US-lessac-medium"
PIPER = Path("/tmp/piper")
PIPER.mkdir(exist_ok=True)
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def choose_topic():
    topics = json.loads((ROOT / "topics.json").read_text())
    start = datetime(2026, 11, 28, tzinfo=timezone.utc).date()
    today = datetime.now(timezone.utc).date()
    return topics[(today - start).days % len(topics)]


def create_script(topic):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Add GEMINI_API_KEY under Settings → Secrets and variables → Actions.")
    client = genai.Client(api_key=key)
    prompt = f"""
Write a truthful, engaging 45–55 second YouTube Short for a faceless educational channel called The Margin Minute.
Topic: {topic['topic']}
Angle: {topic['angle']}
Audience: curious general viewers.
Tone: clear, intelligent, conversational, not sensational.
No investment advice, buy/sell recommendations, fabricated statistics, or unsupported claims.
Return JSON only with this exact structure:
{{
 "title": "under 65 characters",
 "description": "one or two sentences and 3 relevant hashtags",
 "narration": "spoken script, 100 to 135 words",
 "scenes": [
   {{"heading":"short heading","caption":"one short explanatory sentence"}}
 ],
 "sources": ["relevant source URL"]
}}
Exactly five scenes. Captions must be readable on a phone. Include only URLs you are confident are real and relevant; otherwise return an empty sources array.
"""
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3),
    )
    data = json.loads(response.text)
    if len(data.get("scenes", [])) != 5:
        raise ValueError("The generated script must contain exactly five scenes.")
    words = len(data.get("narration", "").split())
    if not 85 <= words <= 155:
        raise ValueError(f"Script length outside expected range: {words} words.")
    return data


def font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size)


def make_slide(scene, index):
    image = Image.new("RGB", (WIDTH, HEIGHT), (12, 18, 31))
    d = ImageDraw.Draw(image)
    accent, white, muted = (92, 210, 190), (245, 247, 250), (180, 192, 210)
    d.rounded_rectangle((70, 85, 1010, 165), radius=28, fill=(25, 39, 59))
    d.text((105, 105), "THE MARGIN MINUTE", font=font(32, True), fill=accent)
    d.text((880, 108), f"{index}/5", font=font(30), fill=muted)
    d.rounded_rectangle((90, 310, 990, 900), radius=40, fill=(23, 37, 57), outline=(52, 73, 99), width=3)
    # Decorative, explicitly illustrative line motif; not a real market chart.
    points = [(180, 760), (330, 680), (470, 720), (620, 550), (770, 590), (890, 430)]
    d.line(points, fill=accent, width=12, joint="curve")
    for x, y in points:
        d.ellipse((x-12, y-12, x+12, y+12), fill=white)
    d.text((100, 1060), scene["heading"][:50], font=font(66, True), fill=white)
    words = scene["caption"].split()
    lines, line = [], ""
    for word in words:
        test = (line + " " + word).strip()
        if d.textbbox((0, 0), test, font=font(42))[2] > 850:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    y = 1190
    for item in lines[:5]:
        d.text((105, y), item, font=font(42), fill=muted)
        y += 65
    d.rounded_rectangle((100, 1690, 980, 1705), radius=7, fill=(48, 65, 88))
    d.rounded_rectangle((100, 1690, 100 + 880 * index // 5, 1705), radius=7, fill=accent)
    return image


def download_voice():
    model = PIPER / f"{VOICE}.onnx"
    config = PIPER / f"{VOICE}.onnx.json"
    base = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/"
    if not model.exists():
        urllib.request.urlretrieve(base + f"{VOICE}.onnx", model)
    if not config.exists():
        urllib.request.urlretrieve(base + f"{VOICE}.onnx.json", config)
    return model, config


def build_video(data):
    model, config = download_voice()
    narration = OUT / "narration.wav"
    subprocess.run(["piper", "--model", str(model), "--config", str(config), "--output_file", str(narration)],
                   input=data["narration"].encode(), check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1", str(narration)],
                           capture_output=True, text=True, check=True)
    duration = float(probe.stdout.strip())
    slides = OUT / "slides"
    slides.mkdir(exist_ok=True)
    concat = []
    for i, scene in enumerate(data["scenes"], 1):
        path = slides / f"slide_{i}.png"
        make_slide(scene, i).save(path)
        concat.append(f"file '{path.as_posix()}'")
        concat.append(f"duration {duration / 5:.3f}")
    concat.append(f"file '{(slides / 'slide_5.png').as_posix()}'")
    listing = OUT / "slides.txt"
    listing.write_text("\n".join(concat) + "\n")
    video = OUT / "the-margin-minute.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-i", str(narration), "-vf", "scale=1080:1920,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                    str(video)], check=True)
    return video


def main():
    topic = choose_topic()
    print("Topic:", topic["topic"])
    data = create_script(topic)
    (OUT / "script.json").write_text(json.dumps(data, indent=2))
    video = build_video(data)
    metadata = {"topic": topic, "title": data["title"], "description": data["description"],
                "sources": data.get("sources", []), "video_file": video.name}
    (OUT / "metadata.json").write_text(json.dumps(metadata, indent=2))
    print("Preview ready:", video)


if __name__ == "__main__":
    main()
