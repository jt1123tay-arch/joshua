import bpy, bmesh, numpy as np, cv2, json, math, sys, os, mathutils
SC='/tmp/claude-0/s/893935002726/scratchpad/'
exec(open(SC+'v6/scene.py').read().split("K=")[0])        # F, HC, YH, RW, RH, proj, ground_at
SAMPLES=int(sys.argv[1]) if len(sys.argv)>1 else 64
OUT=sys.argv[2] if len(sys.argv)>2 else SC+'v7/A.png'
KM=2.3; MM=0.001*KM
P3={p['name']:p for p in json.load(open(SC+'v7/placed3.json'))}
SPEC=json.load(open(SC+'v7/spec.json'))
rng=np.random.default_rng(3)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
# ---------------- materials ----------------
def add_snow(m,shader_out,thr=(0.68,0.72)):
    N=m.node_tree.nodes; L=m.node_tree.links; out=N['Material Output']
    sb=N.new('ShaderNodeBsdfPrincipled'); sb.inputs['Base Color'].default_value=(0.90,0.91,0.95,1); sb.inputs['Roughness'].default_value=0.8
    geo=N.new('ShaderNodeNewGeometry'); sep=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],sep.inputs[0])
    up=N.new('ShaderNodeMapRange'); up.inputs['From Min'].default_value=0.93; up.inputs['From Max'].default_value=0.99; L.new(sep.outputs['Z'],up.inputs['Value'])
    nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=110; nz.inputs['Detail'].default_value=1; L.new(geo.outputs['Position'],nz.inputs['Vector'])
    pm=N.new('ShaderNodeMapRange'); pm.inputs['From Min'].default_value=thr[0]; pm.inputs['From Max'].default_value=thr[1]; L.new(nz.outputs['Fac'],pm.inputs['Value'])
    mul=N.new('ShaderNodeMath'); mul.operation='MULTIPLY'; L.new(up.outputs['Result'],mul.inputs[0]); L.new(pm.outputs['Result'],mul.inputs[1])
    mix=N.new('ShaderNodeMixShader'); L.new(mul.outputs[0],mix.inputs['Fac']); L.new(shader_out,mix.inputs[1]); L.new(sb.outputs[0],mix.inputs[2])
    L.new(mix.outputs[0],out.inputs['Surface'])
def mat_flat(name,col,rough=0.42,metal=0.0,snow=True):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if snow: add_snow(m,b.outputs[0])
    return m
def mat_tex(name,img,rough=0.45,snow=False,thr=(0.68,0.72)):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes
    tx=N.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(SC+img); tx.interpolation='Cubic'; tx.extension='EXTEND'
    b=N['Principled BSDF']; b.inputs['Roughness'].default_value=rough
    m.node_tree.links.new(tx.outputs['Color'],b.inputs['Base Color'])
    if snow: add_snow(m,b.outputs[0],thr)
    return m
ANOD=mat_flat('anod',(0.035,0.035,0.04))
def place_xy(P,it,sink):
    th=it['th']; c,s=math.cos(th),math.sin(th)
    return np.stack([P[:,0]*c-P[:,1]*s+it['X'],P[:,0]*s+P[:,1]*c+it['Y'],P[:,2]-sink],1)
items=[]
objs_of={}
def quad_obj(name,V,uv,mat):
    me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],[[0,1,2,3]]); me.update()
    ul=me.uv_layers.new()
    for i in range(4): ul.data[i].uv=uv[i]
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); o.data.materials.append(mat); return o
for name,sp in SPEC.items():
    it=P3[name]
    if sp['kind']=='cad':
        if not os.path.exists(SC+sp['path']): print('skip',name); continue
        before=set(sc.objects)
        bpy.ops.wm.obj_import(filepath=SC+sp['path'],forward_axis='NEGATIVE_Z',up_axis='Y')
        new=[o for o in sc.objects if o not in before]
        bpy.ops.object.select_all(action='DESELECT')
        for o in new: o.select_set(True)
        bpy.context.view_layer.objects.active=new[0]; bpy.ops.object.join(); o=bpy.context.object
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        n=len(o.data.vertices); co=np.zeros(n*3,np.float32); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        co=co@np.array(sp.get('R',[[1,0,0],[0,1,0],[0,0,1]]),np.float32).T
        y0=co[:,1].min(); fy=co[co[:,1]<y0+8,1]; hist,edges=np.histogram(fy,bins=np.arange(y0,y0+8.25,0.25)); panel_y=float(edges[np.argmax(hist)])
        mn=co.min(0); mx=co.max(0); cen=np.array([(mn[0]+mx[0])/2,(mn[1]+mx[1])/2,mn[2]])
        sink=sp.get('sink',8)*MM
        co=place_xy((co-cen)*MM,it,sink)
        o.data.vertices.foreach_set('co',co.reshape(-1)); o.data.update()
        o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons))
        o.data.materials.clear(); o.data.materials.append(ANOD)
        if sp.get('decal_front'): panel_y=float(y0)
        img,(dx0,dx1),(dz0,dz1)=sp['decal']
        dq=np.array([[dx0,panel_y-0.3,dz0],[dx1,panel_y-0.3,dz0],[dx1,panel_y-0.3,dz1],[dx0,panel_y-0.3,dz1]],np.float32)
        dq=place_xy((dq-cen)*MM,it,sink)
        od=quad_obj('decal_'+name,dq,[(0,0),(1,0),(1,1),(0,1)],mat_tex('d_'+name,img,0.5)); objs_of[name]=[o,od]
        base=co[co[:,2]<co[:,2].min()+0.006*KM][:,:2]
        H=float(co[:,2].max())
    else:
        W,D,Hm=[v*MM for v in sp['dims']]; sink=sp.get('sink',5)*MM
        x0,x1,y0_,y1,z0,z1=-W/2,W/2,-D/2,D/2,0.0,Hm
        faces={  # verts BL,BR,TR,TL as seen from outside
         'front':[(x0,y0_,z0),(x1,y0_,z0),(x1,y0_,z1),(x0,y0_,z1)],
         'back': [(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],
         'right':[(x1,y0_,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0_,z1)],
         'left': [(x0,y1,z0),(x0,y0_,z0),(x0,y0_,z1),(x0,y1,z1)],
         'top':  [(x0,y0_,z1),(x1,y0_,z1),(x1,y1,z1),(x0,y1,z1)],
         'bottom':[(x0,y1,z0),(x1,y1,z0),(x1,y0_,z0),(x0,y0_,z0)]}
        bm=bmesh.new(); uvl=bm.loops.layers.uv.new(); mats=[]; matidx={}
        vcache={}
        def V(p):
            if p not in vcache: vcache[p]=bm.verts.new(p)
            return vcache[p]
        for fn,vs in faces.items():
            t=sp['tex'].get(fn)
            key=t if t else sp['col'].get(fn,sp['col']['default'])
            if str(key) not in matidx:
                matidx[str(key)]=len(mats)
                if t: mats.append(mat_tex(name+'_'+fn,t,0.4,snow=(fn=='top'),thr=tuple(sp.get('snow_thr',(0.68,0.72)))))
                else:
                    c=key; mats.append(mat_flat(name+'_'+fn,tuple(c[:3]),c[3] if len(c)>3 else 0.42,c[4] if len(c)>4 else 0.0))
            f=bm.faces.new([V(p) for p in vs]); f.material_index=matidx[str(key)]
            for l,uv in zip(f.loops,[(0,0),(1,0),(1,1),(0,1)]): l[uvl].uv=uv
        me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
        for m in mats: o.data.materials.append(m)
        bv=o.modifiers.new('bv','BEVEL'); bv.width=sp.get('bevel',1.2)*MM; bv.segments=3; bv.harden_normals=True
        co=np.array([v.co[:] for v in me.vertices],np.float32); co=place_xy(co,it,sink)
        me.vertices.foreach_set('co',co.reshape(-1)); me.update()
        base=co[:,:2]; H=float(co[:,2].max()); objs_of[name]=[o]
    hull=cv2.convexHull(base.astype(np.float32)).reshape(-1,2)
    items.append(dict(name=name,hull=hull,H=H))
    print('item',name,'H %.3f'%H)
# ---------------- snow height field ----------------
X0,X1,Y0,Y1=-3.6,3.6,1.6,9.6; R=0.01
GW,GH=int((X1-X0)/R),int((Y1-Y0)/R)
def fbm(sig,seed):
    n=cv2.GaussianBlur(np.random.default_rng(seed).normal(0,1,(GH,GW)).astype(np.float32),(0,0),sig); return n/(n.std()+1e-9)
z=0.012*fbm(28,1)+0.006*fbm(9,2)+0.0028*fbm(3,3)+0.0012*fbm(1.2,9)
gy,gx=np.mgrid[0:GH,0:GW].astype(np.float32)
warp=fbm(60,4)*14+fbm(20,5)*4
rp=np.sin((gy+warp)/4.2+0.6*np.sin(gx/37.0))
z+=0.0055*(np.abs(rp)**0.6*np.sign(rp))*np.clip(fbm(70,6)*0.7+0.55,0,1)
def raster(P):
    m=np.zeros((GH,GW),np.uint8); q=np.stack([(P[:,0]-X0)/R,(P[:,1]-Y0)/R],1).astype(np.int32); cv2.fillPoly(m,[q],1); return m
nlong=np.clip(fbm(40,8)*0.5+0.5,0,1)
for it in items:
    m=raster(it['hull']); d=cv2.distanceTransform((1-m).astype(np.uint8),cv2.DIST_L2,5)*R
    zm=float(z[m>0].mean()); it['zm']=zm
    wf=np.exp(-(d/0.10)**2)                                  # flatten the snow bed around the product
    z=z*(1-wf)+zm*wf
    hd=float(min(0.010,0.16*it['H']))                        # thin, even rim of snow against the sides
    pile=hd*(0.9+0.2*nlong)*np.exp(-(d/0.045)**1.4)
    z=np.where(m>0,zm+hd,z+np.clip(zm+pile-z,0,None)*np.exp(-(d/0.08)**2))
for it in items:
    for o in objs_of[it['name']]: o.location.z=it['zm']
    print('item',it['name'],'bed z %.4f'%it['zm'])
# ---------------- ground mesh in screen space ----------------
xs=np.arange(-160,1761,1.25); ys=np.arange(1530,2101,1.25)
Yw=F*HC/(ys-YH); XX=(xs[None,:]-800)*Yw[:,None]/F; YY=np.broadcast_to(Yw[:,None],XX.shape)
ZZ=cv2.remap(z.astype(np.float32),((XX-X0)/R).astype(np.float32),((YY-Y0)/R).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
nr,nc=XX.shape; Vg=np.stack([XX,YY,ZZ],-1).reshape(-1,3); idx=np.arange(nr*nc).reshape(nr,nc)
Fc=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
me=bpy.data.meshes.new('snow'); me.from_pydata(Vg.tolist(),[],Fc.tolist()); me.update(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
snow=bpy.data.objects.new('snow',me); sc.collection.objects.link(snow)
ms=bpy.data.materials.new('snow'); ms.use_nodes=True; N=ms.node_tree.nodes; L=ms.node_tree.links; b=N['Principled BSDF']
b.inputs['Base Color'].default_value=(0.90,0.91,0.95,1); b.inputs['Roughness'].default_value=0.7
b.inputs['Subsurface Weight'].default_value=0.35; b.inputs['Subsurface Radius'].default_value=(0.5,0.7,1.0); b.inputs['Subsurface Scale'].default_value=0.015
b.inputs['Specular IOR Level'].default_value=0.35
tc=N.new('ShaderNodeTexCoord'); n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=90; n1.inputs['Detail'].default_value=8; n1.inputs['Roughness'].default_value=0.6
vo=N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=450
mx_=N.new('ShaderNodeMath'); mx_.operation='MULTIPLY_ADD'; mx_.inputs[1].default_value=0.35
L.new(tc.outputs['Object'],n1.inputs['Vector']); L.new(tc.outputs['Object'],vo.inputs['Vector']); L.new(vo.outputs['Distance'],mx_.inputs[0]); L.new(n1.outputs['Fac'],mx_.inputs[2])
bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=0.6; bu.inputs['Distance'].default_value=0.003
L.new(mx_.outputs[0],bu.inputs['Height']); L.new(bu.outputs['Normal'],b.inputs['Normal'])
snow.data.materials.append(ms)
# ---------------- lights, camera ----------------
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs['Color'].default_value=(0.74,0.77,0.92,1); w.node_tree.nodes['Background'].inputs['Strength'].default_value=0.75
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.2; sun.angle=math.radians(6); sun.color=(1.0,0.93,0.86)
so=bpy.data.objects.new('sun',sun); sc.collection.objects.link(so); so.rotation_euler=(math.radians(66),0,math.radians(-150))
fill=bpy.data.lights.new('fill','AREA'); fill.energy=120; fill.size=4.0; fill.color=(1.0,0.97,0.96)
fo=bpy.data.objects.new('fill',fill); sc.collection.objects.link(fo); fo.location=(0.3,0.4,2.6)
fo.rotation_euler=(mathutils.Vector((0,3.6,0.1))-fo.location).to_track_quat('-Z','Y').to_euler()
door=bpy.data.lights.new('door','POINT'); door.energy=260; door.color=(1.0,0.55,0.22); door.shadow_soft_size=0.5
do=bpy.data.objects.new('door',door); sc.collection.objects.link(do); do.location=(-0.76,7.4,0.4)
cam=bpy.data.cameras.new('cam'); cam.sensor_fit='AUTO'; cam.sensor_width=36; cam.lens=F*36/2000; cam.shift_y=(YH-1000)/2000
co_=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co_); sc.camera=co_; co_.location=(0,0,HC); co_.rotation_euler=(math.radians(90),0,0)
r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True; sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
r.resolution_x,r.resolution_y=RW*2,RH*2; r.film_transparent=True
r.use_border=True; r.use_crop_to_border=False; r.border_min_x=0; r.border_max_x=1; r.border_min_y=0; r.border_max_y=(2000-1555)/2000
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=-1.3
r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'
r.filepath=OUT; bpy.ops.render.render(write_still=True)
if len(sys.argv)>3 and sys.argv[3]=='A': sys.exit(0)
# second pass: products only (snow as holdout) so they can sit over the painted background
snow.is_holdout=True
r.filepath=OUT.replace('.png','_P.png'); bpy.ops.render.render(write_still=True)
