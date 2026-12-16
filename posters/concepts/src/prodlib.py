# shared Blender helpers: load each product as a real-size object (metres), front facing -Y, bottom at z=0, centred
import bpy, bmesh, numpy as np, math, os
SC='/tmp/claude-0/s/893935002726/scratchpad/'
SPEC={
 'MIC':dict(kind='cad',path='mic3d/micV.obj',R=None,decal=('decal/mic_front.png',(-78.3,0.0),(5.2,200.2))),
 'AIR':dict(kind='cad',path='air3d/air.obj',R=None,decal=('decal/air_front.png',(-10,180),(-5.8,45.8))),
 'UNO':dict(kind='cad',path='uno3d/uno.obj',R=[[1,0,0],[0,0,-1],[0,1,0]],decal=('decal/uno_front.png',(-112,112),(-45.5,8.3))),
 'ARK':dict(kind='cad',path='ark3d/ark.obj',R=[[0,0,1],[0,1,0],[-1,0,0]],decal=('box/ark_front.png',(-35.4,25.0),(-88.4,83.6)),front=True),
 'DS': dict(kind='box',dims=(180,177,23),bevel=2.0,tex={'front':'box/ds_front.png','right':'box/ds_right.png','top':'box/ds_top.png'},col=(0.62,0.63,0.66,0.35,0.6),bottom=(0.05,0.05,0.05)),
 'EPC':dict(kind='box',dims=(188,188,44.2),bevel=1.5,tex={'front':'box/epc_front.png','left':'box/epc_left.png'},col=(0.035,0.035,0.04,0.45,0.0)),
}
_mats={}
def mat_flat(name,col,rough=0.42,metal=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    return m
def mat_tex(name,img,rough=0.45):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes
    tx=N.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(SC+img); tx.interpolation='Cubic'; tx.extension='EXTEND'
    b=N['Principled BSDF']; b.inputs['Roughness'].default_value=rough
    m.node_tree.links.new(tx.outputs['Color'],b.inputs['Base Color']); return m
def anod():
    if 'anod' not in _mats: _mats['anod']=mat_flat('anod',(0.035,0.035,0.04),0.38)
    return _mats['anod']
def _quad(name,V,mat):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],[[0,1,2,3]]); me.update()
    ul=me.uv_layers.new()
    for i,uv in enumerate([(0,0),(1,0),(1,1),(0,1)]): ul.data[i].uv=uv
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mat); return o
def product(name):
    """returns (parent empty, (W,D,H) metres). Parent origin = bottom centre, front face toward -Y."""
    sp=SPEC[name]; sc=bpy.context.scene
    emp=bpy.data.objects.new('P_'+name,None); sc.collection.objects.link(emp)
    if sp['kind']=='cad':
        before=set(sc.objects)
        bpy.ops.wm.obj_import(filepath=SC+sp['path'],forward_axis='NEGATIVE_Z',up_axis='Y')
        new=[o for o in sc.objects if o not in before]
        bpy.ops.object.select_all(action='DESELECT')
        for o in new: o.select_set(True)
        bpy.context.view_layer.objects.active=new[0]; bpy.ops.object.join(); o=bpy.context.object
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        n=len(o.data.vertices); co=np.zeros(n*3,np.float32); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        if sp['R']: co=co@np.array(sp['R'],np.float32).T
        y0=co[:,1].min(); fy=co[co[:,1]<y0+8,1]; h,e=np.histogram(fy,bins=np.arange(y0,y0+8.25,0.25)); py=float(e[np.argmax(h)])
        if sp.get('front'): py=float(y0)
        mn=co.min(0); mx=co.max(0); c=np.array([(mn[0]+mx[0])/2,(mn[1]+mx[1])/2,mn[2]])
        co=(co-c)*0.001
        o.data.vertices.foreach_set('co',co.reshape(-1)); o.data.update()
        o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons))
        o.data.materials.clear(); o.data.materials.append(anod()); o.name=name; o.parent=emp
        img,(x0,x1),(z0,z1)=sp['decal']
        dq=(np.array([[x0,py-0.3,z0],[x1,py-0.3,z0],[x1,py-0.3,z1],[x0,py-0.3,z1]],np.float32)-c)*0.001
        d=_quad('decal_'+name,dq,mat_tex('d_'+name,img,0.5)); d.parent=emp
        dims=tuple((mx-mn)*0.001)
    else:
        W,D,H=[v*0.001 for v in sp['dims']]
        x0,x1,y0,y1,z0,z1=-W/2,W/2,-D/2,D/2,0.0,H
        faces={'front':[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],'back':[(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],
               'right':[(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],'left':[(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)],
               'top':[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],'bottom':[(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)]}
        bm=bmesh.new(); uvl=bm.loops.layers.uv.new(); vc={}; mats=[]; mi={}
        V=lambda p: vc.setdefault(p,bm.verts.new(p))
        for fn,vs in faces.items():
            t=sp['tex'].get(fn); key=t or ('bottom' if fn=='bottom' and 'bottom' in sp else 'col')
            if key not in mi:
                mi[key]=len(mats)
                if t: mats.append(mat_tex(name+fn,t,0.4))
                else:
                    c_=sp['bottom'] if key=='bottom' else sp['col']; mats.append(mat_flat(name+key,tuple(c_[:3]),c_[3] if len(c_)>3 else 0.4,c_[4] if len(c_)>4 else 0))
            f=bm.faces.new([V(p) for p in vs]); f.material_index=mi[key]
            for l,uv in zip(f.loops,[(0,0),(1,0),(1,1),(0,1)]): l[uvl].uv=uv
        me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
        for m in mats: o.data.materials.append(m)
        bv=o.modifiers.new('bv','BEVEL'); bv.width=sp['bevel']*0.001; bv.segments=3; bv.harden_normals=True
        o.parent=emp; dims=(W,D,H)
    return emp,dims
def setup_render(res=(1600,2000),samples=64,exposure=0.0,look='AgX - Medium High Contrast'):
    sc=bpy.context.scene; r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=samples
    sc.cycles.use_denoising=True; sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    r.resolution_x,r.resolution_y=res; r.image_settings.file_format='PNG'; r.image_settings.color_depth='16'
    sc.view_settings.view_transform='AgX'
    try: sc.view_settings.look=look
    except Exception: pass
    sc.view_settings.exposure=exposure
def emission(name,col,strength):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes; out=N['Material Output']
    e=N.new('ShaderNodeEmission'); e.inputs['Color'].default_value=(*col,1); e.inputs['Strength'].default_value=strength
    m.node_tree.links.new(e.outputs[0],out.inputs['Surface']); return m
def star_mesh(name,R=0.06,r=0.026,depth=0.022,mat=None):
    bm=bmesh.new(); top=bm.verts.new((0,-depth,0)); bot=bm.verts.new((0,depth,0)); rim=[]
    for i in range(10):
        a=math.pi/2+i*math.pi/5; rr=R if i%2==0 else r
        rim.append(bm.verts.new((rr*math.cos(a),0,rr*math.sin(a))))
    for i in range(10):
        bm.faces.new((top,rim[i],rim[(i+1)%10])); bm.faces.new((bot,rim[(i+1)%10],rim[i]))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    return o
