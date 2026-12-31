"""Exact solid distances. usage: clash.py t <thumb curl> <roll> [index curl]  |  clash.py f <finger> <curl>"""
import sys,math,numpy as np,gmsh; sys.path.insert(0,"v4f"); from model import *
from mesh import F
gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); gmsh.option.setNumber("General.NumThreads",1); o=gmsh.model.occ
def place(v,M): o.affineTransform(v,list(M[:3].ravel())); return v
def imp(n): return [q for q in o.importShapes(F[n]) if q[0]==3]
def box(M,x,y,z,dx,dy,dz): return place([(3,o.addBox(x,y,z,dx,dy,dz))],M)
def build(lst):
    d={}
    for n,M in lst:
        d[n]=place(imp(n),M)
        if n=="Housing":
            for k,b in BOXES.items(): d[k]=box(M,*b)
    return d
def chk(X,Y,lim,skip=lambda a,b:False):
    for a,va in X.items():
        for b,vb in Y.items():
            if skip(a,b): continue
            bb=lambda v:np.array([o.getBoundingBox(*q) for q in v]); p,q=bb(va),bb(vb)
            if (p[:,:3].min(0)-q[:,3:].max(0)>lim).any() or (q[:,:3].min(0)-p[:,3:].max(0)>lim).any(): continue
            d=min(o.getDistance(3,i[1],3,j[1])[0] for i in va for j in vb)
            if d<lim:
                V=0; where=""
                if d<1e-4:
                    I=[r for r in o.intersect(va,vb,removeObject=False,removeTool=False)[0] if r[0]==3]; V=sum(abs(o.getMass(*r)) for r in I)
                    if I and V>.05: z=o.getBoundingBox(*I[0]); where=" at x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f"%(z[0],z[3],z[1],z[4],z[2],z[5])
                print(("HIT " if V>.05 else "near"),a,"/",b,"%.2f"%d,("%.1f mm3"%V if V>.05 else ""),where,flush=True)
JOINT={("PlateL","MidL"),("PlateL","MidR"),("PlateR","MidL"),("PlateR","MidR"),("MidL","Tip"),("MidR","Tip")}
ACTP={"Housing","Lid","Eye","MotorEnd","Plug"}
def servo():
    x=XH; y,z=PIVOT[1],PIVOT[2]; return {"Servo":[(3,o.addBox(x-26,y-24.5,z-10,23,34,20))],"Horn":[(3,o.addCylinder(x-3,y,z,3,0,0,8))],"Pin":[(3,o.addCylinder(-63.5,y,z,6.5,0,0,1.7))]}
if __name__=="__main__":
    base={"Palm":imp("Palm")}
    if sys.argv[1]=="f":
        f,c=sys.argv[2],float(sys.argv[3]); d=build(finger(f,c)); chk(d,base|{"WristDisc":imp("WristDisc")},.4)
        chk(d,d,.05,lambda a,b:a>=b or (a in ACTP and b in ACTP))
    else:
        c,roll=float(sys.argv[2]),float(sys.argv[3]); ic=float(sys.argv[4]) if len(sys.argv)>4 else 0
        t=build(thumb(c,roll)); sv=servo(); chk(t,base|{"WristDisc":imp("WristDisc")},.6); chk(t,sv,.3,lambda a,b:a=="ThumbBase" and b in("Horn","Pin")); chk(sv,base,.05)
        chk(t,t,.05,lambda a,b:a>=b or (a in ACTP and b in ACTP))
        for f in("index","middle"): chk(t,{f+"."+k:v for k,v in build(finger(f,ic)).items()},.3)
