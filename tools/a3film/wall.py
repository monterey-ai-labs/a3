# A second camera looking back over A3 toward the wall. Surveyed in metres.
S.view_settings.exposure=-.23
r.film_transparent=False
bg.inputs[1].default_value=.068
def prop(n,loc,scale=1,angle=0):
 b.ops.import_scene.gltf(filepath=str(base/'obj'/f'{n}.gltf'))
 group=empty(n)
 for part in b.context.selected_objects:
  if part.parent==None: part.parent=group
 group.scale=(scale,)*3;group.rotation_euler.z=angle;group.location=loc
 return group
plaster=make('Milk paint',(.48,.445,.397),.82)
rough(plaster,320,.26,.002)
wall=cube((2.727,-.3,1.4),(.05,7.1,4.2),plaster)
side=cube((.58,-2.42,1.45),(4.4,.05,3.3),plaster)
oak=make('Oak',(.123,.059,.023),.36)
rough(oak,165,.10,.001)
floor=cube((.16,0,-.04),(6,6,.08),oak)
trim=make('Ivory trim',(.72,.69,.61),.46)
cube((2.689,0,.062),(.035,5.7,.124),trim,bevel=.004)
cube((2.679,0,.12),(.025,5.7,.013),trim,bevel=.002)
cube((2.676,0,2.58),(.044,5.7,.024),trim,bevel=.004)
cube((2.69,0,2.62),(.06,5.7,.07),trim,bevel=.004)
cube((.5,0,2.7),(5,6,.1),trim)
cab=prop('modern_wooden_cabinet',(2.43,-.32,0),.89,-pi/2)
cab.scale=(1.12,.91,.87)
prop('book_encyclopedia_set_01',(2.43,.67,.594),.78,-pi/2)
prop('ceramic_vase_03',(2.39,-1.40,.594),.78)
prop('potted_plant_01',(2.14,-2.04,0),1.27,.7)
sand=make('Turned leg',(.13,.074,.044),.4,.39)
linen=make('Parchment',(1.,.48,.18),.6,e=2.15)
cyl((2.39,.968,.604),.103,.02,sand)
cyl((2.39,.968,.724),.011,.26,sand)
ball((2.39,.968,.844),(.156,.156,.13),linen)
point=light((2.334,.97,.943),(2.68,.85,.88),9.5,(1.,.34,.095),.14,kind='POINT')
# Folded linen curtains in front of the window.
cloth=make('Curtains',(.105,.123,.151),.88)
rough(cloth,240,.36,.0008)
for y in [1.4,2.063]:
 verts=[];faces=[]
 for i in range(111):
  a=i/110
  for j in range(9):
   h=.035+j*.332
   verts.append((2.116+.048*sin(48*a+j*.059)+.021*sin(96*a),y+a*.666,h))
   if i and j:
    k=9*i+j;faces.append((k,k-1,k-10,k-9))
 mesh=b.data.meshes.new('drape');mesh.from_pydata(verts,[],faces);mesh.update()
 curtain=b.data.objects.new('drape',mesh);S.collection.objects.link(curtain);apply(curtain,cloth)
 for poly in mesh.polygons:poly.use_smooth=True
light((.12,1.9,1.65),(0,-.15,.91),39,(.48,.71,1.),1.75,1.93)
light((-.74,-1.61,1.43),(0,-.45,.85),16,(.96,.56,.33),1.02,1.83)
light((2.54,-.41,1.47),(.1,-.38,1.15),42,(.55,.82,.99),2.08,1.13)
# UVs correspond to an optically corrected 16:9 projection; light is additive on the wall.
corners=[(2.7005,y,z) for y,z in [(.748,2.018),(-1.358,2.018),(-1.358,.8334),(.748,.8334)]]
mesh=b.data.meshes.new('movie');mesh.from_pydata(corners,[],[(0,3,2,1)]);mesh.update()
uv=mesh.uv_layers.new()
for i,at in enumerate([(0,1),(0,0),(1,0),(1,1)]):uv.data[i].uv=at
screen=b.data.objects.new('Movie',mesh);S.collection.objects.link(screen)
projection=plaster.copy();apply(screen,projection)
tex=node(projection,'TexImage');tex.image=b.data.images.load(str(base/'surf/0001.jpg'))
tex.image.source='SEQUENCE';tex.image_user.frame_duration=140;tex.image_user.frame_start=147;tex.image_user.use_auto_refresh=True
shader=projection.node_tree.nodes['Principled BSDF']
connect(projection,tex,0,shader,'Emission Color')
shader.inputs['Emission Strength'].default_value=1.41
def wallshot(f):
 k=ease(f,136,242)
 pos=V((-1.19+k*.103,.448-k*.145,1.20+.075*k))
 tar=V((2.69,-.485+.032*k,1.26+.045*k))
 camera(pos,tar,34.4+.9*k,(pos-tar).length,7)
def wallinfo(f):
 return {'screen':[topixel(p)for p in corners]}
