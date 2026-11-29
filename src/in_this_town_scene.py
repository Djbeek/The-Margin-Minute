import bpy, math, sys, os
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.timeline import scale_frame
from src.shot_plan import CAMERA_PRESETS, scaled_shot_plan
# Tight close-ups keep the town sign out of the top edge of the vertical frame.
CAMERA_PRESETS["hero_close"] = ((-.7,-6.4,2.8),(-.7,-2.2,2.05),55)
CAMERA_PRESETS["neighbor_close"] = ((2.0,-6.2,2.8),(2.0,-1.2,2.05),55)

args=sys.argv[sys.argv.index("--")+1:]; out=args[0]; narration_seconds=float(args[1]) if len(args)>1 else 40.0
BASELINE_END=960
TARGET_END=max(2, math.ceil((narration_seconds+0.25)*24))
def timeline_frame(frame):
 return scale_frame(frame, BASELINE_END, TARGET_END)

bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
available_engines={item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
# Workbench is dramatically faster for this deliberately stylized block-character short.
# It preserves material colors, outlines, cavity and shadows without expensive path lighting.
if "BLENDER_WORKBENCH" in available_engines:
 s.render.engine="BLENDER_WORKBENCH"
 shade=s.display.shading
 shade.light="STUDIO"
 shade.color_type="MATERIAL"
 shade.show_shadows=True
 shade.show_cavity=True
 shade.cavity_type="BOTH"
 shade.curvature_ridge_factor=1.15
 shade.curvature_valley_factor=1.0
 shade.show_specular_highlight=True
 shade.show_object_outline=True
 shade.object_outline_color=(.012,.018,.03)
 shade.background_type="WORLD"
else:
 s.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
RENDER_MODE=os.getenv("RENDER_MODE","preview").strip().lower()
s.render.resolution_x=720; s.render.resolution_y=1280; s.render.resolution_percentage=35 if RENDER_MODE=="preview" else 100
s.render.threads_mode="FIXED"; s.render.threads=2
if hasattr(s, "eevee") and hasattr(s.eevee, "taa_render_samples"): s.eevee.taa_render_samples=16 if RENDER_MODE=="preview" else 64
s.render.fps=24; s.frame_start=1; s.frame_end=TARGET_END
s.render.image_settings.file_format="PNG"; s.render.filepath=out+"/frame_"
s.world.color=(.025,.035,.07)
def mat(n,c,metal=0,emission=0):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.metallic=metal; m.roughness=.48
 m.use_nodes=True
 bsdf=m.node_tree.nodes.get("Principled BSDF")
 if bsdf:
  bsdf.inputs["Base Color"].default_value=(*c,1)
  bsdf.inputs["Metallic"].default_value=metal
  bsdf.inputs["Roughness"].default_value=.42
  if emission:
   bsdf.inputs["Emission Color"].default_value=(*c,1)
   bsdf.inputs["Emission Strength"].default_value=emission
 return m
def cube(n,loc,dim,ma,bev=.04):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=n; o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(ma)
 if bev: b=o.modifiers.new("Rounded block edges","BEVEL"); b.width=bev; b.segments=2; o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
 return o
def txt(t,loc,size,ma):
 c=bpy.data.curves.new("Town sign","FONT"); c.body=t; c.size=size; o=bpy.data.objects.new(t,c); s.collection.objects.link(o); o.location=loc; o.rotation_euler=(math.pi/2,0,0); o.data.materials.append(ma); return o
def light(loc,power,color,size):
 bpy.ops.object.light_add(type="AREA",location=loc); o=bpy.context.object; o.data.energy=power; o.data.color=color; o.data.shape="DISK"; o.data.size=size; o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat("-Z","Y").to_euler()
grass=mat("Grass",(.12,.42,.2)); road=mat("Road",(.055,.075,.12)); skin=mat("Skin",(.95,.63,.43)); shirt=mat("Yellow hoodie", (1.0,.58,.035),emission=.08); blue=mat("Blue shirt",(.045,.28,.95),emission=.06); black=mat("Black",(.012,.018,.03)); white=mat("White",(.98,.98,1),emission=.12); brick=mat("Warm buildings",(.48,.19,.11)); teal=mat("Teal",(.025,.42,.39)); wave=mat("Soundwave cyan",(.025,.48,.72),emission=.45); red=mat("Danger red",(.95,.025,.035),emission=.12)
gold=mat("Warm gold", (1.0,.62,.08),emission=.18); meter_bg=mat("Meter face",(.08,.13,.2)); meter_text=mat("Meter lettering",(.9,.98,1),emission=.7); meter_low=mat("Meter green",(.12,.85,.38),emission=.5); meter_mid=mat("Meter amber",(1,.55,.06),emission=.5); meter_high=mat("Meter red",(1,.035,.035),emission=.6)
cube("Town ground",(0,1,-.4),(40,40,.6),grass); cube("Main street",(0,-1,-.03),(40,5,.16),road)
for x in [-10,-6,6,10]:
 cube("Town building",(x,5,2.5),(4,4,5),brick if x<0 else teal)
 for z in [1.2,2.5,3.8]:
  for xx in [x-1,x+1]: cube("Window",(xx,2.95,z),(.65,.08,.7),white,.02)
cube("Town hall",(0,5,2.6),(5,4,5.2),teal); cube("Town sign",(0,2.92,4.3),(4.6,.15,.75),white)
txt("QUIETVILLE",(-1.65,2.8,4.12),.48,black)
# Character rigs built from simple block meshes and pivoted limbs
def character(name,x,y,top):
 root=bpy.data.objects.new(name+" root",None); s.collection.objects.link(root); root.location=(x,y,0); arms=[]; legs=[]
 def part(label,loc,dim,ma):
  o=cube(name+" "+label,(0,0,0),dim,ma); o.parent=root; o.location=loc; return o
 part("torso",(0,0,1.55),(.92,.48,1.05),top); part("head",(0,-.01,2.42),(.82,.72,.82),skin); part("hair",(0,0,2.83),(.86,.74,.18),black)
 for ex in [-.18,.18]: part("eye",(ex,-.38,2.5),(.09,.04,.11),black)
 part("mouth",(0,-.385,2.27),(.22,.035,.055),black)
 for side in [-1,1]:
  p=bpy.data.objects.new(name+" arm pivot",None); s.collection.objects.link(p); p.parent=root; p.location=(side*.58,0,1.9)
  a=cube(name+" arm",(0,0,0),(.27,.32,.85),top); a.parent=p; a.location=(0,0,-.4); arms.append(p)
  lp=bpy.data.objects.new(name+" leg pivot",None); s.collection.objects.link(lp); lp.parent=root; lp.location=(side*.22,0,1.02)
  l=cube(name+" leg",(0,0,0),(.32,.38,.9),black); l.parent=lp; l.location=(0,0,-.42); legs.append(lp)
 return root,arms,legs
hero,ha,hl=character("YOU",-.7,-2.2,shirt)
neighbor,na,nl=character("Neighbor",2.0,-1.2,blue)
# A few recurring townspeople make the final "entire town" payoff believable.
townies=[
 character("Townie Coral",-4.2,-.7,teal),
 character("Townie Red",4.1,-.5,red),
 character("Townie Blue",5.6,1.0,blue),
]
# Loudness meter: each everyday sound makes the wave larger
cube("Sound meter housing",(4.7,1.7,2.4),(2.35,.3,3.45),black)
cube("Sound meter bright face",(4.7,1.49,2.4),(2.12,.08,3.2),meter_bg,.06)
txt("VOLUME",(4.0,1.42,3.72),.28,meter_text)
for i,label in enumerate(["1x","2x","4x","8x"]):
 z=3.18-i*.62
 txt(label,(3.93,1.405,z),.3,meter_text)
 cube("Meter level "+label,(4.9,1.405,z+.1),(0.72,.055,.16),[meter_low,meter_mid,meter_mid,meter_high][i],.025)
cube("Meter needle",(4.75,1.36,1.03),(.95,.055,.09),gold,.025)
# Rings are toruses animated larger toward camera for sound bursts
for idx,frame in enumerate([80,230,390,560,740]):
 bpy.ops.mesh.primitive_torus_add(major_radius=.45,minor_radius=.045,major_segments=32,minor_segments=8,location=(0,-1.65,2.2))
 ring=bpy.context.object; ring.name="Expanding sound ring "+str(idx); ring.data.materials.append(wave)
 ring.rotation_euler=(math.pi/2,0,0)
 for f,sc in [(frame,(.12,.12,.12)),(frame+18,(.52+idx*.035,.52+idx*.035,.52+idx*.035)),(frame+30,(.68+idx*.035,.68+idx*.035,.68+idx*.035)),(frame+90,(.12,.12,.12))]:
  ring.scale=sc; ring.keyframe_insert(data_path="scale",frame=timeline_frame(f))
# Objects that create the escalating sounds
door=cube("Slamming door",(-3,-1,1.4),(1.55,.18,2.8),red)
# A true hinge pivot makes the door swing around its left edge rather than its center.
hinge=bpy.data.objects.new("Door hinge pivot",None); s.collection.objects.link(hinge); hinge.location=(-3.72,-1.13,1.4)
door.parent=hinge; door.location=(.775,0,0)
# Visible trim, handle, and hinge details make the door read as a door in close-up.
cube("Door frame left",(-3.88,-1,1.4),(.16,1.78,3.02),gold,.035)
cube("Door frame right",(-2.12,-1,1.4),(.16,1.78,3.02),gold,.035)
handle=cube("Door handle",(-2.48,-1.13,1.38),(.12,.12,.12),gold,.04)
handle.parent=hinge; handle.location=(1.24,-.02,-.02)
for hz in [.45,1.35,2.35]:
 cube("Door hinge detail",(-3.72,-1.13,hz),(.08,.06,.22),black,.02)
for f,ang in [(1,0),(70,0),(95,-1.15),(125,0),(960,0)]:
 hinge.rotation_euler[2]=ang; hinge.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
# Hero reacts, signals, and finally dances. Each beat is visible in the actual camera cuts.
for f,loc in [(1,(-.7,-2.2,0)),(250,(-.7,-2.2,0)),(410,(-.7,-2.2,.1)),(620,(-.7,-2.2,0)),(790,(.4,-2.2,0)),(820,(.4,-2.2,.18)),(850,(.4,-2.2,0)),(880,(.4,-2.2,.18)),(920,(.4,-2.2,0)),(960,(.4,-2.2,.1))]:
 hero.location=loc; hero.keyframe_insert(data_path="location",frame=timeline_frame(f))
for i,a in enumerate(ha):
 for f,v in [(1,0),(250,0),(420,1.2 if i==0 else -1.2),(600,1.2 if i==0 else -1.2),(760,0),(810,1.0 if i==0 else -1.0),(850,-.9 if i==0 else .9),(900,1.0 if i==0 else -1.0),(960,0)]:
  a.rotation_euler[1]=v; a.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
for i,l in enumerate(hl):
 for f,v in [(1,0),(780,0),(810,.6 if i==0 else -.6),(850,-.6 if i==0 else .6),(900,.6 if i==0 else -.6),(960,0)]:
  l.rotation_euler[1]=v; l.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
# Neighbor copies the hand-signal routine, then joins the final dance.
for i,a in enumerate(na):
 for f,v in [(1,0),(450,0),(520,1.0 if i==0 else -1.0),(650,1.0 if i==0 else -1.0),(760,0),(810,1.0 if i==0 else -1.0),(850,-.9 if i==0 else .9),(900,1.0 if i==0 else -1.0),(960,0)]:
  a.rotation_euler[1]=v; a.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
for i,l in enumerate(nl):
 for f,v in [(1,0),(780,0),(810,-.55 if i==0 else .55),(850,.55 if i==0 else -.55),(900,-.55 if i==0 else .55),(960,0)]:
  l.rotation_euler[1]=v; l.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
# The townspeople stay still while the rule escalates, then join the party together.
for townie_index,(root,arms,legs) in enumerate(townies):
 for i,a in enumerate(arms):
  for f,v in [(1,0),(780,0),(810,1.0 if i==0 else -1.0),(850,-.85 if i==0 else .85),(900,1.0 if i==0 else -1.0),(960,0)]:
   a.rotation_euler[1]=v; a.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
 for i,l in enumerate(legs):
  for f,v in [(1,0),(780,0),(810,.55 if i==0 else -.55),(850,-.55 if i==0 else .55),(900,.55 if i==0 else -.55),(960,0)]:
   l.rotation_euler[1]=v; l.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
 base_x,base_y=root.location.x,root.location.y
 for f,z in [(1,0),(790,0),(820,.16),(850,0),(880,.16),(920,0),(960,.08)]:
  root.location=(base_x,base_y,z); root.keyframe_insert(data_path="location",frame=timeline_frame(f))

for f,loc in [(1,(2,-1.2,0)),(330,(2,-1.2,0)),(420,(2.5,-1.2,0)),(650,(2,-1.2,0)),(790,(2,-1.2,0)),(820,(2,-1.2,.18)),(850,(2,-1.2,0)),(880,(2,-1.2,.18)),(920,(2,-1.2,0)),(960,(2,-1.2,.1))]:
 neighbor.location=loc; neighbor.keyframe_insert(data_path="location",frame=timeline_frame(f))
# Party lights and music-note props
for x in [-3.8,3.8]:
 bpy.ops.object.light_add(type="POINT",location=(x,-1,5)); l=bpy.context.object; l.data.energy=0; l.data.color=(.2,.5,1)
 for f,p in [(1,0),(760,0),(810,220),(960,300)]: l.data.energy=p; l.data.keyframe_insert(data_path="energy",frame=timeline_frame(f))
for i in range(5):
 o=cube("Party confetti",( -3+i*1.5,-2,4+i%2),(.2,.2,.2),wave)
 for f,z in [(1,4+i%2),(790,4+i%2),(850,6+i%2),(960,4+i%2)]: o.location.z=z; o.keyframe_insert(data_path="location",frame=timeline_frame(f))
light((0,-7,10),1150,(.72,.84,1),10); light((-7,-1,5),650,(1,.42,.22),8); light((7,-2,6),800,(.35,.62,1),7)
# Broad ambient fill keeps the character colors readable in every close-up.
if s.world is None: s.world=bpy.data.worlds.new("Quietville world")
s.world.use_nodes=True
s.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.22,.28,.38,1)
s.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.65
# Fixed cameras plus timeline-marker cuts create readable shot changes every 2–4 seconds.
# The shot plan is scaled with narration so the final party payoff stays in the ending.
cameras={}
for camera_name,(location,target,lens) in CAMERA_PRESETS.items():
 bpy.ops.object.camera_add(location=location)
 cam=bpy.context.object
 cam.name="Shot Camera - "+camera_name
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
 cam.data.lens=lens
 cameras[camera_name]=cam
s.camera=cameras["establishing"]
for shot_frame,camera_name in scaled_shot_plan(TARGET_END):
 marker = s.timeline_markers.new("SHOT - " + camera_name, frame=shot_frame)
 marker.camera = cameras[camera_name]
s.view_settings.view_transform="Standard"; s.view_settings.look="Medium High Contrast"; s.view_settings.exposure=.35; s.view_settings.gamma=1.0
# Blender 5 uses layered Actions without the legacy action.fcurves API.
# Keyframes default to Bezier interpolation, so no explicit curve pass is needed.
s.frame_set(1)
def report_progress(scene):
 f=scene.frame_current
 if f == 1 or f % 24 == 0 or f == scene.frame_end:
  pct=100*f/scene.frame_end; filled=int(pct//5); bar="#"*filled+"-"*(20-filled)
  print(f"RENDER_PROGRESS [{bar}] {pct:5.1f}% frame={f}/{scene.frame_end}", flush=True)
s.render.use_persistent_data=True
s.render.filepath=out+"/frame_"
s.render.resolution_percentage=35 if RENDER_MODE=="preview" else 100
s.render.use_overwrite=True
if report_progress not in bpy.app.handlers.frame_change_post:
 bpy.app.handlers.frame_change_post.append(report_progress)
if RENDER_MODE=="preview":
 preview_dir=Path(out)/"preview"; preview_dir.mkdir(parents=True,exist_ok=True)
 sample_count=8
 # Sample story beats mid-action, not only the instant a camera cut begins.
 sample_source_frames=[1,100,245,325,410,500,830,940]
 sample_frames=[min(TARGET_END,max(1,timeline_frame(frame))) for frame in sample_source_frames]
 s.render.resolution_percentage=35
 print(f"Starting SAFE PREVIEW: {len(sample_frames)} sampled frames at 180x320 internal resolution; no video render.",flush=True)
 for index,frame in enumerate(sample_frames,1):
  s.frame_set(frame); s.render.filepath=str(preview_dir/f"preview_{index:02d}.png")
  bpy.ops.render.render(write_still=True)
  pct=100*index/len(sample_frames); filled=int(pct//5); bar="#"*filled+"-"*(20-filled)
  print(f"PREVIEW_PROGRESS [{bar}] {pct:5.1f}% sample={index}/{len(sample_frames)} source_frame={frame}",flush=True)
 print("PREVIEW_RENDER_COMPLETE",flush=True)
else:
 print(f"Starting FULL render: {s.frame_end} frames at 360x640 internal resolution for {narration_seconds:.2f}s narration.",flush=True)
 bpy.ops.render.render(animation=True)
