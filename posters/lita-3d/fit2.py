import numpy as np, cv2, json
from PIL import Image
SC='/tmp/claude-0/s/893935002726/scratchpad/'
exec(open(SC+'v6/scene.py').read().split("K=")[0])
placed=json.load(open(SC+'v6/placed.json'))
out=[]
for p in placed:
    a=Image.open(SC+'prod/'+p['name']+'.png').convert('RGBA'); arr=np.asarray(a).astype(np.float32)
    if p['name'] not in ('ARK-1252_S','UNO_HD','DS_HD'): arr[...,3]=np.clip((arr[...,3]-70)/185*255,0,255)
    al=arr[...,3]/255; e=max(1,int(round(min(arr.shape[:2])/250)))
    al=cv2.erode(al,np.ones((2*e+1,2*e+1),np.uint8)); arr[...,3]=al*255
    a=Image.fromarray(arr.astype(np.uint8),'RGBA'); a=a.crop(a.getchannel('A').point(lambda v:255 if v>128 else 0).getbbox())
    x0,y0,x1,y1=p['bb']; w=int(round(x1-x0)); h=round(a.height*w/a.width)
    a=a.resize((w,h),Image.LANCZOS); a.save(SC+'v6/ph_'+p['name']+'.png')
    px,py=int(round(x0)),int(round(y1-h))
    A=np.asarray(a)[...,3]>128
    cols=np.where(A.any(0))[0]; bot=np.array([h-1-np.argmax(A[::-1,c]) for c in cols])
    k=max(2,len(cols)//60)
    il=k; ir=len(cols)-1-k; ifr=int(np.argmax(bot))
    pts=[(px+cols[i],py+bot[i]+0.5) for i in (il,ifr,ir)]
    G=[ground_at(x,y) for x,y in pts]
    Gl,Gf,Gr=[np.array(g) for g in G]; Gb=Gl+Gr-Gf
    cen=(Gf+Gr+Gb+Gl)/4
    foot=[(g+(cen-g)/np.linalg.norm(cen-g)*0.012).tolist() for g in (Gf,Gr,Gb,Gl)]
    top=py+np.where(A.any(1))[0].min()
    lo,hi=0.01,2.0
    for _ in range(50):
        m=(lo+hi)/2; ys=[proj(X,Y,m)[1] for X,Y in foot]
        if min(ys)<top: hi=m
        else: lo=m
    H=(lo+hi)/2*0.96
    hull=[proj(X,Y,z) for X,Y in foot for z in (0,H)]
    out.append(dict(name=p['name'],foot=foot,H=H,hull=hull,photo=[px,py,w,h],drift=min(0.04,0.3*H),Y=float(np.mean([f[1] for f in foot]))))
    d1=np.linalg.norm(Gr-Gf); d2=np.linalg.norm(Gl-Gf)
    print(p['name'],'edges %.2f x %.2f m'%(d1,d2),'H %.3f'%H)
json.dump(out,open(SC+'v6/placed2.json','w'))
