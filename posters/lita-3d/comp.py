import numpy as np, cv2, json, sys
from PIL import Image
SC='/tmp/claude-0/s/893935002726/scratchpad/'
top=np.asarray(Image.open(SC+'v6/top.png').convert('RGB')).astype(np.float32)
orig=np.asarray(Image.open(SC+'v5/clean.png').convert('RGB')).astype(np.float32)
H,W=top.shape[:2]
def ld(n):
    a=np.asarray(Image.open(SC+'v6/'+n).convert('RGBA')).astype(np.float32); return a[...,:3],a[...,3]/255
A,aA=ld('A.png'); B,aB=ld('B.png'); C,aC=ld('C.png')
# colour match per row: painted snow brightness/tint, render keeps its relief
lo=orig.mean(2); lc=C.mean(2)
gains=np.ones((H,3),np.float32); rows=[]
for y in range(1640,2000):
    ok=aC[y]>0.99
    if ok.sum()<100: continue
    mo=lo[y]>185; mc=ok&(lc[y]>np.percentile(lc[y][ok],35))
    if mo.sum()<50 or mc.sum()<50: continue
    rows.append((y,orig[y][mo].mean(0)/C[y][mc].mean(0)))
ry=np.array([r[0] for r in rows]); rg=np.array([r[1] for r in rows],np.float32)
for k in range(3): gains[:,k]=np.interp(np.arange(H),ry,cv2.GaussianBlur(rg[:,k][None],(0,0),25)[0])
spread=float(sys.argv[2]) if len(sys.argv)>2 else 1.0
def cm(X):
    Y=X*gains[:,None,:]
    if spread!=1.0:
        m=cv2.GaussianBlur(Y,(0,0),20); Y=m+(Y-m)*spread
    return np.clip(Y,0,255)
A,B,C=cm(A),cm(B),cm(C)
# snowline: painted image above, render below
P=[(0,1586),(150,1588),(240,1612),(330,1636),(450,1652),(800,1652),(900,1645),(1000,1638),(1045,1630),(1420,1628),(1440,1602),(1600,1590)]
sl=np.interp(np.arange(W),[p[0] for p in P],[p[1] for p in P])
yy=np.arange(H)[:,None]
t=np.clip((yy-sl[None,:]-2)/14,0,1); t=t*t*(3-2*t)
t=t*(aA>0.99)
canvas=top*(1-t[...,None])+A*t[...,None]
sm=np.load(SC+'v6/stonemask.npy')[...,None]
canvas=canvas*(1-sm)+orig*sm          # keep the painted stepping stones
ring=np.load(SC+'v6/stonering.npy')[...,None]
rimcol=np.array([236,232,236],np.float32)+np.random.default_rng(9).normal(0,4,(H,W,1)).astype(np.float32)
canvas=canvas*(1-ring)+rimcol*ring
rng=np.random.default_rng(5)
def fnoise(h,w,octs=((24,1.0),(8,0.5),(3,0.25)),seed=None):
    r=np.random.default_rng(seed) if seed is not None else rng
    n=np.zeros((h,w))
    for sg,wt in octs:
        n+=cv2.GaussianBlur(r.normal(0,1,(h,w)),(0,0),sg)*wt*sg**0.5
    n-=n.min(); n/=np.ptp(n)+1e-9; return n

TOPS={  # top-face polygons, normalised to the sprite bbox; last two points = front edge (right->left)
 'AIR_L':[(0.0,0.22),(0.19,0.02),(0.92,0.02),(0.97,0.26),(0.25,0.44)],
 'UNO_R':[(0.04,0.14),(0.07,0.07),(0.93,0.07),(0.96,0.33),(0.27,0.40)],
 'EPC_HD':[(0.0,0.13),(0.45,0.0),(0.99,0.24),(0.30,0.38)],
 'DS_A':[(0.0,0.33),(0.33,0.0),(0.99,0.20),(0.82,0.61),(0.0,0.40)],
 'MIC-780_V':[(0.0,0.13),(0.17,0.075),(0.6,0.0),(1.0,0.0),(1.0,0.02),(0.47,0.165)],
 'ARK-1252_S':[(0.0,0.028),(0.47,0.002),(1.0,0.10),(1.0,0.115),(0.50,0.02),(0.0,0.04)],
 'ARK-1252_V':[(0.0,0.0),(1.0,0.0),(1.0,0.012),(0.40,0.02),(0.0,0.012)],
 'g_green_s':[(0.02,0.0),(0.98,0.0),(1.0,0.15),(0.0,0.15)],
 'g_red_b':[(0.0,0.12),(0.10,0.02),(0.99,0.0),(0.93,0.26)],
 'g_red':[(0.0,0.12),(0.22,0.0),(1.0,0.01),(0.99,0.13),(0.22,0.24)],
 'g_green':[(0.0,0.08),(0.06,0.0),(1.0,0.0),(0.88,0.12)],
}
def sstep(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def snow_top(rgba,name,amount,s,seed):
    h,w=rgba.shape[:2]; K=3; H2,W2=h*K,w*K; r_=np.random.default_rng(seed)
    pts=np.array([(px*(W2-1),py*(H2-1)) for px,py in TOPS[name]],np.int32)
    T=np.zeros((H2,W2),np.uint8); cv2.fillPoly(T,[pts],255,lineType=cv2.LINE_AA)
    A2=cv2.resize(rgba[...,3],(W2,H2),interpolation=cv2.INTER_LINEAR)/255
    T=(T/255.0)*(A2>0.6)
    if T.sum()<20: return rgba
    sk=max(0.6,w/260)*K
    dist=cv2.distanceTransform((T>0.5).astype(np.uint8),cv2.DIST_L2,3)
    ys_=np.linspace(0,1,H2)[:,None]
    dens=fnoise(H2,W2,((10*sk,1.0),(4*sk,0.4)),seed=seed)
    dens=np.clip(0.55*dens+0.35*(1-ys_)+amount-0.45,0,1)*sstep(0,3*sk,dist)
    g=fnoise(H2,W2,((0.6*K,1.0),),seed=seed+5)
    grains=sstep(0.62,0.72,g)*dens
    cov=np.clip(0.42*dens+0.45*grains,0,0.8)*T
    down=lambda m: cv2.resize(m.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)
    cov=down(cov)
    snow=np.array([236,238,249])[None,None,:]+r_.normal(0,1.5,(h,w,1))
    o=rgba.astype(float).copy()
    o[...,:3]=o[...,:3]*(1-cov[...,None])+snow*cov[...,None]
    return np.clip(o,0,255)

TOPS['UNO_HD']=TOPS['UNO_R']; TOPS['DS_HD']=TOPS['DS_A']
placed=json.load(open(SC+'v6/placed2.json'))
for p in sorted([q for q in placed if q['name'] not in ('MIC-780_V','AIR_L','UNO_HD')],key=lambda p:p['Y'],reverse=True):
    hull=cv2.convexHull(np.array(p['hull'],np.float32)).astype(np.float32)
    hm=np.zeros((H,W),np.float32); cv2.fillPoly(hm,[np.round(hull*4).astype(np.int32)],1.0,lineType=cv2.LINE_AA,shift=2)
    a=Image.open(SC+'v6/ph_'+p['name']+'.png'); pa=np.asarray(a).astype(np.float32)
    if p['name'] in TOPS: pa=snow_top(pa,p['name'],0.10,pa.shape[1]/400,seed=sum(map(ord,p['name']))).astype(np.float32)
    px,py,w,h=p['photo']
    sub=canvas[py:py+h,px:px+w]; al=pa[...,3:4]/255
    canvas[py:py+h,px:px+w]=sub*(1-al)+pa[...,:3]*al
    pm=np.zeros((H,W),np.float32); pm[py:py+h,px:px+w]=pa[...,3]/255
    hmd=hm.copy()
    for k in range(1,5): hmd=np.maximum(hmd,np.roll(hm,k,axis=0))
    occ=hmd*aB*pm
    canvas=canvas*(1-occ[...,None])+B*occ[...,None]
Image.fromarray(np.clip(canvas,0,255).astype(np.uint8)).save(sys.argv[1])
