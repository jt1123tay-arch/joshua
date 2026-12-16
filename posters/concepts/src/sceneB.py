import bpy, bmesh, math, sys
sys.path.insert(0,'/tmp/claude-0/s/893935002726/scratchpad/c'); import prodlib as P; from common import *
OUT=sys.argv[1]; SAMP=int(sys.argv[2]) if len(sys.argv)>2 else 64
KEY=float(sys.argv[3]) if len(sys.argv)>3 else 10
RES=(800,1000) if (len(sys.argv)>4 and sys.argv[4]=='lo') else (1600,2000)
bpy.ops.wm.read_factory_settings(use_empty=True)
row=['ARK','UNO','DS','EPC','AIR','MIC']; gap=0.045
dims={}; objs={}
for n in row:
    e,d=P.product(n); dims[n]=d; objs[n]=e
total=sum(dims[n][0] for n in row)+gap*(len(row)-1); x=-total/2; tops={}
for n in row:
    W,D,H=dims[n]; e=objs[n]; e.location=(x+W/2,0,0); tops[n]=(x+W/2,H); x+=W+gap
# ---- circuit traces: vertical from each product, 45-degree bends converging to the centre, forming a tree of light
TW=0.0035; zapex=1.02; yb=0.11
def trace(points,mat,w=TW):
    cu=bpy.data.curves.new('tr','CURVE'); cu.dimensions='3D'; cu.bevel_depth=w; cu.bevel_resolution=2
    sp=cu.splines.new('POLY'); sp.points.add(len(points)-1)
    for p,(x_,z_) in zip(sp.points,points): p.co=(x_,yb,z_,1)
    o=bpy.data.objects.new('tr',cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mat); return o
def node(x_,z_,r,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=(x_,yb,z_),segments=24,ring_count=12); o=bpy.context.object; o.data.materials.append(mat)
blue=P.emission('trB',hexrgb('#4DA3FF'),6); orange=P.emission('trO',hexrgb('#F39800'),6); white=P.emission('trW',(1,1,1),8)
xs=sorted([tops[n][0] for n in row])
# outer pair -> tree outline, inner pairs -> branches meeting the trunk at different heights
pairs=[(0,5,zapex-0.0),(1,4,0.70),(2,3,0.48)]
meets=[]
for i,(a,b,zmeet) in enumerate(pairs):
    for k in (a,b):
        n=row[k]; x0,h=tops[n]; z1=max(h+0.05,0.26 if i>0 else 0.30)
        dz=abs(x0)                      # 45 degrees: horizontal run = vertical rise
        zb=zmeet-dz
        if zb<z1: zb=z1; 
        pts=[(x0,h+0.004),(x0,zb),(0.0,zb+abs(x0))]
        trace(pts,blue); node(x0,h+0.006,0.006,white); node(x0,zb,0.0055,white)
        meet=zb+abs(x0)
    node(0.0,meet,0.008,orange); meets.append(meet)
# trunk from the lowest meeting point up to the star
trace([(0.0,min(meets)),(0.0,zapex)],blue,TW*1.2)
for zt in (0.80,0.90):
    for s in (-1,1): trace([(0,zt),(s*0.06,zt+0.06)],blue,TW*0.8); node(s*0.06,zt+0.06,0.005,white)
star=P.star_mesh('star',R=0.05,r=0.021,depth=0.016,mat=P.emission('starE',hexrgb('#F39800'),3.5))
star.location=(0,yb,zapex+0.06); point('starL',(0,yb-0.05,zapex+0.06),KEY*0.4,hexrgb('#FFB347'),0.03)
# glossy dark floor + navy sweep
cyc('cyc',hexrgb('#0D2A50'),rough=0.9,spec=0.1,yback=1.1,width=14,height=7)
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,-1.0,0.0005)); fl=bpy.context.object; fl.scale=(14,3.6,1)
fm=P.mat_flat('floor',hexrgb('#0B2545'),0.16); fm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0.7; fl.data.materials.append(fm)
world(hexrgb('#0B2545'),0.05)
area('front',(0,-2.2,0.6),(0,0,0.08),KEY*1.7,1.8,col=(1,0.99,0.97))
area('key',(-1.3,-1.4,1.3),(0,0,0.1),KEY*1.0,1.0)
area('rim',(0,0.9,0.6),(0,0,0.1),KEY*1.0,0.3,col=hexrgb('#9CC8F5'),sx=2.0)
area('wall',(0,0.0,1.7),(0,1.1,1.0),KEY*0.9,1.4,col=hexrgb('#2B6CB0'),shape='DISK')
cam((0,-3.15,0.62),(0,0,0.55),lens=55,shift_y=0.075)
P.setup_render(RES,SAMP,exposure=0.0)
bpy.context.scene.render.filepath=OUT; bpy.ops.render.render(write_still=True)
