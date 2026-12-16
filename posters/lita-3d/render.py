import bpy, bmesh, numpy as np, cv2, json, math, sys
SC='/tmp/claude-0/s/893935002726/scratchpad/'
exec(open(SC+'v6/scene.py').read().split("K=")[0])   # camera constants + proj/ground_at
placed=json.load(open(SC+'v6/placed2.json'))
SAMPLES=int(sys.argv[1]) if len(sys.argv)>1 else 64
ONLY_A=len(sys.argv)>2 and sys.argv[2]=='A'
FILL=float(sys.argv[3]) if len(sys.argv)>3 else 120
import mathutils
rng=np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
MODELS={'MIC-780_V':SC+'mic3d/micV.obj','AIR_L':SC+'air3d/air.obj','UNO_HD':SC+'uno3d/uno.obj'}
PREROT={'UNO_HD':True}
DECAL={'AIR_L':('air_front.png',(-10,180),(-5.8,45.8)),'MIC-780_V':('mic_front.png',(-78.3,0.0),(5.2,200.2)),'UNO_HD':('uno_front.png',(-112,112),(-45.5,8.3))}
KM=2.0
base_place={p['name']:p for p in json.load(open(SC+'v6/placed.json'))}
models=[]
for name,path in MODELS.items():
    before=set(sc.objects)
    bpy.ops.wm.obj_import(filepath=path, forward_axis='NEGATIVE_Z', up_axis='Y')
    new=[o for o in sc.objects if o not in before]
    bpy.ops.object.select_all(action='DESELECT')
    for o in new: o.select_set(True)
    bpy.context.view_layer.objects.active=new[0]; bpy.ops.object.join(); o=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    n=len(o.data.vertices); co=np.zeros(n*3,np.float32); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    if PREROT.get(name): co=np.stack([co[:,0],-co[:,2],co[:,1]],1)
    # front panel plane (mm): most common y among the front-most vertices
    y0=co[:,1].min(); fy=co[co[:,1]<y0+8,1]; hist,edges=np.histogram(fy,bins=np.arange(y0,y0+8.25,0.25))
    panel_y=edges[np.argmax(hist)]
    img,(dx0,dx1),(dz0,dz1)=DECAL[name]
    dq=np.array([[dx0,panel_y-0.3,dz0],[dx1,panel_y-0.3,dz0],[dx1,panel_y-0.3,dz1],[dx0,panel_y-0.3,dz1]],np.float32)
    co=co*0.001*KM; dq=dq*0.001*KM
    mn=co.min(0); mx=co.max(0); c=np.array([(mn[0]+mx[0])/2,(mn[1]+mx[1])/2,mn[2]])
    co-=c; dq-=c
    bp=base_place[name]; th=bp['th']; cs,sn=math.cos(th),math.sin(th)
    rot=lambda P: np.stack([P[:,0]*cs-P[:,1]*sn+bp['X'],P[:,0]*sn+P[:,1]*cs+bp['Y'],P[:,2]],1)
    co=rot(co); dq=rot(dq)
    me_d=bpy.data.meshes.new('decal'); me_d.from_pydata(dq.tolist(),[],[[0,1,2,3]]); me_d.update()
    uvl=me_d.uv_layers.new(); 
    for li,uv in zip(range(4),[(0,0),(1,0),(1,1),(0,1)]): uvl.data[li].uv=uv
    od=bpy.data.objects.new('decal_'+name,me_d); sc.collection.objects.link(od)
    md=bpy.data.materials.new('decal'); md.use_nodes=True; Nd=md.node_tree.nodes
    tx=Nd.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(SC+'decal/'+img); tx.interpolation='Cubic'
    bd=Nd['Principled BSDF']; bd.inputs['Roughness'].default_value=0.5
    md.node_tree.links.new(tx.outputs['Color'],bd.inputs['Base Color']); od.data.materials.append(md)
    print('decal',name,'panel_y %.1f'%panel_y)
    o.data.vertices.foreach_set('co',co.reshape(-1)); o.data.update()
    o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons))
    low=co[co[:,2]<0.004*KM][:,:2]
    hull=cv2.convexHull(low.astype(np.float32)).reshape(-1,2)
    models.append(dict(name=name,obj=o,hull=hull,H=float(co[:,2].max()),decal=od))
    print('model',name,'H %.3f'%co[:,2].max(),'footprint pts',len(hull))
# ---------------- stone path (world) ----------------
ptsY=np.array([6.92,4.65,2.69]); ptsX=np.array([-0.757,-0.06,-0.118])
cf=np.polyfit(ptsY,ptsX,2)
pathX=lambda Y: np.polyval(cf,Y)
stones=[]; Y=7.05; i=0
while Y>2.05:
    w=0.40+0.22*(1-(Y-2)/5.0)+rng.uniform(-0.04,0.05); d=w*rng.uniform(0.55,0.68)
    stones.append(dict(X=float(pathX(Y)+rng.uniform(-0.05,0.05)),Y=float(Y),a=w/2,b=d/2,rot=float(rng.uniform(-0.25,0.25)),seed=i))
    Y-=d+0.10+rng.uniform(0.0,0.05); i+=1
def stone_outline(s,n=48):
    r=np.random.default_rng(100+s['seed']); ph=np.linspace(0,2*np.pi,n,endpoint=False)
    rad=1+sum(r.uniform(-0.07,0.07)*np.cos(k*ph+r.uniform(0,6.28)) for k in range(2,6))
    x=s['a']*rad*np.cos(ph); y=s['b']*rad*np.sin(ph)
    c,sn=math.cos(s['rot']),math.sin(s['rot'])
    return np.stack([s['X']+c*x-sn*y, s['Y']+sn*x+c*y],1), ph, rad
# ---------------- height field on a world grid (1 cm) ----------------
X0,X1,Y0,Y1=-3.6,3.6,1.6,9.6; R=0.01
GW,GH=int((X1-X0)/R),int((Y1-Y0)/R)
def fbm(sig,seed):
    n=cv2.GaussianBlur(np.random.default_rng(seed).normal(0,1,(GH,GW)).astype(np.float32),(0,0),sig)
    return n/(n.std()+1e-9)
z=0.012*fbm(28,1)+0.006*fbm(9,2)+0.0028*fbm(3,3)+0.0012*fbm(1.2,9)
# gentle wind ripples
gy,gx=np.mgrid[0:GH,0:GW].astype(np.float32)
warp=fbm(60,4)*14+fbm(20,5)*4
rp=np.sin((gy+warp)/4.2+0.6*np.sin(gx/37.0))
z+=0.0055*(np.abs(rp)**0.6*np.sign(rp))*np.clip(fbm(70,6)*0.7+0.55,0,1)
def raster(polys):
    m=np.zeros((GH,GW),np.uint8)
    for P in polys:
        q=np.stack([(P[:,0]-X0)/R,(P[:,1]-Y0)/R],1).astype(np.int32); cv2.fillPoly(m,[q],1)
    return m
# stones: snow dips under the stone, raised lip around it

# products: snow piled against each box
n8=np.clip(fbm(7,8)*0.5+0.5,0,1)
for p in [q for q in placed if q['name'] not in MODELS]:
    P=np.array(p['foot'])
    m=raster([P]); d=cv2.distanceTransform((1-m).astype(np.uint8),cv2.DIST_L2,5)*R
    hd=p['drift']
    pile=np.where(m>0,hd,hd*np.exp(-(d/0.06)**1.15)*(0.7+0.6*n8))
    pile=cv2.GaussianBlur(pile.astype(np.float32),(0,0),1.6)
    z=np.maximum(z,z*0.5+pile)
for mdl in models:
    m=raster([mdl['hull']]); d=cv2.distanceTransform((1-m).astype(np.uint8),cv2.DIST_L2,5)*R
    hd=min(0.04,0.25*mdl['H'])
    pile=np.where(m>0,hd,hd*np.exp(-(d/0.06)**1.15)*(0.7+0.6*n8))
    pile=cv2.GaussianBlur(pile.astype(np.float32),(0,0),1.6)
    z=np.maximum(z,z*0.5+pile)
np.save(SC+'v6/z.npy',z[::4,::4])
# ---------------- ground mesh sampled in screen space ----------------
xs=np.arange(-160,1761,2.0); ys=np.arange(1530,2101,2.0)
Yw=F*HC/(ys-YH); XX=(xs[None,:]-800)*Yw[:,None]/F; YY=np.broadcast_to(Yw[:,None],XX.shape)
mx=((XX-X0)/R).astype(np.float32); my=((YY-Y0)/R).astype(np.float32)
ZZ=cv2.remap(z.astype(np.float32),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
nr,nc=XX.shape
V=np.stack([XX,YY,ZZ],-1).reshape(-1,3)
idx=np.arange(nr*nc).reshape(nr,nc)
Fc=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
me=bpy.data.meshes.new('snow'); me.from_pydata(V.tolist(),[],Fc.tolist()); me.update()
me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
snow=bpy.data.objects.new('snow',me); sc.collection.objects.link(snow)
def mat_snow():
    m=bpy.data.materials.new('snow'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=N['Principled BSDF']
    b.inputs['Base Color'].default_value=(0.90,0.91,0.95,1)
    b.inputs['Roughness'].default_value=0.7
    b.inputs['Subsurface Weight'].default_value=0.35
    b.inputs['Subsurface Radius'].default_value=(0.5,0.7,1.0)
    b.inputs['Subsurface Scale'].default_value=0.015
    b.inputs['Specular IOR Level'].default_value=0.35
    tc=N.new('ShaderNodeTexCoord')
    n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=90; n1.inputs['Detail'].default_value=8; n1.inputs['Roughness'].default_value=0.6
    vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=450
    mix=N.new('ShaderNodeMath'); mix.operation='MULTIPLY_ADD'; mix.inputs[1].default_value=0.35
    L.new(tc.outputs['Object'],n1.inputs['Vector']); L.new(tc.outputs['Object'],vo.inputs['Vector'])
    L.new(vo.outputs['Distance'],mix.inputs[0]); L.new(n1.outputs['Fac'],mix.inputs[2])
    bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=0.6; bu.inputs['Distance'].default_value=0.003
    L.new(mix.outputs[0],bu.inputs['Height']); L.new(bu.outputs['Normal'],b.inputs['Normal'])
    return m
snow.data.materials.append(mat_snow())
def mat_stone():
    m=bpy.data.materials.new('stone'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=N['Principled BSDF']; b.inputs['Roughness'].default_value=0.55
    tc=N.new('ShaderNodeTexCoord')
    n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=14; n1.inputs['Detail'].default_value=12; n1.inputs['Roughness'].default_value=0.65
    ramp=N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(0.08,0.072,0.064,1); ramp.color_ramp.elements[1].color=(0.30,0.27,0.24,1)
    L.new(tc.outputs['Object'],n1.inputs['Vector']); L.new(n1.outputs['Fac'],ramp.inputs['Fac'])
    # frost in the hollows
    n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=35; n2.inputs['Detail'].default_value=6
    L.new(tc.outputs['Object'],n2.inputs['Vector'])
    fr=N.new('ShaderNodeMapRange'); fr.inputs['From Min'].default_value=0.66; fr.inputs['From Max'].default_value=0.76
    L.new(n2.outputs['Fac'],fr.inputs['Value'])
    mx=N.new('ShaderNodeMixRGB'); mx.inputs['Color2'].default_value=(0.75,0.76,0.80,1)
    L.new(fr.outputs['Result'],mx.inputs['Fac']); L.new(ramp.outputs['Color'],mx.inputs['Color1']); L.new(mx.outputs['Color'],b.inputs['Base Color'])
    bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=0.9; bu.inputs['Distance'].default_value=0.006
    n3=N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value=40; n3.inputs['Detail'].default_value=12
    L.new(tc.outputs['Object'],n3.inputs['Vector']); L.new(n3.outputs['Fac'],bu.inputs['Height']); L.new(bu.outputs['Normal'],b.inputs['Normal'])
    return m
ms=mat_stone()
tex=bpy.data.textures.new('rock','CLOUDS'); tex.noise_scale=0.12; tex.noise_depth=4
for s in []:
    bpy.ops.mesh.primitive_cube_add(size=1,location=(s['X'],s['Y'],0.0))
    o=bpy.context.object; o.scale=(2*s['a'],2*s['b'],0.06); o.rotation_euler=(0,0,s['rot'])
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bv=o.modifiers.new('bv','BEVEL'); bv.width=0.018; bv.segments=4
    m1=o.modifiers.new('s1','SUBSURF'); m1.subdivision_type='SIMPLE'; m1.levels=m1.render_levels=4
    for ax,stg in (('X',0.06),('Y',0.05),('Z',0.006)):
        d=o.modifiers.new('d'+ax,'DISPLACE'); d.texture=tex; d.strength=stg; d.direction=ax; d.texture_coords='GLOBAL'
    o.location.z=0.0
    for f in o.data.polygons: f.use_smooth=True
    o.data.materials.append(ms)
# ---------------- product proxies ----------------
mp=bpy.data.materials.new('prod'); mp.use_nodes=True
mp.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.03,0.03,0.035,1)
mp.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.45
proxies=[]
for p in [q for q in placed if q['name'] not in MODELS]:
    bm=bmesh.new(); vb=[bm.verts.new((x,y,-0.02)) for x,y in p['foot']]; vt=[bm.verts.new((x,y,p['H'])) for x,y in p['foot']]
    bm.faces.new(vb[::-1]); bm.faces.new(vt)
    for i in range(4): bm.faces.new((vb[i],vb[(i+1)%4],vt[(i+1)%4],vt[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    mm=bpy.data.meshes.new('px'); bm.to_mesh(mm); bm.free()
    o=bpy.data.objects.new('px',mm); sc.collection.objects.link(o); o.data.materials.append(mp); proxies.append(o)
def mat_model():
    m=bpy.data.materials.new('anod'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    out=N['Material Output']; b=N['Principled BSDF']
    b.inputs['Base Color'].default_value=(0.035,0.035,0.04,1); b.inputs['Roughness'].default_value=0.42
    sb=N.new('ShaderNodeBsdfPrincipled'); sb.inputs['Base Color'].default_value=(0.90,0.91,0.95,1); sb.inputs['Roughness'].default_value=0.75
    sb.inputs['Subsurface Weight'].default_value=0.3; sb.inputs['Subsurface Scale'].default_value=0.01
    geo=N.new('ShaderNodeNewGeometry'); sep=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],sep.inputs[0])
    up=N.new('ShaderNodeMapRange'); up.inputs['From Min'].default_value=0.93; up.inputs['From Max'].default_value=0.99
    L.new(sep.outputs['Z'],up.inputs['Value'])
    nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=110; nz.inputs['Detail'].default_value=1
    L.new(geo.outputs['Position'],nz.inputs['Vector'])
    pm=N.new('ShaderNodeMapRange'); pm.inputs['From Min'].default_value=0.68; pm.inputs['From Max'].default_value=0.72
    L.new(nz.outputs['Fac'],pm.inputs['Value'])
    mul=N.new('ShaderNodeMath'); mul.operation='MULTIPLY'; L.new(up.outputs['Result'],mul.inputs[0]); L.new(pm.outputs['Result'],mul.inputs[1])
    mix=N.new('ShaderNodeMixShader'); L.new(mul.outputs[0],mix.inputs['Fac']); L.new(b.outputs[0],mix.inputs[1]); L.new(sb.outputs[0],mix.inputs[2])
    L.new(mix.outputs[0],out.inputs['Surface'])
    return m
mm_=mat_model()
for mdl in models:
    mdl['obj'].data.materials.clear(); mdl['obj'].data.materials.append(mm_)
# ---------------- lights, camera ----------------
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs['Color'].default_value=(0.74,0.77,0.92,1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value=0.75
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.2; sun.angle=math.radians(6); sun.color=(1.0,0.93,0.86)
so=bpy.data.objects.new('sun',sun); sc.collection.objects.link(so)
so.rotation_euler=(math.radians(66),0,math.radians(-150))     # from back-left, shadows fall front-right
fill=bpy.data.lights.new('fill','AREA'); fill.energy=FILL; fill.size=4.0; fill.color=(1.0,0.97,0.96)
fo=bpy.data.objects.new('fill',fill); sc.collection.objects.link(fo); fo.location=(0.3,0.4,2.6)
fo.rotation_euler=(mathutils.Vector((0,3.6,0.1))-fo.location).to_track_quat('-Z','Y').to_euler()
door=bpy.data.lights.new('door','POINT'); door.energy=260; door.color=(1.0,0.55,0.22); door.shadow_soft_size=0.5
do=bpy.data.objects.new('door',door); sc.collection.objects.link(do); do.location=(-0.76,7.4,0.4)
cam=bpy.data.cameras.new('cam'); cam.sensor_fit='AUTO'; cam.sensor_width=36; cam.lens=F*36/2000
cam.shift_y=(YH-1000)/2000
co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(0,0,HC); co.rotation_euler=(math.radians(90),0,0)
r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True; sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
r.resolution_x,r.resolution_y=RW,RH; r.film_transparent=True
r.use_border=True; r.use_crop_to_border=False; r.border_min_x=0; r.border_max_x=1; r.border_min_y=0; r.border_max_y=(2000-1555)/2000
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=-1.3
r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'
# check projection agreement
from bpy_extras.object_utils import world_to_camera_view
import mathutils
bpy.context.view_layer.update()
for pt in [(0.5,3.0,0.0),(-1.0,5.0,0.2)]:
    v=world_to_camera_view(sc,co,mathutils.Vector(pt)); print('blender',round(v.x*RW,1),round((1-v.y)*RH,1),'mine',[round(t,1) for t in proj(*pt)])
for o in proxies: o.visible_camera=False
r.filepath=SC+'v6/A.png'; bpy.ops.render.render(write_still=True)
if ONLY_A: sys.exit(0)
for o in proxies: o.visible_camera=True; o.is_holdout=True
r.filepath=SC+'v6/B.png'; bpy.ops.render.render(write_still=True)
for o in proxies: o.hide_render=True
r.filepath=SC+'v6/C.png'; bpy.ops.render.render(write_still=True)
json.dump(stones,open(SC+'v6/stones.json','w'))
