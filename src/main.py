import json
import re
import subprocess
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
SLIDES = OUT / "slides"
PIPER = Path("/tmp/piper")
OUT.mkdir(exist_ok=True)
SLIDES.mkdir(exist_ok=True)
PIPER.mkdir(exist_ok=True)
W, H, FPS = 1080, 1920, 30
VOICE = "en_US-lessac-medium"
BG = (9, 16, 29)
PANEL = (20, 34, 55)
ACCENT = (83, 224, 194)
WHITE = (247, 249, 252)
MUTED = (184, 198, 216)


def choose_script():
    scripts = json.loads((ROOT / "scripts.json").read_text())
    day = datetime.now(timezone.utc).date().toordinal()
    return scripts[day % len(scripts)]


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size)


def centered(draw, xy, text, fnt, fill):
    box = draw.textbbox((0, 0), text, font=fnt)
    draw.text((xy[0] - (box[2] - box[0]) / 2, xy[1]), text, font=fnt, fill=fill)


def rounded(draw, box, fill, outline=None, radius=28, width=3):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_visual(draw, idx, scene, video_title):
    key = (video_title + ' ' + scene.get('heading', '') + ' ' + scene.get('caption', '')).lower()
    rounded(draw, (76, 300, 1004, 940), PANEL, (49, 73, 101), 42, 3)
    cx, cy = 540, 610
    if "bond" in key or "yield" in key or "coupon" in key or "interest" in key:
        coral = (255, 151, 132)
        if idx == 1:
            rounded(draw, (260, 390, 820, 810), (30, 53, 78), ACCENT, 34, 4)
            centered(draw, (540, 455), "BOND CERTIFICATE", font(38, True), WHITE)
            centered(draw, (540, 570), "COUPON", font(30, True), MUTED)
            centered(draw, (540, 635), "5%  •  FIXED", font(56, True), ACCENT)
            centered(draw, (540, 735), "Payment terms stay the same", font(25), WHITE)
        elif idx == 2:
            rounded(draw, (140, 420, 485, 780), (30, 53, 78), ACCENT, 28, 4)
            rounded(draw, (595, 420, 940, 780), (30, 53, 78), coral, 28, 4)
            centered(draw, (312, 480), "OLD BOND", font(32, True), WHITE)
            centered(draw, (312, 600), "5%", font(76, True), ACCENT)
            centered(draw, (767, 480), "NEW BOND", font(32, True), WHITE)
            centered(draw, (767, 600), "7%", font(76, True), coral)
            centered(draw, (540, 835), "Illustrative yields", font(29, True), WHITE)
        elif idx == 3:
            rounded(draw, (170, 420, 910, 790), (30, 53, 78), None, 28)
            centered(draw, (540, 485), "OLDER BOND", font(34, True), WHITE)
            centered(draw, (540, 590), "MARKET PRICE", font(31, True), MUTED)
            centered(draw, (540, 685), "↓  PRICE FALLS", font(54, True), coral)
        elif idx == 4:
            rounded(draw, (170, 420, 910, 790), (30, 53, 78), None, 28)
            centered(draw, (540, 490), "MARKET RATES FALL", font(40, True), ACCENT)
            centered(draw, (540, 600), "EXISTING BOND", font(34, True), WHITE)
            centered(draw, (540, 690), "↑  PRICE MAY RISE", font(52, True), ACCENT)
        else:
            rounded(draw, (170, 420, 910, 790), (30, 53, 78), ACCENT, 28, 3)
            centered(draw, (540, 490), "COUPON RATE", font(32, True), MUTED)
            centered(draw, (540, 590), "DOES NOT CHANGE", font(48, True), WHITE)
            centered(draw, (540, 690), "when market price moves", font(30), ACCENT)
    elif "inflation" in key or "basket" in key or "price" in key:
        items = [("FOOD", 220, 470), ("HOME", 540, 470), ("TRAVEL", 860, 470), ("CARE", 380, 730), ("GOODS", 700, 730)]
        for label, x, y in items:
            rounded(draw, (x-115, y-75, x+115, y+75), (31, 54, 79), (68, 100, 130), 24, 3)
            centered(draw, (x, y-22), label, font(30, True), WHITE)
        centered(draw, (540, 860), "A BASKET, NOT ONE PRICE", font(32, True), ACCENT)
    elif "scarcity" in key or "supply" in key or "demand" in key:
        for x in (260, 410, 560, 710, 860):
            rounded(draw, (x-48, 430, x+48, 590), (44, 76, 105), ACCENT, 15, 3)
        centered(draw, (540, 675), "SUPPLY", font(42, True), WHITE)
        draw.line((210, 770, 870, 770), fill=(255, 164, 139), width=10)
        draw.polygon([(870,770),(830,740),(830,800)], fill=(255,164,139))
        centered(draw, (540, 820), "FEWER UNITS • COMPETING BUYERS", font(28, True), ACCENT)
    elif "opportunity" in key or "choice" in key or "cost" in key:
        rounded(draw, (150, 430, 490, 760), (32, 58, 83), ACCENT, 28, 4)
        rounded(draw, (590, 430, 930, 760), (32, 58, 83), (255, 164, 139), 28, 4)
        centered(draw, (320, 520), "OPTION A", font(42, True), WHITE)
        centered(draw, (320, 620), "CHOOSE", font(34, True), ACCENT)
        centered(draw, (760, 520), "OPTION B", font(42, True), WHITE)
        centered(draw, (760, 620), "GIVE UP", font(34, True), (255, 164, 139))
        centered(draw, (540, 830), "THE NEXT-BEST ALTERNATIVE", font(31, True), WHITE)
    else:
        # Generic concept flow, distinct numbered cards rather than a fake market chart.
        labels = ["IDEA", "CHOICE", "RESULT"]
        for i, label in enumerate(labels):
            x = 235 + i * 305
            rounded(draw, (x-125, 500, x+125, 730), (31, 55, 81), ACCENT, 30, 3)
            centered(draw, (x, 555), str(i+1), font(58, True), ACCENT)
            centered(draw, (x, 645), label, font(27, True), WHITE)
            if i < 2:
                draw.line((x+135, 615, x+170, 615), fill=MUTED, width=8)
                draw.polygon([(x+170,615),(x+150,600),(x+150,630)], fill=MUTED)


def make_slide(scene, idx, title):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # Brand header and section marker
    rounded(d, (64, 70, 1016, 165), (22, 38, 60), None, 32)
    d.text((100, 98), "THE MARGIN MINUTE", font=font(32, True), fill=ACCENT)
    d.text((885, 100), f"{idx:02d} / 05", font=font(28, True), fill=MUTED)
    d.rounded_rectangle((100, 205, 980, 218), radius=6, fill=(40, 58, 82))
    d.rounded_rectangle((100, 205, 100 + int(880*idx/5), 218), radius=6, fill=ACCENT)
    draw_visual(d, idx, scene, title)
    # Text hierarchy
    d.text((100, 1030), "THE BIG IDEA", font=font(25, True), fill=ACCENT)
    heading = textwrap.wrap(scene["heading"], width=25)
    y = 1090
    for line in heading[:2]:
        d.text((95, y), line, font=font(64, True), fill=WHITE)
        y += 82
    caption = textwrap.wrap(scene["caption"], width=37)
    y += 35
    for line in caption[:3]:
        d.text((100, y), line, font=font(39), fill=MUTED)
        y += 60
    rounded(d, (78, 1490, 1002, 1600), (21, 36, 57), (49, 73, 101), 28, 2)
    d.text((112, 1526), "ECONOMICS  •  FINANCE  •  EXPLAINED", font=font(25, True), fill=ACCENT)
    return im


def run(args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def probe_duration(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                            capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def srt_time(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def make_subtitles(text, duration):
    # Explicit ASS canvas and line breaks keep captions readable on a 9:16 frame.
    words = re.findall(r"\S+", text.strip())
    chunks, current = [], []
    for word in words:
        current.append(word)
        if len(current) >= 6 or word.endswith((".", "?", "!", ";", ":")):
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    weights = [max(1, len(chunk.split())) for chunk in chunks]
    total = sum(weights)
    def ass_time(value):
        centis = int(round(value * 100))
        h, rem = divmod(centis, 360000)
        m, rem = divmod(rem, 6000)
        sec, cs = divmod(rem, 100)
        return f"{h}:{m:02}:{sec:02}.{cs:02}"
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,48,&H00FFFFFF,&H0000FFFF,&H00101825,&H9909101D,-1,0,0,0,100,100,0,0,3,3,0,2,80,80,190,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    cursor = 0.0
    events = []
    for chunk, weight in zip(chunks, weights):
        start = cursor
        cursor += duration * weight / total
        safe_words = chunk.replace("{", "(").replace("}", ")").split()
        # Two short lines, centered inside the mobile-safe caption area.
        lines = [" ".join(safe_words[:2]), " ".join(safe_words[2:])]
        safe = r"\\N".join(line for line in lines if line)
        events.append(f"Dialogue: 0,{ass_time(start)},{ass_time(cursor)},Default,,80,80,230,,{safe}")
    path = OUT / "captions.ass"
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return path


def build_video(data):
    model = PIPER / f"{VOICE}.onnx"
    config = PIPER / f"{VOICE}.onnx.json"
    base = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/"
    if not model.exists():
        run(["curl", "-L", "--fail", base + f"{VOICE}.onnx", "-o", str(model)])
    if not config.exists():
        run(["curl", "-L", "--fail", base + f"{VOICE}.onnx.json", "-o", str(config)])
    narration = OUT / "narration.wav"
    run(["piper", "--model", str(model), "--config", str(config), "--output_file", str(narration)],
        input=data["narration"].encode())
    duration = probe_duration(narration)
    captions = make_subtitles(data["narration"], duration)
    per_scene = duration / len(data["scenes"])
    segment_paths = []
    for i, scene in enumerate(data["scenes"], 1):
        image_path = SLIDES / f"slide_{i}.png"
        make_slide(scene, i, data["title"]).save(image_path)
        segment = OUT / f"segment_{i}.mp4"
        frames = max(1, round(per_scene * FPS))
        # Gentle Ken Burns push-in gives each illustrated scene movement.
        vf = f"zoompan=z='min(zoom+0.00055,1.08)':d=1:s={W}x{H}:fps={FPS},format=yuv420p"
        run(["ffmpeg", "-y", "-loop", "1", "-i", str(image_path), "-t", f"{per_scene:.3f}",
             "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
             str(segment)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        segment_paths.append(segment)
    concat_file = OUT / "segments.txt"
    concat_file.write_text("\n".join(f"file '{p.as_posix()}'" for p in segment_paths) + "\n")
    silent = OUT / "silent.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-c", "copy", str(silent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    video = OUT / "the-margin-minute.mp4"
    subtitle_filter = "subtitles=output/captions.ass"
    run(["ffmpeg", "-y", "-i", str(silent), "-i", str(narration), "-vf", subtitle_filter,
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "22", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", str(video)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return video


def main():
    data = choose_script()
    if len(data.get("scenes", [])) != 5:
        raise ValueError("Each script must contain exactly five scenes.")
    OUT.joinpath("script.json").write_text(json.dumps(data, indent=2))
    video = build_video(data)
    metadata = {"title": data["title"], "description": data["description"],
                "sources": data.get("sources", []), "video_file": video.name,
                "format": "1080x1920 vertical", "captions": "phrase-synchronized ASS captions, bottom aligned and sized for 1080x1920",
                "visuals": "scene-specific illustrated graphics with gentle zoom animation"}
    OUT.joinpath("metadata.json").write_text(json.dumps(metadata, indent=2))
    print("Preview ready:", video)


if __name__ == "__main__":
    main()
