import numpy as np, cv2, json, math, sys
from PIL import Image
SC='/tmp/claude-0/s/893935002726/scratchpad/'
RW,RH=1600,2000
F=1600.0; HC=0.9; YH=1450.0          # focal (px), camera height (m), horizon row
def proj(X,Y,Z):                      # camera at (0,0,HC) looking +Y
    return 800+F*X/Y, YH+F*(HC-Z)/Y
def ground_at(x,y):                   # image px -> ground point
    Y=F*HC/(y-YH); return (x-800)*Y/F, Y
K=2.0                                 # prop scale
# photo, front-face share of silhouette width, which way the front faces, dims (W front, D depth, H) metres
PRODS={
 'AIR_L':     dict(rho=0.75,face=+1,W=0.20,D=0.17,H=0.065),
 'UNO_R':     dict(rho=0.73,face=+1,W=0.215,D=0.155,H=0.07),
 'UNO_HD':    dict(rho=0.74,face=+1,W=0.215,D=0.155,H=0.07),
 'EPC_HD':    dict(rho=0.70,face=+1,W=0.22,D=0.20,H=0.045),
 'ARK-1252_S':dict(rho=0.47,face=-1,W=0.072,D=0.13,H=0.20),
 'MIC-780_V': dict(rho=0.47,face=-1,W=0.10,D=0.24,H=0.20),
 'DS_A':      dict(rho=0.82,face=-1,W=0.20,D=0.19,H=0.03),
 'DS_HD':     dict(rho=0.82,face=-1,W=0.20,D=0.19,H=0.03),
}
LAYOUT=json.load(open(SC+'v6/layout.json'))
def corners(cx,cy,W,D,H,th):
    c,s=math.cos(th),math.sin(th); out=[]
    for lx in (-W/2,W/2):
        for ly in (-D/2,D/2):
            for z in (0,H):
                out.append((cx+c*lx-s*ly, cy+s*lx+c*ly, z, ly))
    return out
def hull_info(cx,cy,W,D,H,th):
    P=[(proj(x,y,z),ly) for x,y,z,ly in corners(cx,cy,W,D,H,th)]
    xs=[p[0][0] for p in P]; ys=[p[0][1] for p in P]
    fr=[p[0][0] for p in P if p[1]<0]
    return (min(xs),min(ys),max(xs),max(ys)), (max(fr)-min(fr))/(max(xs)-min(xs)), np.array([p[0] for p in P])
def photo_bbox(name):
    a=np.asarray(Image.open(SC+'prod/'+name+'.png').convert('RGBA'))[...,3].astype(float)
    a=np.clip((a-70)/185,0,1) if name not in ('ARK-1252_S','UNO_HD','DS_HD') else a/255
    ys,xs=np.where(a>0.5); return xs.max()-xs.min(), ys.max()-ys.min()
placed=[]
for it in LAYOUT:
    p=PRODS[it['p']]; W,D,H=p['W']*K,p['D']*K,p['H']*K
    X,Y=ground_at(it['x'],it['y']); Y+=D/2          # footprint centre behind its front point
    # yaw: match the share of front face in the photo
    best=None
    for deg in np.arange(5,85,0.5):
        th=math.radians(deg)*p['face']
        bb,fr,_=hull_info(X,Y,W,D,H,th)
        if best is None or abs(fr-p['rho'])<best[0]: best=(abs(fr-p['rho']),th)
    th=best[1]
    pw,ph=photo_bbox(it['p'])
    lo,hi=H*0.2,H*4
    for _ in range(40):                              # height so the box silhouette has the photo's aspect
        m=(lo+hi)/2; bb,_,_=hull_info(X,Y,W,D,m,th)
        if (bb[3]-bb[1])/(bb[2]-bb[0])>ph/pw: hi=m
        else: lo=m
    H=float(np.clip((lo+hi)/2,0.75*p['H']*K,1.4*p['H']*K)); bb,fr,pts=hull_info(X,Y,W,D,H,th)
    placed.append(dict(name=it['p'],X=X,Y=Y,W=W,D=D,H=H,th=th,bb=bb,fr=fr,hull=pts.tolist(),drift=min(0.04,0.33*H)))
    print(it['p'],'yaw %.1f'%math.degrees(th),'H %.3f'%H,'bb',[round(v) for v in bb],'fr %.2f'%fr)
json.dump(placed,open(SC+'v6/placed.json','w'))
