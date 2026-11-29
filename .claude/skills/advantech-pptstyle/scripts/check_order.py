"""Check child order of a:spPr / a:ln / p:spPr against the DrawingML schema sequence."""
import sys, zipfile, re
from lxml import etree
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
P='{http://schemas.openxmlformats.org/presentationml/2006/main}'
SPPR=['xfrm','custGeom','prstGeom','noFill','solidFill','gradFill','blipFill','pattFill','grpFill','ln','effectLst','effectDag','scene3d','sp3d','extLst']
RANK={k:i for i,k in enumerate(SPPR)}
GEOM={'custGeom':2,'prstGeom':2}; FILL={'noFill':3,'solidFill':3,'gradFill':3,'blipFill':3,'pattFill':3,'grpFill':3}
def rank(tag):
    t=tag.split('}')[1]
    if t in GEOM: return 1.5
    if t in FILL: return 3
    return RANK.get(t, 99)
LNORD={'noFill':0,'solidFill':0,'gradFill':0,'pattFill':0,'prstDash':1,'custDash':1,'round':2,'bevel':2,'miter':2,'headEnd':3,'tailEnd':4,'extLst':5}
z=zipfile.ZipFile(sys.argv[1]); bad=0
for n in sorted(z.namelist()):
    if not re.match(r'ppt/(slides|slideLayouts|slideMasters)/[^/]+\.xml$', n): continue
    root=etree.fromstring(z.read(n))
    for sp in root.iter(P+'spPr', A+'spPr'):
        r=[rank(c.tag) for c in sp if isinstance(c.tag,str)]
        if r!=sorted(r):
            bad+=1; nm=sp.getparent().find('.//'+P+'cNvPr'); print('BAD spPr', n, nm.get('name') if nm is not None else '?', [c.tag.split('}')[1] for c in sp])
    for ln in root.iter(A+'ln'):
        r=[LNORD.get(c.tag.split('}')[1],9) for c in ln if isinstance(c.tag,str)]
        if r!=sorted(r): bad+=1; print('BAD ln', n, [c.tag.split('}')[1] for c in ln])
print('problems:', bad)
