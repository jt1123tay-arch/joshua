import numpy as np, cv2, sys
from PIL import Image, ImageDraw, ImageFont
SC='/tmp/claude-0/s/893935002726/scratchpad/'; F=SC+'fonts/NotoSans.ttf'
src,out,theme,sub=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
im=np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
# bloom on emissive highlights (star, light traces)
lum=im.max(2); hot=np.clip((lum-215)/40,0,1)[...,None]*im
g=cv2.GaussianBlur(hot,(0,0),10)*0.55+cv2.GaussianBlur(hot,(0,0),36)*0.45
im=255-(255-im)*(1-np.clip(g/255,0,1)*(0.9 if theme=='dark' else 0.5))
img=Image.fromarray(np.clip(im,0,255).astype(np.uint8)).convert('RGBA'); d=ImageDraw.Draw(img)
W,H=img.size; M=120
def font(sz,wt):
    f=ImageFont.truetype(F,sz); f.set_variation_by_axes([wt,100]); return f
def text(xy,s,sz,wt,col,track=0,anchor='la'):
    f=font(sz,wt)
    if track==0: d.text(xy,s,font=f,fill=col,anchor=anchor); return
    x,y=xy
    if anchor[0]=='r': x-=sum(f.getlength(c)+track for c in s)-track
    for c in s: d.text((x,y),c,font=f,fill=col,anchor='l'+anchor[1]); x+=f.getlength(c)+track
if theme=='dark': H1,SUB,LAB=(255,255,255),(202,220,252),(154,179,214)
else: H1,SUB,LAB=(0,66,128),(77,77,77),(130,138,150)
logo=Image.open(SC+'zip/adv_crop.png').convert('RGBA'); lh=46; logo=logo.resize((round(logo.width*lh/logo.height),lh),Image.LANCZOS)
img.alpha_composite(logo,(M,104))
text((W-M,104+lh//2),"SEASON'S GREETINGS 2026",22,600,LAB,track=4,anchor='rm')
text((M,232),'Merry Christmas',128,300,H1)
text((M,410),sub,44,400,SUB)
text((M,H-110),'Intelligent Systems Group',24,500,LAB,track=1,anchor='ls')
text((W-M,H-110),'advantech.com',24,500,LAB,track=1,anchor='rs')
img.convert('RGB').save(out)
