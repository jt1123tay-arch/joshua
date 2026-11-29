"""Make a copy that renders like PowerPoint on open: autofit is not recomputed, so
normAutofit without fontScale = 100%, normAutofit with fontScale = stored scale applied, spAutoFit = stored box."""
import sys, zipfile, re, shutil
from lxml import etree
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
src, dst = sys.argv[1], sys.argv[2]
zin=zipfile.ZipFile(src); zout=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)
stats={'norm':0,'scaled':0,'sp':0}
for item in zin.infolist():
    data=zin.read(item.filename)
    if re.match(r'ppt/slides/slide\d+\.xml$', item.filename):
        root=etree.fromstring(data)
        for bp in root.iter(A+'bodyPr'):
            for na in bp.findall(A+'normAutofit'):
                fs=na.get('fontScale'); bp.remove(na); etree.SubElement(bp, A+'noAutofit')
                if fs:
                    stats['scaled']+=1; f=int(fs)/100000
                    for r in bp.getparent().iter(A+'rPr', A+'endParaRPr', A+'defRPr'):
                        if r.get('sz'): r.set('sz', str(int(int(r.get('sz'))*f)))
                else: stats['norm']+=1
            for sa in bp.findall(A+'spAutoFit'):
                bp.remove(sa); etree.SubElement(bp, A+'noAutofit'); stats['sp']+=1
        data=etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    zout.writestr(item, data)
zout.close(); print(stats)
