import hashlib,json,math,os,subprocess,urllib.request
from pathlib import Path
import soundfile as sf
from kokoro_onnx import Kokoro
from src.diagnostics import PipelineError,preflight,require_tool,run_logged,validate_frames,validate_video
from src.episode_loader import load_episode,output_filename
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/"output"; MODELS=Path("/tmp/kokoro-models")
MODEL=MODELS/"kokoro-v1.0.onnx"; VOICES=MODELS/"voices-v1.0.bin"; URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
OUT.mkdir(exist_ok=True); MODELS.mkdir(exist_ok=True)
def stamp(sec):
 c=int(round(sec*100)); h,c=divmod(c,360000); m,c=divmod(c,6000); z,c=divmod(c,100); return f"{h}:{m:02}:{z:02}.{c:02}"
def main():
 report={}
 try:
  render_mode=os.getenv("RENDER_MODE","preview").strip().lower()
  report=preflight(ROOT,OUT,render_mode=render_mode)
  episode_id=os.getenv("EPISODE_ID","pilot").strip() or "pilot"
  data=load_episode(ROOT,episode_id)
  report["episode_id"]=episode_id
  if not data.get("narration","").strip(): raise PipelineError("Episode narration is empty.")
  checks={MODEL:"beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",VOICES:"bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
  for p,n in [(MODEL,"kokoro-v1.0.onnx"),(VOICES,"voices-v1.0.bin")]:
   if not p.exists(): urllib.request.urlretrieve(URL+n,p)
   if hashlib.sha256(p.read_bytes()).hexdigest()!=checks[p]:
    p.unlink(missing_ok=True); raise PipelineError("Model checksum failed: "+n)
   report["checks"].append(n+" checksum verified")
  t=Kokoro(str(MODEL),str(VOICES))
  try:
   audio,sr=t.create(data["narration"],voice=os.getenv("VOICE","am_adam"),speed=0.97,lang="en-us"); dur=len(audio)/sr
   if dur <= 0: raise PipelineError("Narration synthesis returned empty audio.")
   sf.write(str(OUT/"narration.wav"),audio,sr,subtype="PCM_16")
  finally: t.voices.close()
  words=data["narration"].split(); chunks=words
  header="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,62,&H00FFFFFF,&H0000D7FF,&H00101825,&HAA08101D,-1,0,0,0,100,100,0,0,1,6,3,2,45,45,255,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
  cur=0; events=[]
  for word in chunks:
   end=cur+dur/len(words)
   events.append(f"Dialogue: 0,{stamp(cur)},{stamp(end)},Default,,45,45,255,,{word}")
   cur=end
  (OUT/"captions.ass").write_text(header+"\n".join(events)+"\n")
  render_mode=os.getenv("RENDER_MODE","preview").strip().lower()
  if render_mode not in ("preview","full","chunk","assemble"): raise PipelineError("Invalid RENDER_MODE.")
  blender_env=os.environ.copy(); blender_env["RENDER_MODE"]="full" if render_mode in ("chunk","assemble") else render_mode
  blender_cmd=["blender","-b","-t","2","--python-exit-code","1","--python",str(ROOT/"src/in_this_town_scene.py"),"--",str(OUT),str(dur)]
  if render_mode in ("full","chunk"):
   run_logged(blender_cmd,OUT/"blender.log","Blender "+render_mode,blender_env,timeout_seconds=4800 if render_mode in ("full","chunk") else 600)
  if render_mode=="chunk":
   frames=sorted(OUT.glob("frame_*.png"))
   if not frames: raise PipelineError("Chunk rendered no frames.")
   print(f"CHUNK SUCCESS: {len(frames)} frames {frames[0].name} through {frames[-1].name}",flush=True)
   return
  if render_mode=="preview":
   previews=sorted((OUT/"preview").glob("preview_*.png"))
   if len(previews)<8: raise PipelineError(f"Preview incomplete: {len(previews)} of 8 sample frames found.")
   report["status"]="preview_success"; report["preview_frames"]=[p.name for p in previews]
   (OUT/"metadata.json").write_text(json.dumps({"title":data["title"],"episode_id":episode_id,"mode":"preview","preview_frames":len(previews),"note":"Sampled low-resolution frames only; no full video render was run."},indent=2))
   print("PREVIEW SUCCESS: 8 sampled frames rendered. Review the preview artifact before selecting Full render.",flush=True)
  else:
   if render_mode=="assemble":
    frame_numbers=[]
    for frame_path in OUT.glob("frame_*.png"):
     try: frame_numbers.append(int(frame_path.stem.rsplit("_",1)[1]))
     except ValueError: raise PipelineError("Unexpected frame filename: "+frame_path.name)
    if not frame_numbers: raise PipelineError("No rendered frames were downloaded for assembly.")
    target_frames=max(math.ceil((dur+0.25)*24),max(frame_numbers))
    present=set(frame_numbers)
    missing_frames=[n for n in range(1,target_frames+1) if n not in present]
    if missing_frames:
     require_tool("blender")
     repair_env=os.environ.copy()
     repair_env.update({"RENDER_MODE":"repair","FRAME_START":"1","FRAME_END":str(target_frames),"FRAME_LIST":",".join(map(str,missing_frames))})
     run_logged(blender_cmd,OUT/"repair.log","Repair missing frames",repair_env,timeout_seconds=900)
   first_frame,frame_count=validate_frames(OUT,expected_duration=dur,fps=24)
   video_path=OUT/output_filename(data["title"])
   ffmpeg_cmd=["ffmpeg","-y","-framerate","24","-start_number",str(first_frame),"-i",str(OUT/"frame_%04d.png"),"-i",str(OUT/"narration.wav"),"-vf",f"scale=720:1280:flags=lanczos,subtitles={OUT/'captions.ass'}","-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-shortest","-movflags","+faststart",str(video_path)]
   run_logged(ffmpeg_cmd,OUT/"ffmpeg.log","FFmpeg assembly",os.environ.copy(),timeout_seconds=900)
   qa=validate_video(video_path,frame_count,dur)
   report["quality_check"]=qa; report["status"]="success"
   (OUT/"metadata.json").write_text(json.dumps({"title":data["title"],"episode_id":episode_id,"video_file":video_path.name,"duration_seconds":qa["duration_seconds"],"format":"720x1280 vertical 24fps","visual_style":"Original Blender-rendered block-character animation","sources":data.get("sources",[]),"quality_check":qa},indent=2))
   print("RENDER AND QA SUCCESS:",json.dumps(qa),flush=True)

 except Exception as exc:
  report["status"]="failed"
  report["error"]=str(exc)
  (OUT/"diagnostics.json").write_text(json.dumps(report,indent=2))
  print("SELF-DIAGNOSTIC REPORT:",json.dumps(report,indent=2))
  raise
if __name__=="__main__": main()
