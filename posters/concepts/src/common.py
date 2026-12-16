import bpy, math, mathutils, sys
sys.path.insert(0,'/tmp/claude-0/s/893935002726/scratchpad/c'); import prodlib as P
def hexrgb(h): h=h.lstrip('#'); return tuple(((int(h[i:i+2],16)/255)**2.2) for i in (0,2,4))
def cam(loc,target,lens=85,shift_y=0.0):
    c=bpy.data.cameras.new('cam'); c.lens=lens; c.sensor_width=36; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.shift_y=shift_y
    o=bpy.data.objects.new('cam',c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o
    o.location=loc; d=mathutils.Vector(target)-mathutils.Vector(loc)
    pitch=math.atan2(d.z,math.hypot(d.x,d.y)); o.rotation_euler=(math.pi/2+pitch,0,0)   # no yaw, no roll: horizontals stay level
    return o
def area(name,loc,target,energy,size,col=(1,1,1),shape='RECTANGLE',sx=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=energy; l.color=col; l.shape=shape; l.size=size; l.size_y=sx or size
    o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc
    o.rotation_euler=(mathutils.Vector(target)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def point(name,loc,energy,col,radius=0.02):
    l=bpy.data.lights.new(name,'POINT'); l.energy=energy; l.color=col; l.shadow_soft_size=radius
    o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc; return o
def world(col,strength):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs['Color'].default_value=(*col,1); w.node_tree.nodes['Background'].inputs['Strength'].default_value=strength
def cyc(name,col,rough=0.5,spec=0.3,width=8,depth=6,height=4,radius=0.8,yback=1.2,glossy=False):
    """seamless studio sweep: floor -> curve -> back wall"""
    import bmesh
    bm=bmesh.new(); prof=[]
    for i in range(0,25): prof.append((-depth+ (depth-radius+yback)*i/24 if False else 0,0))
    pts=[]; y0=-depth
    pts.append((y0,0)); pts.append((yback-radius,0))
    for k in range(1,13):
        a=k/12*math.pi/2; pts.append((yback-radius+radius*math.sin(a),radius-radius*math.cos(a)))
    pts.append((yback,height))
    rows=[]
    for (y,z) in pts: rows.append([bm.verts.new((x,y,z)) for x in (-width/2,width/2)])
    for i in range(len(rows)-1): bm.faces.new((rows[i][0],rows[i][1],rows[i+1][1],rows[i+1][0]))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    m=P.mat_flat(name+'m',col,rough); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=spec
    o.data.materials.append(m); return o
