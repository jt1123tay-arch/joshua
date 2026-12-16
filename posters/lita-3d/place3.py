import json, math, numpy as np
ptsY=np.array([6.92,4.65,2.69]); ptsX=np.array([-0.757,-0.06,-0.118]); cf=np.polyfit(ptsY,ptsX,2)
px=lambda Y: float(np.polyval(cf,Y))
YAW=35
items=[
 # name, side, Y (footprint centre depth, m), lateral offset from path centre (m)
 ('EPC','L',5.95,1.20),('UNO','L',4.35,1.12),('AIR','L',3.05,0.98),
 ('ARK','R',6.00,0.82),('MIC','R',4.40,0.98),('DS','R',3.10,1.02)]
out=[]
for n,side,Y,off in items:
    X=px(Y)+(-off if side=='L' else off); th=math.radians(YAW if side=='L' else -YAW)
    out.append(dict(name=n,X=X,Y=Y,th=th))
    print(n,'X %.2f Y %.2f yaw %.0f'%(X,Y,math.degrees(th)))
json.dump(out,open('placed3.json','w'),indent=1)
