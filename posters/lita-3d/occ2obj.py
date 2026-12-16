import sys, time
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
t=time.time()
r=STEPControl_Reader(); st=r.ReadFile(sys.argv[1]); print('read',st,round(time.time()-t,1),flush=True)
r.TransferRoots(); shape=r.OneShape(); print('transfer',round(time.time()-t,1),flush=True)
b=Bnd_Box(); BRepBndLib.Add_s(shape,b); print('bbox',[round(v,1) for v in (b.CornerMin().X(),b.CornerMin().Y(),b.CornerMin().Z(),b.CornerMax().X(),b.CornerMax().Y(),b.CornerMax().Z())],flush=True)
BRepMesh_IncrementalMesh(shape,0.15,False,0.35,True); print('mesh',round(time.time()-t,1),flush=True)
out=open(sys.argv[2],'w'); vi=1; nt=0
ex=TopExp_Explorer(shape,TopAbs_FACE)
while ex.More():
    f=TopoDS.Face(ex.Current()) if hasattr(TopoDS,'Face') else TopoDS.Face_s(ex.Current()); loc=TopLoc_Location()
    tri=BRep_Tool.Triangulation_s(f,loc)
    if tri is not None:
        tr=loc.Transformation(); rev=f.Orientation()==TopAbs_REVERSED
        n=tri.NbNodes()
        for i in range(1,n+1):
            p=tri.Node(i).Transformed(tr); out.write(f'v {p.X():.3f} {p.Y():.3f} {p.Z():.3f}\n')
        for i in range(1,tri.NbTriangles()+1):
            a,b_,c=tri.Triangle(i).Get()
            if rev: b_,c=c,b_
            out.write(f'f {vi+a-1} {vi+b_-1} {vi+c-1}\n'); nt+=1
        vi+=n
    ex.Next()
out.close(); print('tris',nt,'time',round(time.time()-t,1),flush=True)
