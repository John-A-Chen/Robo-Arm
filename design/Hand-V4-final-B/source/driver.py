# Can a 2 mm ball-end driver reach the four M2 horn screws from the fingertip end, past palm and thumb base?
import gmsh,math,sys; sys.path.insert(0,"v4g"); from common import PIVOT,XH
gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); o=gmsh.model.occ
palm=[q for q in o.importShapes("v4g/palm.step") if q[0]==3]; base=[q for q in o.importShapes("v4g/thumb.step") if q[0]==3]; o.translate(base,*PIVOT)
py,pz=PIVOT[1],PIVOT[2]; q=4.243
for sy in(1,-1):
  for sz in(1,-1):
    y,z=py+sy*q,pz+sz*q; end=4.1 if sy<0 else 17.4; x0=XH+4.2; dy=(end-y)/(-8.7-x0); L=12-x0
    d=[(3,o.addCylinder(x0,y,z,L,L*dy,0,1.1))]; o.synchronize(); out=[]
    for n,v in(("palm",palm),("thumb base",base)):
        I=[r for r in o.intersect(o.copy(d),o.copy(v),removeObject=True,removeTool=True)[0] if r[0]==3]
        out.append(n+": "+(", ".join("x %.0f y %.1f %.1f mm3"%(o.getCenterOfMass(*r)[0],o.getCenterOfMass(*r)[1],o.getMass(*r)) for r in I if o.getMass(*r)>.02) or "clear")); o.remove(I,recursive=True)
    o.remove(d,recursive=True); print("screw y %.1f z %.1f, lean %.1f deg |"%(y,z,math.degrees(math.atan(dy)))," | ".join(out))
