# painted background at 2x: inpaint the AI logos at 1x, upscale, then place the official logos at 2x
import numpy as np, cv2, json
from PIL import Image
SC='/tmp/claude-0/s/893935002726/scratchpad/'; K=2
base=np.asarray(Image.open(SC+'v5/clean.png').convert('RGB')).astype(float)
pl=json.load(open(SC+'v5/plaque_logos.json'))
src={'weda':SC+'work/logos/WEDA.png','sdk':SC+'work/logos/EdgeAISDK.png','bmc':SC+'v3/edgebmc_crop.png','rob':SC+'work/logos/RoboticSuite.png'}
b=base.copy()
for k,(x0,y0,x1,y1) in pl.items():
    X0,Y0,X1,Y1=x0-4,y0-4,x1+5,y1+5
    r=b[Y0:Y1,X0:X1].astype(int); R,G,B=r[...,0],r[...,1],r[...,2]
    lg=((B-R>10)|((R-G>35)&(B-G>25))|((r.mean(2)<200)&(R-B<45))|(r.mean(2)<235)&(np.abs(R-G)<25))
    mk=np.zeros(b.shape[:2],np.uint8); mk[Y0:Y1,X0:X1]=cv2.dilate(lg.astype(np.uint8)*255,np.ones((3,3),np.uint8),iterations=2)
    bb=cv2.cvtColor(np.clip(b,0,255).astype(np.uint8),cv2.COLOR_RGB2BGR)
    b=cv2.cvtColor(cv2.inpaint(bb,mk,4,cv2.INPAINT_TELEA),cv2.COLOR_BGR2RGB).astype(float)
im=Image.fromarray(np.clip(b,0,255).astype(np.uint8)).resize((1600*K,2000*K),Image.LANCZOS).convert('RGBA')
for k,(x0,y0,x1,y1) in pl.items():
    lgi=Image.open(src[k]).convert('RGBA'); lgi=lgi.crop(lgi.getchannel('A').getbbox())
    bw,bh=(x1-x0+1)*K,(y1-y0+1)*K; r_=min(bw/lgi.width,bh/lgi.height)
    lgi=lgi.resize((round(lgi.width*r_),round(lgi.height*r_)),Image.LANCZOS)
    im.alpha_composite(lgi,(x0*K+(bw-lgi.width)//2,y0*K+(bh-lgi.height)//2))
adv=Image.open(SC+'zip/adv_crop.png').convert('RGBA').resize((253*K,52*K),Image.LANCZOS)
im.alpha_composite(adv,(77*K,54*K))
im.convert('RGB').save(SC+'v8/top2x.png')
Image.fromarray(np.clip(base,0,255).astype(np.uint8)).resize((1600*K,2000*K),Image.LANCZOS).save(SC+'v8/orig2x.png')
