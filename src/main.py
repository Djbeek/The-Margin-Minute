import hashlib,json,os,subprocess,urllib.request
from pathlib import Path
import soundfile as sf
from kokoro_onnx import Kokoro
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/"output"; MODELS=Path("/tmp/kokoro-models")
MODEL=MODELS/"kokoro-v1.0.onnx"; VOICES=MODELS/"voices-v1.0.bin"; URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
OUT.mkdir(exist_ok=True); MODELS.mkdir(exist_ok=True)
def run(a): subprocess.run(a,check=True)
def stamp(sec):
 c=int(round(sec*100)); h,c=divmod(c,360000); m,c=divmod(c,6000); z,c=divmod(c,100); return f"{h}:{m:02}:{z:02}.{c:02}"
def main():
 data=json.loads((ROOT/"scripts.json").read_text())[0]; checks={MODEL:"beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",VOICES:"bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
 for p,n in [(MODEL,"kokoro-v1.0.onnx"),(VOICES,"voices-v1.0.bin")]:
  if not p.exists(): urllib.request.urlretrieve(URL+n,p)
  if hashlib.sha256(p.read_bytes()).hexdigest()!=checks[p]: p.unlink(missing_ok=True); raise RuntimeError("Model checksum failed "+n)
 t=Kokoro(str(MODEL),str(VOICES))
 try:
  audio,sr=t.create(data["narration"],voice=os.getenv("VOICE","am_adam"),speed=1.04,lang="en-us"); dur=len(audio)/sr
  sf.write(str(OUT/"narration.wav"),audio,sr,subtype="PCM_16")
 finally: t.voices.close()
 words=data["narration"].split(); chunks=[" ".join(words[i:i+4]) for i in range(0,len(words),4)]
 header="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,48,&H00FFFFFF,&H0000D7FF,&H00101825,&HAA08101D,-1,0,0,0,100,100,0,0,1,5,2,2,45,45,245,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
 cur=0; events=[]
 for chunk in chunks:
  end=cur+dur*len(chunk.split())/len(words); events.append(f"Dialogue: 0,{stamp(cur)},{stamp(end)},Default,,45,45,245,,{chunk}"); cur=end
 (OUT/"captions.ass").write_text(header+"\n".join(events)+"\n")
 run(["blender","-b","--python",str(ROOT/"src/in_this_town_scene.py"),"--",str(OUT)])
 first_frame=OUT/"frame_0001.png"
 if not first_frame.exists():
  candidates=sorted(OUT.glob("frame_*.png"))
  raise RuntimeError(f"Blender did not create expected frame_0001.png. Found {len(candidates)} frame files.")
 run(["ffmpeg","-y","-framerate","24","-start_number","1","-i",str(OUT/"frame_%04d.png"),"-i",str(OUT/"narration.wav"),"-vf",f"subtitles={OUT/'captions.ass'}","-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","18","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(OUT/"in-this-town-pilot.mp4")])
 (OUT/"metadata.json").write_text(json.dumps({"title":data["title"],"duration_seconds":round(dur,2),"format":"720x1280 vertical 24fps","visual_style":"Original Blender-rendered block-character animation","sources":data["sources"]},indent=2))
 print("Rendered",OUT/"in-this-town-pilot.mp4")
if __name__=="__main__": main()
