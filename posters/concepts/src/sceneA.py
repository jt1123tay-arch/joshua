import bpy, math, sys
sys.path.insert(0,'/tmp/claude-0/s/893935002726/scratchpad/c'); import prodlib as P; from common import *
OUT=sys.argv[1]; SAMP=int(sys.argv[2]) if len(sys.argv)>2 else 64
KEY=float(sys.argv[3]) if len(sys.argv)>3 else 30
RES=(800,1000) if (len(sys.argv)>4 and sys.argv[4]=='lo') else (1600,2000)
bpy.ops.wm.read_factory_settings(use_empty=True)
order=['UNO','AIR','EPC','DS','MIC','ARK']           # widest at the bottom, each one lifts the next
z=0.0; tops=[]
for n in order:
    e,(W,D,H)=P.product(n); e.location=(0,0,z); z+=H+0.002; tops.append(z)
star=P.star_mesh('star',R=0.055,r=0.024,depth=0.02,mat=P.emission('starE',hexrgb('#F39800'),3.5))
star.location=(0,0,z+0.075)
point('starL',(0,-0.03,z+0.075),KEY*0.4,hexrgb('#FFB347'),0.03)
navy=hexrgb('#0B2545')
cyc('cyc',hexrgb('#0F2D55'),rough=0.75,spec=0.25,yback=1.0,width=14,height=7)
world(hexrgb('#0B2545'),0.05)
area('key',(-1.2,-1.6,1.4),(0,0,0.35),KEY,1.2,col=(1.0,0.98,0.96))
area('fill',(1.4,-1.2,0.5),(0,0,0.3),KEY*0.3,1.6,col=hexrgb('#E1EEFA'))
area('rimL',(-0.8,0.9,0.9),(0,0,0.35),KEY*1.2,0.3,col=hexrgb('#9CC8F5'),sx=1.4)
area('rimR',(0.8,0.9,0.9),(0,0,0.35),KEY*1.2,0.3,col=hexrgb('#9CC8F5'),sx=1.4)
area('wall',(0,0.0,1.6),(0,1.0,0.9),KEY*0.9,1.2,col=hexrgb('#2B6CB0'),shape='DISK')
area('front',(0,-2.0,0.75),(0,0,0.38),KEY*1.1,1.6,col=(1.0,0.99,0.97))
H=z+0.16
cam((0,-2.25,H*0.50),(0,0,H*0.50),lens=70,shift_y=0.09)
P.setup_render(RES,SAMP,exposure=0.0)
bpy.context.scene.render.filepath=OUT; bpy.ops.render.render(write_still=True)
