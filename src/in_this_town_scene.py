import bpy, math, sys, os
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.timeline import scale_frame
from src.shot_plan import CAMERA_PRESETS, scaled_shot_plan
# Tight close-ups keep the town sign out of the top edge of the vertical frame.
CAMERA_PRESETS["hero_close"] = ((-.7,-8.2,3.35),(-.7,-2.2,2.05),48)
CAMERA_PRESETS["neighbor_close"] = ((2.0,-8.0,3.25),(2.0,-1.2,2.05),48)
CAMERA_PRESETS["door_detail"] = ((-6.6,-9.0,4.0),(-3.0,-1.0,1.45),38)
CAMERA_PRESETS["meter_detail"] = ((7.0,-7.5,3.7),(7.0,1.5,2.35),42)
CAMERA_PRESETS["party_close"] = ((0.0,-9.0,4.2),(0.0,-1.8,2.0),46)
CAMERA_PRESETS["party_wide"] = ((0.0,-21.0,8.6),(0.0,0.0,2.25),40)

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
s.render.resolution_x=720; s.render.resolution_y=1280; s.render.resolution_percentage=55 if RENDER_MODE=="preview" else 100
s.render.threads_mode="FIXED"; s.render.threads=2
if hasattr(s, "eevee") and hasattr(s.eevee, "taa_render_samples"): s.eevee.taa_render_samples=16 if RENDER_MODE=="preview" else 64
s.render.fps=24; s.frame_start=int(os.getenv("FRAME_START","1")); s.frame_end=int(os.getenv("FRAME_END",str(TARGET_END)))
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
cube("Town ground",(0,1,-.4),(60,60,.6),grass)
sky=mat("Clear blue sky",(.12,.43,.82),emission=.08)
cube("Sky backdrop",(0,17,11),(70,.25,24),sky,0)
cloud=mat("Soft white clouds",(.92,.96,1.0))
for cx,cz,scale in [(-16,9,1.7),(-10,11,1.2),(10,10,1.5),(16,12,1.1),(2,13,1.0)]:
 for dx,dz,r in [(-.8,0,.8),(0,.25,1.0),(.8,0,.75)]:
  bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=r*scale,location=(cx+dx*scale,16.7,cz+dz*scale))
  bpy.context.object.name="Low poly sky cloud"; bpy.context.object.data.materials.append(cloud)
sidewalk=mat("Warm concrete",(.58,.57,.53)); asphalt=mat("Asphalt",(.075,.09,.12)); glass=mat("Blue glass",(.08,.36,.58),metal=.18); trim=mat("Cream trim",(.92,.82,.62)); roof=mat("Roof terracotta",(.52,.12,.075)); foliage=mat("Leaf green",(.08,.34,.12)); trunk=mat("Tree bark",(.22,.095,.045))
cube("Main street",(0,-1.8,-.03),(50,7,.16),asphalt)
cube("Front sidewalk",(0,2.15,.02),(50,1.2,.22),sidewalk)
for x in range(-22,23,4): cube("Road center dash",(x,-1.8,.065),(1.8,.12,.025),gold,.01)
for idx,x in enumerate([-12,-7,7,12]):
 facade=[brick,teal,mat("Lavender facade",(.38,.24,.53)),mat("Coral facade",(.68,.25,.16))][idx]
 cube("Town shop "+str(idx),(x,7,2.7),(4.7,5,5.4),facade)
 cube("Shop roof "+str(idx),(x,7,5.48),(5.0,5.25,.28),roof,.06)
 for z in [1.45,3.55]:
  for xx in [x-1.25,x+1.25]:
   cube("Window frame",(xx,4.43,z),(1.05,.12,1.12),trim,.025)
   cube("Shop window",(xx,4.35,z),(.82,.06,.88),glass,.02)
 cube("Shop door",(x,4.35,1.2),(.85,.12,2.2),trim,.025)
 cube("Door glass",(x,4.27,1.55),(.58,.045,1.0),glass,.01)
 cube("Shop awning",(x,4.05,2.55),(4.3,.8,.16),[red,blue,gold,teal][idx],.035)
 for aw in range(5): cube("Awning stripe",(x-1.7+aw*.85,3.63,2.55),(.42,.025,.17),white,.01)
cube("Town hall",(0,7,2.8),(6,5.4,5.6),teal)
cube("Town hall roof",(0,7,5.72),(6.35,5.7,.3),trim,.06)
cube("Town sign",(0,4.22,4.55),(4.8,.18,.82),trim,.08)
txt("QUIETVILLE",(-1.75,4.1,4.37),.48,black)
for x in [-1.65,1.65]:
 cube("Town hall window frame",(x,4.2,2.9),(1.25,.13,1.4),trim,.035)
 cube("Town hall window glass",(x,4.1,2.9),(1.0,.06,1.12),glass,.02)
cube("Town hall entrance",(0,4.16,1.35),(1.25,.16,2.5),roof,.035)
for x,y in [(-9,1.8),(-5,2.0),(5,2.0),(9,1.8)]:
 bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=.22,depth=1.7,location=(x,y,.9)); bpy.context.object.name="Tree trunk"; bpy.context.object.data.materials.append(trunk)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=1.15,location=(x,y,2.15)); bpy.context.object.name="Low-poly tree canopy"; bpy.context.object.data.materials.append(foliage)
for x in [-8,8]:
 cube("Street lamp post",(x,1.7,2.2),(.12,.12,4.4),black,.025)
 cube("Street lamp head",(x,1.7,4.45),(.48,.48,.18),gold,.04)
 cube("Street lamp glow",(x,1.43,4.43),(.3,.04,.09),white,.02)
for x in [-3.8,3.8]:
 cube("Town bench seat",(x,1.65,.62),(1.8,.48,.16),roof,.04)
 cube("Town bench back",(x,1.88,1.05),(1.8,.14,.8),roof,.04)
# Character rigs built from simple block meshes and pivoted limbs
def character(name,x,y,top):
 root=bpy.data.objects.new(name+" root",None); s.collection.objects.link(root); root.location=(x,y,0); arms=[]; legs=[]
 def part(label,loc,dim,ma,bev=.025):
  o=cube(name+" "+label,(0,0,0),dim,ma,bev); o.parent=root; o.location=loc; return o
 pants=mat(name+" navy trousers",(.045,.075,.16)); shoes=mat(name+" shoes",(.025,.03,.045))
 part("torso",(0,0,1.62),(1.02,.54,1.08),top,.055)
 part("shirt collar",(0,-.285,2.08),(.34,.035,.16),trim,.015)
 part("shirt pocket",(.27,-.29,1.72),(.22,.035,.22),trim,.015)
 part("head",(0,-.015,2.55),(.9,.78,.9),skin,.07)
 part("hair cap",(0,.015,2.99),(.94,.79,.2),black,.05)
 part("hair fringe",(-.25,-.405,2.82),(.34,.055,.32),black,.035)
 part("hair side",(.39,-.05,2.72),(.13,.68,.4),black,.025)
 for ex in [-.205,.205]:
  part("eye white",(ex,-.414,2.62),(.19,.055,.22),white,.045)
  part("eye pupil",(ex+.015,-.451,2.61),(.075,.035,.105),black,.025)
  part("eyebrow",(ex,-.425,2.79),(.23,.045,.055),black,.018)
 part("smile",(0,-.418,2.34),(.25,.045,.065),black,.02)
 for side in [-1,1]:
  p=bpy.data.objects.new(name+" arm pivot",None); s.collection.objects.link(p); p.parent=root; p.location=(side*.64,0,2.0)
  a=cube(name+" block arm",(0,0,0),(.34,.42,.94),top,.045); a.parent=p; a.location=(0,0,-.43); arms.append(p)
  hand=cube(name+" hand",(0,0,0),(.34,.38,.28),skin,.045); hand.parent=p; hand.location=(0,-.005,-.92)
  lp=bpy.data.objects.new(name+" leg pivot",None); s.collection.objects.link(lp); lp.parent=root; lp.location=(side*.25,0,1.08)
  l=cube(name+" block leg",(0,0,0),(.39,.44,.92),pants,.035); l.parent=lp; l.location=(0,0,-.43); legs.append(lp)
  foot=cube(name+" shoe",(0,0,0),(.43,.58,.22),shoes,.045); foot.parent=lp; foot.location=(0,-.09,-.91)
 return root,arms,legs
hero,ha,hl=character("YOU",-.7,-2.2,shirt)
neighbor,na,nl=character("Neighbor",2.0,-1.2,blue)
# A few recurring townspeople make the final "entire town" payoff believable.
townies=[
 character("Townie Coral",-4.2,-.7,teal),
 character("Townie Red",4.1,-.5,red),
 character("Townie Blue",5.6,1.0,blue),
 character("Townie Green",-6.4,-.1,foliage),
 character("Townie Gold",6.6,-.1,gold),
 character("Townie Purple",-2.9,1.5,mat("Purple jacket",(.38,.12,.7))),
 character("Townie Pink",3.0,1.5,mat("Pink jacket",(.85,.16,.42))),
]
# Loudness meter: each everyday sound makes the wave larger
cube("Sound meter housing",(7.2,1.7,2.4),(2.35,.3,3.45),black)
cube("Sound meter bright face",(7.2,1.49,2.4),(2.12,.08,3.2),meter_bg,.06)
txt("VOLUME",(6.5,1.42,3.72),.28,meter_text)
for i,label in enumerate(["1x","2x","4x","8x"]):
 z=3.18-i*.62
 txt(label,(6.43,1.405,z),.3,meter_text)
 cube("Meter level "+label,(7.4,1.405,z+.1),(0.72,.055,.16),[meter_low,meter_mid,meter_mid,meter_high][i],.025)
cube("Meter needle",(7.25,1.36,1.03),(.95,.055,.09),gold,.025)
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
for f,ang in [(1,0),(210,0),(245,-1.15),(300,-1.15),(330,0),(960,0)]:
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
  for f,v in [(1,0),(780,0),(810,1.35 if i==0 else -1.35),(850,1.35 if i==0 else -1.35),(870,-1.35 if i==0 else 1.35),(890,-1.35 if i==0 else 1.35),(910,1.35 if i==0 else -1.35),(930,1.35 if i==0 else -1.35),(960,0)]:
   a.rotation_euler[1]=v; a.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
 for i,l in enumerate(legs):
  for f,v in [(1,0),(780,0),(810,.75 if i==0 else -.75),(850,.75 if i==0 else -.75),(870,-.75 if i==0 else .75),(890,-.75 if i==0 else .75),(910,.75 if i==0 else -.75),(930,.75 if i==0 else -.75),(960,0)]:
   l.rotation_euler[1]=v; l.keyframe_insert(data_path="rotation_euler",frame=timeline_frame(f))
 base_x,base_y=root.location.x,root.location.y
 for f,z in [(1,0),(790,0),(820,.22),(850,.22),(870,0),(890,.22),(910,.22),(930,0),(960,.08)]:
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
 sample_source_frames=[1,100,245,325,410,500,850,940]
 sample_frames=[min(TARGET_END,max(1,timeline_frame(frame))) for frame in sample_source_frames]
 s.render.resolution_percentage=55
 print(f"Starting SAFE PREVIEW: {len(sample_frames)} sampled frames at 396x704 internal resolution; no video render.",flush=True)
 shot_plan=scaled_shot_plan(TARGET_END)
 for index,frame in enumerate(sample_frames,1):
  active_camera=shot_plan[0][1]
  for cut_frame,camera_name in shot_plan:
   if cut_frame<=frame: active_camera=camera_name
   else: break
  s.camera=cameras[active_camera]
  s.frame_set(frame); s.render.filepath=str(preview_dir/f"preview_{index:02d}.png")
  bpy.ops.render.render(write_still=True)
  pct=100*index/len(sample_frames); filled=int(pct//5); bar="#"*filled+"-"*(20-filled)
  print(f"PREVIEW_PROGRESS [{bar}] {pct:5.1f}% sample={index}/{len(sample_frames)} source_frame={frame}",flush=True)
 print("PREVIEW_RENDER_COMPLETE",flush=True)
elif RENDER_MODE=="repair":
 missing=[int(value) for value in os.getenv("FRAME_LIST","").split(",") if value.strip()]
 if not missing: raise RuntimeError("RENDER_MODE=repair requires FRAME_LIST.")
 for index,frame in enumerate(missing,1):
  if frame < s.frame_start or frame > s.frame_end: raise RuntimeError(f"Repair frame {frame} is outside configured range.")
  s.frame_set(frame)
  s.render.filepath=str(Path(out)/f"frame_{frame:04d}.png")
  bpy.ops.render.render(write_still=True)
  print(f"REPAIR_PROGRESS {index}/{len(missing)} rendered frame {frame}",flush=True)
else:
 print(f"Starting {RENDER_MODE.upper()} render: frames {s.frame_start}-{s.frame_end} at 720x1280 for {narration_seconds:.2f}s narration.",flush=True)
 bpy.ops.render.render(animation=True)
