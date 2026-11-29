import bpy,sys,math
from mathutils import Vector
out=sys.argv[sys.argv.index("--")+1]
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
s=bpy.context.scene;s.render.engine="BLENDER_EEVEE_NEXT";s.eevee.taa_render_samples=12;s.render.resolution_x=720;s.render.resolution_y=1280;s.render.fps=24;s.frame_start=1;s.frame_end=1200;s.render.image_settings.file_format="PNG";s.render.filepath=out+"/frame_"
def mat(n,c):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);return m
grass=mat("Grass",(.1,.3,.14));road=mat("Road",(.07,.09,.14));skin=mat("Skin",(.8,.54,.35));red=mat("Red",(.8,.04,.08));blue=mat("Blue",(.05,.2,.8));black=mat("Black",(.01,.02,.03));gold=mat("Gold",(.95,.58,.03));teal=mat("Market",(.05,.38,.32));green=mat("Money",(.05,.6,.2))
def cube(n,l,d,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=l);o=bpy.context.object;o.name=n;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);b=o.modifiers.new("Soft edges","BEVEL");b.width=.035;b.segments=2;o.modifiers.new("Normals","WEIGHTED_NORMAL");return o
def text(t,l,size,m):
 c=bpy.data.curves.new("Sign","FONT");c.body=t;c.size=size;o=bpy.data.objects.new(t,c);s.collection.objects.link(o);o.location=l;o.rotation_euler=(math.pi/2,0,0);o.data.materials.append(m)
cube("Town",(0,0,-.4),(40,40,.6),grass);cube("Road",(0,-1,0),(40,5,.15),road);cube("Market",(0,4,1.7),(8,3,3.8),teal);cube("Sign",(0,2.4,3.2),(6,.15,.7),gold);text("TOWN MARKET",(-2.2,2.3,3.08),.45,black)
for x in [-12,-8,8,12]:cube("Buildings",(x,6,2.5),(4,4,5),teal)
for x in [-2,-.7,.7,2]:cube("Produce",(x,1.8,.6),(.8,.7,.9),gold)
cube("Price board",(4.8,1.6,2.3),(2.8,.2,2.8),black);oldp=text("BREAD $2",(3.8,1.48,2.7),.3,gold);newp=text("BREAD $8",(3.8,1.46,2.7),.3,red)\noldm=text("MILK $3",(3.8,1.48,2.1),.3,gold);newm=text("MILK $12",(3.8,1.46,2.1),.3,red)\nfor ob,visible in [(oldp,True),(oldm,True),(newp,False),(newm,False)]:\n ob.scale=(1,1,1) if visible else (0,0,0);ob.keyframe_insert(data_path="scale",frame=1)\n ob.scale=(0,0,0) if visible else (1,1,1);ob.keyframe_insert(data_path="scale",frame=180)
def person(n,x,y,shirt):
 r=bpy.data.objects.new(n,None);s.collection.objects.link(r);r.location=(x,y,0);arms=[]
 def part(name,loc,d,m):
  o=cube(n+name,(0,0,0),d,m);o.parent=r;o.location=loc;return o
 part("body",(0,0,1.5),(.95,.5,1.05),shirt);part("head",(0,0,2.35),(.82,.7,.82),skin);part("hair",(0,0,2.78),(.86,.72,.18),black)
 for ex in [-.18,.18]:part("eye",(ex,-.37,2.42),(.1,.04,.1),black)
 for side in [-1,1]:
  p=bpy.data.objects.new(n+" arm",None);s.collection.objects.link(p);p.parent=r;p.location=(side*.62,0,1.85);a=cube(n+" arm mesh",(0,0,0),(.28,.32,.9),shirt);a.parent=p;a.location=(0,0,-.42);arms.append(p)
  lp=bpy.data.objects.new(n+" leg",None);s.collection.objects.link(lp);lp.parent=r;lp.location=(side*.23,0,1);l=cube(n+" leg mesh",(0,0,0),(.32,.38,.9),black);l.parent=lp;l.location=(0,0,-.43)
 return r,arms
h,ha=person("Milo",-.9,-2.3,red);f,fa=person("Nova",1.1,-2.1,blue)
for i in range(8):
 b=cube("Floating cash",(-5+i*1.4,-1.3,4.5),(.7,.12,.4),green)
 for fr,z in [(1,4.3),(180,5.4),(360,4.3),(540,5.4),(1200,4.3)]:b.location.z=z;b.keyframe_insert(data_path="location",frame=fr)
for fr,loc in [(1,(-.9,-2.3,0)),(100,(-.9,-2.3,.2)),(180,(-.9,-2.3,0)),(320,(-1.5,-2.3,0)),(520,(-1.5,-2.3,0)),(1200,(-.9,-2.3,0))]:h.location=loc;h.keyframe_insert(data_path="location",frame=fr)
for i,a in enumerate(ha):
 for fr,v in [(1,0),(40,1 if i else -1),(110,0),(210,1.2),(330,0),(530,.8),(1200,0)]:a.rotation_euler[1]=v;a.keyframe_insert(data_path="rotation_euler",frame=fr)
for fr,loc in [(1,(1.1,-2.1,0)),(250,(1.1,-2.1,0)),(350,(1.6,-2.1,0)),(600,(1.1,-2.1,0)),(1200,(1.1,-2.1,0))]:f.location=loc;f.keyframe_insert(data_path="location",frame=fr)
bpy.ops.object.light_add(type="AREA",location=(1,-7,10));bpy.context.object.data.energy=1800;bpy.context.object.data.size=9
bpy.ops.object.light_add(type="AREA",location=(-7,-1,5));bpy.context.object.data.energy=900;bpy.context.object.data.color=(1,.2,.12)
bpy.ops.object.camera_add(location=(0,-15,6.2));cam=bpy.context.object;cam.rotation_euler=(Vector((0,1,2.2))-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.lens=48;s.camera=cam
for fr,ln in [(1,44),(180,52),(360,46),(540,54),(1200,48)]:cam.data.lens=ln;cam.data.keyframe_insert(data_path="lens",frame=fr)
s.view_settings.view_transform="Standard";s.view_settings.look="AgX - Medium High Contrast";s.frame_set(1);bpy.ops.render.render(animation=True)
