"""Generate independent solids in mm. Carrier local origin is the roll pivot. V4Tip origin is IP."""
import gmsh as g,numpy as np,math,sys,json
from pathlib import Path
o=g.model.occ
def box(x,X,y,Y,z,Z):return (3,o.addBox(x,y,z,X-x,Y-y,Z-z))
def rod(p,q,r):return (3,o.addCylinder(*p,*(np.array(q)-p),r))
def cyl(x,y,z,Z,r):return rod([x,y,z],[x,y,Z],r)
def prism(p,z,Z,axis=2):
 co=lambda a,b,c:([a,b,c] if axis==2 else [c,a,b] if axis==0 else [a,c,b])
 pts=[o.addPoint(*co(*v,z)) for v in p]
 face=o.addPlaneSurface([o.addCurveLoop([o.addLine(pts[i-1],pt) for i,pt in enumerate(pts)])])
 return next(q for q in o.extrude([(2,face)],*co(0,0,Z-z)) if q[0]==3)
def update(a): 
 a=[v for v in a[0] if v[0]==3]
 assert len(a)==1,a
 return a[0]
def fuse(*vs):return update(o.fuse([vs[0]],list(vs[1:])))
def cut(v,*tools):return update(o.cut([v],list(tools)))
def load(path):return o.importShapes(str(path))[0]
def write(n,v):
 o.synchronize();assert len(g.model.getEntities(3))==1
 print(n,round(o.getMass(*v),3),flush=True)
 g.write('cad/'+n+'.step')
 g.clear()
def mesh(n,path=None,size=3):
 v=load(path or 'cad/'+n+'.step')
 o.synchronize()
 for k,val in [('Mesh.MeshSizeMax',size),('Mesh.MeshSizeFromCurvature',42),('Mesh.MeshSizeMin',.12),('Mesh.Algorithm',6),('Mesh.MeshSizeExtendFromBoundary',0)]:g.option.setNumber(k,val)
 g.model.mesh.generate(2);t,c,_=g.model.mesh.getNodes();ix=np.zeros(int(t.max())+1,int);ix[t.astype(int)]=np.arange(len(t));X=c.reshape(-1,3)
 t=X[ix[g.model.mesh.getElementsByType(2)[1].astype(int)]].reshape(-1,3,3)
 np.save(f'inputs/{n}.npy',t.astype('f4'));print(n,len(t),flush=True);g.clear()
def tip():
 # Fork straddles the actual 10.2 mm proximal plates. Two separate pin centres.
 legs=[]
 for a,b in [(-8.45,-5.5),(5.5,8.45)]:
  legs+=[cyl(0,0,a,b,6.9),cyl(-5.766,2.777,a,b,3.54),box(-5.8,18,-3,5.9,a,b)]
 v=fuse(*legs,box(11,19,-5.9,5.9,-8.45,8.45),(3,o.addSphere(22,-1,0,8.6)))
 v=cut(v,cyl(0,0,-10,10,1.53),cyl(-5.766,2.777,-10,10,1.03))
 return v
def carrier(des):
 x,r,b=des; b=math.radians(b)
 def pt(u,v):return (x+72+math.cos(b)*u-math.sin(b)*v,r+math.sin(b)*u+math.cos(b)*v)
 p=pt(0,0);rear=pt(-50.04,9);a=pt(-2.45,-7.3)
 # cheeks clear the housing and use actual first-bone plate spacing
 ribs=[]
 for z,Z in [(-13.4,-9.8),(9.8,13.4)]:
  verts=[(-24.5,-8),(9.5,-8),(9.5,20),pt(-6,-14),pt(2,-11),pt(6,-4),pt(-1,7),pt(-42,19),pt(-56,18),(-24.5,19)]
  ribs+=[prism(verts,z,Z),cyl(*p,z,Z,8.5)]
 for z,Z in [(-10,-5.5),(5.5,10)]:
  ribs+=[cyl(*p,z,Z,8.5),cyl(*a,z,Z,3.4)]
 ribs.extend([box(-24.5,-20,-8,11,-13.4,13.4),box(4.5,9.5,-8,10,-13.4,13.4),box(-22,7,8,12,-13.4,13.4)])
 v=fuse(*ribs)
 tools=[cyl(*p,-17,17,2.04),cyl(*a,-17,17,1.03),cyl(*rear,-17,17,2.05),rod([3,0,0],[12,0,0],2.52)]
 for y in [-4.243,4.243]:
  for z in [-4.243,4.243]:tools.append(rod([-27,y,z],[-18,y,z],1.15))
 # trim the inside edges which used to sweep into the heel
 for sign in [-1,1]:
  tools.append(prism([(-11,sign*6.9),(-11,sign*17),(-.9,sign*17)],-26,10,0))
 return cut(v,*tools)
def start():
 g.initialize();g.option.setNumber('General.Terminal',0);g.option.setNumber('General.NumThreads',2)
if __name__=='__main__':
 start()
 des=[-28,49,16];Path('results/geometry.json').write_text(json.dumps(des))
 write('V4Tip',tip());mesh('V4Tip',size=2)
 write('Carrier',carrier(des));mesh('Carrier')
 g.finalize()
