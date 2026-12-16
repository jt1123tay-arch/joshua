import numpy as np, cv2, sys
from PIL import Image
SC='/tmp/claude-0/s/893935002726/scratchpad/'
A_=sys.argv[1]; OUTP=sys.argv[2]
top=np.asarray(Image.open(SC+'v6/top.png').convert('RGB')).astype(np.float32)
orig=np.asarray(Image.open(SC+'v5/clean.png').convert('RGB')).astype(np.float32)
H,W=top.shape[:2]
def ld(p):
    a=np.asarray(Image.open(p).convert('RGBA')).astype(np.float32); return a[...,:3],a[...,3]/255
A,aA=ld(A_); P,aP=ld(A_.replace('.png','_P.png'))
# per-row colour match of the rendered snow to the painted snow (products excluded)
lo=orig.mean(2); lc=A.mean(2); gains=np.ones((H,3),np.float32); rows=[]
for y in range(1640,2000):
    ok=(aA[y]>0.99)&(aP[y]<0.01)
    if ok.sum()<100: continue
    mo=lo[y]>185; mc=ok&(lc[y]>np.percentile(lc[y][ok],35))
    if mo.sum()<50 or mc.sum()<50: continue
    rows.append((y,orig[y][mo].mean(0)/A[y][mc].mean(0)))
ry=np.array([r[0] for r in rows]); rg=np.array([r[1] for r in rows],np.float32)
for k in range(3): gains[:,k]=np.interp(np.arange(H),ry,cv2.GaussianBlur(rg[:,k][None],(0,0),25)[0])
def cm(X,spread=1.25):
    Y=X*gains[:,None,:]; m=cv2.GaussianBlur(Y,(0,0),20); return np.clip(m+(Y-m)*spread,0,255)
Asnow=cm(A)
# products keep their own colours; only the snow gets the tint
Aprod=np.clip(A*gains[:,None,:]**0.35,0,255)
P=np.clip(P*gains[:,None,:]**0.35,0,255)
# snowline
Pt=[(0,1586),(150,1588),(240,1612),(330,1636),(450,1652),(800,1652),(900,1645),(1000,1638),(1045,1630),(1420,1628),(1440,1602),(1600,1590)]
sl=np.interp(np.arange(W),[p[0] for p in Pt],[p[1] for p in Pt]); yy=np.arange(H)[:,None]
t=np.clip((yy-sl[None,:]-2)/14,0,1); t=t*t*(3-2*t); t=t*(aA>0.99)
Amix=Asnow*(1-aP[...,None])+Aprod*aP[...,None]
canvas=top*(1-t[...,None])+Amix*t[...,None]
sm=np.load(SC+'v6/stonemask.npy')[...,None]; canvas=canvas*(1-sm)+orig*sm
ring=np.load(SC+'v6/stonering.npy')[...,None]
rimcol=np.array([236,232,236],np.float32)+np.random.default_rng(9).normal(0,4,(H,W,1)).astype(np.float32)
canvas=canvas*(1-ring)+rimcol*ring
# products on top of everything (also where they rise above the snowline or cross a stone)
canvas=canvas*(1-aP[...,None])+P*aP[...,None]
Image.fromarray(np.clip(canvas,0,255).astype(np.uint8)).save(OUTP)
