import bpy, math, sys
sys.path.insert(0,'/tmp/claude-0/s/893935002726/scratchpad/c'); import prodlib as P; from common import *
OUT=sys.argv[1]; SAMP=int(sys.argv[2]) if len(sys.argv)>2 else 64
KEY=float(sys.argv[3]) if len(sys.argv)>3 else 10
RES=(800,1000) if (len(sys.argv)>4 and sys.argv[4]=='lo') else (1600,2000)
bpy.ops.wm.read_factory_settings(use_empty=True)
row=['DS','EPC','UNO','AIR','MIC','ARK']
tops=[0.14,0.25,0.36,0.47,0.58,0.69]          # every product sits a step higher than the one before
dims={}; objs={}
for n in row: e,d=P.product(n); dims[n]=d; objs[n]=e
ped=P.mat_flat('ped',(0.86,0.88,0.92),0.55)
pw=[dims[n][0]+0.05 for n in row]; total=sum(pw); x=-total/2
for n,t,w in zip(row,tops,pw):
    W,D,H=dims[n]; ph=t-H
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x+w/2,0.02,ph/2)); b=bpy.context.object; b.scale=(w-0.002,0.30,ph)
    bpy.ops.object.transform_apply(scale=True); bv=b.modifiers.new('bv','BEVEL'); bv.width=0.004; bv.segments=3; b.data.materials.append(ped)
    objs[n].location=(x+w/2,-0.03,ph); x+=w
xa=x-pw[-1]/2
star=P.star_mesh('star',R=0.05,r=0.021,depth=0.016,mat=P.emission('starE',hexrgb('#F39800'),2.6))
star.location=(xa,-0.03,tops[-1]+0.11); point('starL',(xa,-0.08,tops[-1]+0.11),KEY*0.15,hexrgb('#FFB347'),0.03)
cyc('cyc',hexrgb('#E1EEFA'),rough=0.85,spec=0.15,yback=0.9,width=14,height=7)
world(hexrgb('#E1EEFA'),0.35)
area('key',(-1.6,-1.6,1.6),(0,0,0.35),KEY*9,1.8,col=(1.0,0.98,0.95))
area('fill',(1.8,-1.4,0.9),(0,0,0.35),KEY*3,2.2,col=hexrgb('#E1EEFA'))
area('front',(0,-2.4,0.7),(0,0,0.4),KEY*4,1.8,col=(1,1,1))
cam((0,-3.15,0.60),(0,0,0.48),lens=55,shift_y=0.02)
P.setup_render(RES,SAMP,exposure=-0.55)
bpy.context.scene.render.filepath=OUT; bpy.ops.render.render(write_still=True)
