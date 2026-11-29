import hashlib
import json
import math
import os
import subprocess
import textwrap
import urllib.request
import wave
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
FRAMES = OUT / "frames"
MODELS = Path("/tmp/kokoro-models")
W, H, FPS = 1080, 1920, 30
VOICE = os.getenv("VOICE", "am_adam")
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
MODEL_PATH = MODELS / "kokoro-v1.0.onnx"
VOICES_PATH = MODELS / "voices-v1.0.bin"

BG = (8, 13, 25)
INK = (15, 24, 40)
PANEL = (23, 37, 58)
WHITE = (248, 249, 252)
MUTED = (184, 198, 215)
LIME = (190, 245, 91)
PINK = (255, 112, 139)
GOLD = (255, 197, 87)
BLUE = (89, 181, 255)

OUT.mkdir(exist_ok=True)
FRAMES.mkdir(exist_ok=True)
MODELS.mkdir(exist_ok=True)


def run(args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def get_font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size)


def center(draw, xy, text, fnt, fill):
    box = draw.textbbox((0, 0), text, font=fnt)
    draw.text((xy[0] - (box[2] - box[0]) / 2, xy[1]), text, font=fnt, fill=fill)


def rounded(draw, box, fill, outline=None, radius=30, width=3):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def fit_lines(text, width=28):
    return textwrap.wrap(text, width=width)


def draw_raccoon(draw, x, y, scale=1.0, pose="sneak"):
    # Original recurring character: a tiny subscription "mob boss".
    def p(v): return int(v * scale)
    # trench coat
    rounded(draw, (x-p(105), y-p(5), x+p(105), y+p(225)), (54, 65, 86), (8, 12, 22), p(42), p(6))
    draw.polygon([(x-p(72), y+p(25)), (x, y+p(145)), (x+p(72), y+p(25))], fill=(35, 44, 62))
    # head and ears
    draw.ellipse((x-p(100), y-p(165), x-p(42), y-p(105)), fill=(112, 119, 130), outline=(8,12,22), width=p(5))
    draw.ellipse((x+p(42), y-p(165), x+p(100), y-p(105)), fill=(112, 119, 130), outline=(8,12,22), width=p(5))
    draw.ellipse((x-p(95), y-p(175), x+p(95), y+p(25)), fill=(145, 151, 160), outline=(8,12,22), width=p(6))
    # face mask
    draw.polygon([(x-p(90),y-p(90)),(x-p(42),y-p(130)),(x,y-p(95)),(x+p(42),y-p(130)),(x+p(90),y-p(90)),(x+p(55),y-p(35)),(x,y-p(55)),(x-p(55),y-p(35))], fill=(35,42,55))
    draw.ellipse((x-p(48), y-p(100), x-p(18), y-p(70)), fill=WHITE)
    draw.ellipse((x+p(18), y-p(100), x+p(48), y-p(70)), fill=WHITE)
    draw.ellipse((x-p(38), y-p(92), x-p(23), y-p(77)), fill=(10,14,22))
    draw.ellipse((x+p(23), y-p(92), x+p(38), y-p(77)), fill=(10,14,22))
    draw.ellipse((x-p(12), y-p(54), x+p(12), y-p(36)), fill=(20,22,28))
    # tie
    draw.polygon([(x-p(18),y+p(25)),(x+p(18),y+p(25)),(x+p(12),y+p(90)),(x,y+p(112)),(x-p(12),y+p(90))], fill=PINK)
    # tail
    draw.arc((x+p(55),y+p(75),x+p(220),y+p(265)), 210, 35, fill=(145,151,160), width=p(35))
    for offset in (0, 55, 110):
        draw.arc((x+p(65+offset),y+p(105),x+p(195),y+p(250)), 210, 35, fill=(45,52,65), width=p(12))
    # briefcase or cash
    if pose in ("briefcase", "caught"):
        rounded(draw,(x-p(170),y+p(120),x-p(65),y+p(205)),(36,45,61),GOLD,p(12),p(5))
        draw.rectangle((x-p(132),y+p(112),x-p(100),y+p(127)),fill=GOLD)
        center(draw,(x-p(118),y+p(145)),"$",get_font(p(36),True),LIME)


def background():
    im = Image.new("RGB", (W,H), BG)
    d = ImageDraw.Draw(im)
    # subtle vertical glow bands and grain-free graphic texture
    for y in range(0,H,120):
        d.line((0,y,W,y), fill=(12,19,33), width=2)
    return im


def scene_art(scene, idx, total):
    im = background()
    d = ImageDraw.Draw(im)
    # Brand chip, restrained and consistent.
    rounded(d,(58,62,440,132),(24,38,57),None,28)
    d.text((88,82),"THE MARGIN MINUTE",font=get_font(25,True),fill=LIME)
    d.text((930,83),f"{idx:02d}/{total:02d}",font=get_font(25,True),fill=MUTED)
    kind = scene["visual"]
    if kind == "hook":
        # Bank account as a vault; raccoon sneaks out with the cash.
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        rounded(d,(250,520,830,950),(12,20,34),LIME,42,8)
        d.ellipse((420,625,660,865),outline=GOLD,width=24)
        d.ellipse((485,690,595,800),fill=GOLD)
        draw_raccoon(d,700,610,1.28,"briefcase")
        center(d,(540,390),"YOUR BANK ACCOUNT",get_font(42,True),WHITE)
        center(d,(540,1020),"UNDER NEW MANAGEMENT",get_font(32,True),PINK)
    elif kind == "drips":
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        draw_raccoon(d,540,530,1.12,"sneak")
        # tiny recurring charges falling into his coat pocket
        for x,y,label in [(240,650,"$9"),(830,700,"$12"),(290,900,"$8"),(820,930,"$15")]:
            d.ellipse((x-58,y-58,x+58,y+58),fill=GOLD,outline=WHITE,width=5)
            center(d,(x,y-22),label,get_font(30,True),INK)
        center(d,(540,1040),"JUST A FEW DOLLARS...",get_font(34,True),WHITE)
    elif kind == "subscriptions":
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        labels=[("STREAM",PINK),("MUSIC",LIME),("GYM",BLUE),("CLOUD",GOLD)]
        for i,(label,col) in enumerate(labels):
            x=205+i*225
            rounded(d,(x-88,520,x+88,750),(37,53,75),col,28,6)
            center(d,(x,585),label,get_font(24,True),WHITE)
            center(d,(x,660),"$10",get_font(44,True),col)
        draw_raccoon(d,540,900,.72,"sneak")
    elif kind == "monthly":
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        center(d,(540,475),"6 SUBSCRIPTIONS",get_font(43,True),WHITE)
        center(d,(540,635),"×  $10",get_font(82,True),LIME)
        d.line((290,755,790,755),fill=MUTED,width=5)
        center(d,(540,810),"=  $60 / MONTH",get_font(58,True),GOLD)
        center(d,(540,965),"THE LITTLE CHARGES ADD UP",get_font(28,True),MUTED)
    elif kind == "yearly":
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        center(d,(540,455),"$60 × 12 MONTHS",get_font(43,True),WHITE)
        center(d,(540,635),"$720",get_font(142,True),LIME)
        center(d,(540,810),"IN ONE YEAR",get_font(43,True),GOLD)
        draw_raccoon(d,540,970,.62,"briefcase")
    elif kind == "autopilot":
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        # Calendar and auto-renew loop
        rounded(d,(220,455,860,900),(32,48,70),BLUE,32,5)
        d.rectangle((220,455,860,565),fill=BLUE)
        for row in range(3):
            for col in range(5):
                x=300+col*115; y=635+row*75
                rounded(d,(x-28,y-22,x+28,y+22),(57,75,99),None,10)
        center(d,(540,985),"RENEWS WHILE YOU SLEEP",get_font(32,True),PINK)
    elif kind == "audit":
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        center(d,(540,450),"THE 60-SECOND AUDIT",get_font(42,True),LIME)
        for i,label in enumerate(["OPEN YOUR BANK APP","FIND RECURRING CHARGES","CANCEL WHAT YOU DON'T USE"]):
            y=570+i*145
            rounded(d,(190,y,890,y+100),(31,49,70),None,24)
            d.ellipse((225,y+24,278,y+77),outline=LIME,width=6)
            d.line((237,y+51,250,y+64),fill=LIME,width=6)
            d.line((250,y+64,269,y+36),fill=LIME,width=6)
            d.text((310,y+29),label,font=get_font(24,True),fill=WHITE)
    elif kind == "payoff":
        rounded(d,(100,330,980,1110),PANEL,(48,67,91),52,4)
        draw_raccoon(d,540,565,1.28,"caught")
        # red "cancelled" stamp
        d.rounded_rectangle((260,925,820,1040),radius=24,outline=PINK,width=9)
        center(d,(540,950),"SUBSCRIPTION",get_font(30,True),WHITE)
        center(d,(540,995),"MAFIA: BUSTED",get_font(42,True),PINK)
    # Large hook/scene phrase, but never a duplicate of captions.
    title=scene.get("screen_title","")
    if title:
        lines=fit_lines(title,22)[:2]
        y=1220
        for line in lines:
            center(d,(540,y),line,get_font(54,True),WHITE)
            y+=70
    # Thin progress line.
    d.rounded_rectangle((78,1450,1002,1462),radius=6,fill=(36,51,72))
    d.rounded_rectangle((78,1450,78+int(924*idx/total),1462),radius=6,fill=LIME)
    return im


def download_model():
    expected = {
        MODEL_PATH: "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
        VOICES_PATH: "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    }
    for path,name in [(MODEL_PATH,"kokoro-v1.0.onnx"),(VOICES_PATH,"voices-v1.0.bin")]:
        if not path.exists():
            print("Downloading",name)
            urllib.request.urlretrieve(MODEL_URL+name,path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected[path]:
            path.unlink(missing_ok=True)
            raise RuntimeError(f"SHA-256 verification failed for {name}")


def synthesize(tts, text, voice, output_path):
    audio, sr = tts.create(text, voice=voice, speed=1.04, lang="en-us")
    sf.write(str(output_path),audio,sr,subtype="PCM_16")
    return float(len(audio))/sr, sr


def ass_time(seconds):
    cs=int(round(seconds*100))
    h,cs=divmod(cs,360000); m,cs=divmod(cs,6000); s,cs=divmod(cs,100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def make_captions(scenes, durations):
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,60,&H00FFFFFF,&H00FFFFFF,&H00101825,&HAA08101D,-1,0,0,0,100,100,0,0,1,5,2,2,80,80,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events=[]; cursor=0.0
    for scene,duration in zip(scenes,durations):
        words=scene["narration"].split()
        chunks=[]
        for i in range(0,len(words),4):
            chunks.append(" ".join(words[i:i+4]))
        weights=[max(1,len(x.split())) for x in chunks]
        total=sum(weights)
        for chunk,weight in zip(chunks,weights):
            start=cursor
            cursor += duration*weight/total
            safe=chunk.replace("{","(").replace("}",")")
            events.append(f"Dialogue: 0,{ass_time(start)},{ass_time(cursor)},Default,,80,80,250,,{safe}")
    (OUT/"captions.ass").write_text(header+"\n".join(events)+"\n",encoding="utf-8")


def build():
    data=json.loads((ROOT/"scripts.json").read_text())[0]
    download_model()
    tts=Kokoro(str(MODEL_PATH),str(VOICES_PATH))
    try:
        scenes=data["scenes"]
        durations=[]; audios=[]; sample_rate=None
        for i,scene in enumerate(scenes,1):
            wav=OUT/f"voice_{i:02d}.wav"
            duration,sr=synthesize(tts,scene["narration"],VOICE,wav)
            durations.append(duration); audios.append(wav); sample_rate=sr
            art=scene_art(scene,i,len(scenes))
            art.save(FRAMES/f"scene_{i:02d}.png")
        # A second voice sample is included so the creator can compare the voice direction.
        audition="There's a tiny criminal living in your bank account. He doesn't steal a thousand dollars at once. He takes nine bucks here, twelve bucks there."
        for audition_voice in ("am_adam","af_heart"):
            audio,sr=tts.create(audition,voice=audition_voice,speed=1.04,lang="en-us")
            sf.write(str(OUT/f"voice_audition_{audition_voice}.wav"),audio,sr,subtype="PCM_16")
        make_captions(scenes,durations)
        narration=OUT/"narration.wav"
        run(["ffmpeg","-y",*sum(([ "-i",str(p)] for p in audios),[]),"-filter_complex",
             f"concat=n={len(audios)}:v=0:a=1[out]","-map","[out]",str(narration)],
             stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        segments=[]
        for i,duration in enumerate(durations,1):
            img=FRAMES/f"scene_{i:02d}.png"
            seg=OUT/f"segment_{i:02d}.mp4"
            frames=max(1,round(duration*FPS))
            # Distinct crop movement per scene, gentle enough to preserve caption legibility.
            zoom=f"zoompan=z='min(zoom+0.0007,1.055)':d=1:s={W}x{H}:fps={FPS},format=yuv420p"
            run(["ffmpeg","-y","-loop","1","-i",str(img),"-t",f"{duration:.3f}","-vf",zoom,
                 "-an","-c:v","libx264","-preset","veryfast","-crf","20",str(seg)],
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            segments.append(seg)
        concat=OUT/"segments.txt"
        concat.write_text("\n".join(f"file '{p.as_posix()}'" for p in segments)+"\n")
        silent=OUT/"silent.mp4"
        run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(silent)],
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        final=OUT/"the-margin-minute.mp4"
        run(["ffmpeg","-y","-i",str(silent),"-i",str(narration),"-vf","subtitles=output/captions.ass",
             "-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","20",
             "-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(final)],
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        metadata={"title":data["title"],"description":data["description"],"video_file":final.name,
                  "voice":VOICE,"format":"1080x1920 vertical","duration_seconds":round(sum(durations),2),
                  "sources":data["sources"],"production_notes":"Original illustrated raccoon character, scene-specific motion graphics, Kokoro TTS, phrase captions. Review the two voice auditions before publishing."}
        (OUT/"metadata.json").write_text(json.dumps(metadata,indent=2))
        print("Preview ready:",final)
        print("Voice auditions:",OUT/"voice_audition_am_adam.wav",OUT/"voice_audition_af_heart.wav")
    finally:
        tts.voices.close()


if __name__=="__main__":
    build()
