# Render with Blender 5.3. Keep source models and plates in the private working directory.
import bpy as b, os, math, random,sys, time, json
from pathlib import Path
from math import pi,sin,cos,sqrt
from mathutils import Vector as V,Euler,Matrix,Quaternion
from bpy_extras.object_utils import world_to_camera_view as w2c
base=Path('.local/a3film').resolve()
os.chdir(base)
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
r=S.render
opts=os.environ
fps=24
width=int(opts.get("W",1280))
mode=opts.get('SHOT','a')
out=Path(opts.get('OUT','frames'))
out.mkdir(exist_ok=True)
S.render.engine='CYCLES'
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type="METAL";p.refresh_devices()
for d in p.devices:d.use=d.type=='METAL'
S.cycles.device='GPU'
S.cycles.samples=int(opts.get("SPP",5))
S.cycles.use_adaptive_sampling=False
S.cycles.use_denoising=True
S.cycles.denoiser='OPENIMAGEDENOISE'
S.cycles.max_bounces=3;S.cycles.diffuse_bounces=1;S.cycles.glossy_bounces=2;S.cycles.transparent_max_bounces=4
S.cycles.sample_clamp_indirect=1.8
S.cycles.blur_glossy=1.3
r.resolution_x=width;r.resolution_y=int(width*9/16);r.resolution_percentage=100
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGBA'
r.image_settings.color_depth='8'
r.image_settings.compression=10
r.use_persistent_data=True
r.film_transparent=True
r.fps=fps
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.exposure=-.15
S.world=b.data.worlds.new('Environment')
S.world.use_nodes=True
def node(t,n):return t.node_tree.nodes.new('ShaderNode'+n)
def connect(t,a,x,c,y):t.node_tree.links.new(a.outputs[x],c.inputs[y])
def make(name,color,rough=.4,metal=.0,e=0):
 m=b.data.materials.new(name);m.use_nodes=True
 sh=m.node_tree.nodes['Principled BSDF'];sh.inputs['Base Color'].default_value=(*color,1)
 sh.inputs['Metallic'].default_value=metal;sh.inputs['Roughness'].default_value=rough
 if e:
  sh.inputs['Emission Color'].default_value=(*color,1)
  sh.inputs['Emission Strength'].default_value=e
 return m
def rough(m,scale,amount=.14,dist=.0002):
 tex=node(m,'TexNoise');tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=3.0
 uv=node(m,'TexCoord');connect(m,uv,'Object',tex,'Vector')
 bump=node(m,'Bump');bump.inputs['Strength'].default_value=amount;bump.inputs['Distance'].default_value=dist
 connect(m,tex,'Fac',bump,'Height');connect(m,bump,'Normal',m.node_tree.nodes['Principled BSDF'],'Normal')
def empty(n):
 o=b.data.objects.new(n,None);S.collection.objects.link(o);return o
def apply(o,m=None,parent=None):
 if m:o.data.materials.append(m)
 if parent:o.parent=parent
 return o
def cube(pos,dim,m=None,parent=None,bevel=0):
 b.ops.mesh.primitive_cube_add(size=1,location=pos)
 o=b.context.object;o.dimensions=dim
 if bevel:
  b.ops.object.transform_apply(location=False,rotation=False,scale=True)
  mod=o.modifiers.new('radius','BEVEL');mod.width=bevel;mod.segments=3
 return apply(o,m,parent)
def cyl(pos,r,h,m=None,parent=None,n=64,bevel=.00025):
 b.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=pos)
 o=b.context.object
 if bevel:
  mod=o.modifiers.new('rolled edge','BEVEL');mod.width=bevel;mod.segments=3
 for v in o.data.polygons:v.use_smooth=len(v.vertices)<5
 return apply(o,m,parent)
def ball(pos,dim,m=None,parent=None):
 b.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1,location=pos)
 o=b.context.object;o.scale=dim
 for v in o.data.polygons:v.use_smooth=True
 return apply(o,m,parent)
def aim(o,t):
 o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(pos,target,energy,color,w,h=None,kind='AREA'):
 l=b.data.lights.new('practical',kind);l.energy=energy;l.color=color
 if kind=='AREA':
  l.shape='RECTANGLE';l.size=w;l.size_y=h or w
 else:l.shadow_soft_size=w
 o=b.data.objects.new('light',l);S.collection.objects.link(o)
 o.location=pos;aim(o,target);return o
def ease(t,a=0,c=1):
 t=max(0,min(1,(t-a)/(c-a)));return t*t*t*(10+t*(6*t-15))
def mix(a,c,t):return a+(c-a)*t
tone=(.94,.97,1.)
world=S.world
t=node(world,'TexEnvironment');t.image=b.data.images.load(str(base/'room.hdr'))
bg=node(world,'Background');connect(world,t,0,bg,0);bg.inputs[1].default_value=.125
connect(world,bg,0,node(world,'OutputWorld'),0)
b.ops.object.camera_add()
cam=b.context.object
S.camera=cam
cam.data.clip_start=.025
cam.data.lens=43
cam.data.sensor_width=36
cam.data.dof.use_dof=False
def camera(pos,target,lens,dof=0,ap=4):
 cam.location=pos;aim(cam,target);cam.data.lens=lens
 cam.data.dof.use_dof=dof>0
 if dof:cam.data.dof.focus_distance=dof;cam.data.dof.aperture_fstop=ap
b.ops.import_scene.gltf(filepath=str(base/'open-a3.glb'))
obj=b.data.objects
robot=obj['A3']
def setq(o,q):o.rotation_mode='QUATERNION';o.rotation_quaternion=q
robotQ=robot.matrix_local.to_quaternion()
axis=Quaternion((1,0,0),pi/2)
def joint(name,value):
 x=obj[name+'_joint']
 ax='X' if 'roll' in name else 'Z' if 'yaw' in name else 'Y'
 setq(x,Quaternion(axis @ V([float(a==ax)for a in 'XYZ']),value))
def arm(side,sp,ep,sr=pi/2,fy=0,wp=0,g=.31,by=0):
 sign=1 if side=='left' else -1
 for k,a in zip(['shoulder_pitch','shoulder_roll','bicep_yaw','elbow_pitch','forearm_yaw','wrist_pitch','gripper','gripper_idler'],[sp,sr*sign,by*sign,ep,fy*sign,wp,g,-g]):
  joint(side+'_'+k,a)
for m in list(b.data.materials):
 if m.name in ['pearl','porcelain','ink','ash','alloy']:
  rough(m,2700,.11,.00009)
 if m.name=='glass':
  sh=m.node_tree.nodes['Principled BSDF']; sh.inputs['Coat Weight'].default_value=.72; sh.inputs['Coat Roughness'].default_value=.10
headQ=obj['head_joint'].matrix_local.to_quaternion()
eyes={name:obj[name].scale.copy() for name in ['Eye.L','Eye.R']}
lens=make('DLP light',(.38,.74,1.),.1,e=.0)
lensBs=lens.node_tree.nodes['Principled BSDF'];lensBs.inputs['Emission Color'].default_value=(.51,.83,1.,1.)
lensBs.inputs['Base Color'].default_value=(.018,.038,.065,1)
bulb=ball((.1016,-.028,0),(.0008,.0088,.0088),lens,obj['torso_shell_link'])
target=(0,-.215,.78)
if mode in 'ab':
 light((-.53,1.35,1.96),target,70,(.51,.75,1.),1.55,2.35)
 light((1.8,.51,1.05),target,14,(.59,.73,.9),1.2,.79)
 light((-.98,-1.,1.72),target,19,(1.,.57,.29),.38,.88)
 light((.22,-1.75,1.8),target,6,(1.,.76,.56),.49,1.7)
 bounce=cube((0,0,-.03),(8,8,.055),make('rug',(.035,.039,.045)));bounce.visible_camera=False
def topixel(pos):
 v=w2c(S,cam,V(pos));return [round(v.x,6),round(1.-v.y,6)]
def pose(f):
 u=ease(f,1,41)
 settle=ease(f,19,49)
 release=ease(f,48,56)
 away=ease(f,57,76)
 fold=ease(f,63,98)
 turn=ease(f,70,116)
 # Put the soda down, widen fingers, back the wrist away, then turn.
 a=.72+.25*settle-.55*away-.24*fold
 lift=.337-.256*settle+.077*away+.143*ease(f,66,112)+.178*ease(f,110,133)+.006*sin(.32*f)*sin(pi*turn)
 theta=-pi/2+pi/2*turn
 x=0+.112*ease(f,79,121)
 y=-.193+.365*(1-u)-.112*ease(f,63,99)
 robot.location=(x,y,0)
 setq(robot,Quaternion((0,0,1),theta)@robotQ)
 obj['lift_extension_joint'].location.y=-lift;obj['lift_middle_joint'].location.y=-lift*.5
 arm('left',a,pi/2-a+.12*fold,pi/2-.12*fold,pi/2-.99*fold,.39*fold,.253+.357*release-.39*fold)
 arm('right',.04+.058*turn,.62-.24*settle+.46*ease(f,90,114),1.48,.61,.34,.21)
 for side,d in [('left',1),('right',-1)]:
  joint(side+'_wheel',(.41*u+.27*turn-d*.15*theta)/.0762)
 setq(obj['head_joint'],headQ@axis@Euler((.025*sin(f*.13),.27*settle-.31*away-.05*turn,-.15+.26*turn+.15*sin(f*.10)*sin(turn*pi)),'XYZ').to_quaternion()@axis.inverted())
 for n,v in eyes.items():
  k=min(1,min(abs(f-t)for t in [28,85,123])/2.8)
  obj[n].scale=(v.x,v.y*max(k,.1),v.z)
 amp=ease(f,122,132)*(1-.32*ease(f,132,144))
 lensBs.inputs['Emission Strength'].default_value=76*amp
 return amp
if mode=='a':
 can=empty('Citrus')
 orange=make('Sunset',(.91,.113,.014),.245,.42)
 rough(orange,2800,.16,.00008)
 metal=make('Aluminium',(.56,.62,.69),.24,.82)
 rim=make('Recess',(.19,.23,.26),.32,.70)
 cream=make('Print',(1.,.82,.42),.29,.19)
 cyl((0,0,0),.033,.105,orange,can,96,.0035)
 for z in [-1,1]:
  cyl((0,0,.051*z),.0305,.012,orange,can,96,.004)
  cyl((0,0,.057*z),.0283,.0025,metal,can,96,.0008)
  cyl((0,0,.059*z),.027,.0023,metal,can,96,.0007)
  cyl((0,0,.0602*z),.025,.00015,rim,can,96)
  cyl((0,0,.06045*z),.024,.00016,metal,can)
  cyl((0,0,.042*z),.03312,.00125,cream,can,96)
 ball((.01,0,.0606),(.008,.008,.00066),rim,can)
 cube((-.005,0,.0614),(.023,.011,.0012),metal,can,.0003)
 ball((-.011,0,.062),(.004,.003,.0002),rim,can)
 for h,a in enumerate('SOL'):
  b.ops.object.text_add();text=b.context.object;text.data.body=a;text.data.align_x='CENTER';text.data.align_y='CENTER';text.data.size=.022
  text.data.offset=.00068;text.rotation_euler=(pi/2,0,pi/2);text.location=(.03325,0,(1-h)*.019);apply(text,cream,can)
 def tcp():
  return obj['left_gripper_tcp_link'].matrix_world.translation
 pose(49);b.context.view_layer.update();drop=tcp().copy()
 print('DROP',list(drop),flush=True)
 camera((2.66,0,.568),(0,0,.568),43)
elif mode=='b':
 pass
else:
 exec(compile((base/'../../tools/a3film/wall.py').read_text(),'wall.py','exec'))
def frame(f):
 S.frame_set(f)
 amp=pose(f)
 b.context.view_layer.update()
 if mode=='a':
  can.location=drop if f>=49 else tcp()
 if mode=='b':
  k=ease(f,107,151)
  pos=V((1.04-.12*k,-.075-.17*k,1.051-.007*k))
  tar=V((.09,-.302,.904+.186*ease(f,110,133)-.083*k+.055*ease(f,116,147)))
  camera(pos,tar,43,(tar-pos).length-.064,5.6)
 if mode=='c':wallshot(f)
 b.context.view_layer.update()
 info={'lens':topixel(bulb.matrix_world.translation),'amp':amp}
 if mode=='a':
  info['can']=topixel(can.location+V((0,0,-.062)))
  info['base']=topixel(robot.location+V((0,0,.01)))
  info['contacts']=[topixel((robot.matrix_world @ V((d,0,z)))+V((0,0,.002))) for d,z in [(0,-.152),(0,.152),(-.30,-.086),(-.30,.086)]]
 if mode=='c':info.update(wallinfo(f))
 (out/f'{f:04}.json').write_text(json.dumps(info))
 r.filepath=str(out/f'{f:04}.png')
 ts=time.time()
 b.ops.render.render(write_still=True)
 print('FRAME',mode,f,round(time.time()-ts,3),info,flush=True)
for chunk in opts.get('FRAMES','49').split(','):
 if '-'in chunk:
  a,c=map(int,chunk.split('-'))
  for f in range(a,c+1):frame(f)
 else:frame(int(chunk))
