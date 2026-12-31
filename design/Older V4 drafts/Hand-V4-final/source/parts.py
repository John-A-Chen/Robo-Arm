"""Finger and thumb parts for V4-final, written as STEP into v4f/step. Index and ring keep John's parts."""
import sys,json,math,numpy as np,gmsh; sys.path.insert(0,"v4f"); from common import *
G="C:/Users/John/Documents/GitHub/Robo-Arm/cad/One-finger test/step/"; L=json.load(open("v4f/links.json"))
gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); o=gmsh.model.occ
def cyl(x,y,r,z0,z1): return (3,o.addCylinder(x,y,z0,0,0,z1-z0,r))
def box(x0,x1,y0,y1,z0,z1): return (3,o.addBox(x0,y0,z0,x1-x0,y1-y0,z1-z0))
def prism(pts,z0,z1):
    p=[o.addPoint(x,y,z0) for x,y in pts]; s=o.addPlaneSurface([o.addCurveLoop([o.addLine(p[i-1],p[i]) for i in range(len(p))])])
    return next(q for q in o.extrude([(2,s)],0,0,z1-z0) if q[0]==3)
def one(out):
    v=[q for q in out[0] if q[0]==3]; assert len(v)==1,("solids",len(v)); return v[0]
def fuse(v,*w): return one(o.fuse([v],list(w)))
def cut(v,*w): return one(o.cut([v],list(w)))
def load(n): return [q for q in o.importShapes(G+n+".STEP") if q[0]==3][0]
def save(n,v):
    o.synchronize(); assert len(gmsh.model.getEntities(3))==1,(n,len(gmsh.model.getEntities(3))); m=o.getMass(*v); gmsh.write(f"v4f/step/{n}.step"); gmsh.clear(); print(n,"%.0f mm3"%m,flush=True)
def zr(v):
    o.synchronize(); b=gmsh.model.getBoundingBox(*v); return b[2],b[5]
def redrill(v,f,holes):
    """scale a part in x by f, then put every hole back round and in the right place. holes: (old x, y, r, new x)"""
    z0,z1=zr(v); o.dilate([v],0,0,0,f,1,1)
    fill=[cyl(x*f,y,r*max(f,1)+.15,z0,z1) for x,y,r,_ in holes]+[cyl(nx,y,r+1.6,z0,z1) for x,y,r,nx in holes]
    v=fuse(v,*fill); return cut(v,*[cyl(nx,y,r,z0-1,z1+1) for x,y,r,nx in holes])
def stretch(v,at,d):
    """move everything beyond x=at by d, keeping both ends and their holes exactly"""
    z0,z1=zr(v); b=lambda a,c:box(a,c,-60,60,z0-1,z1+1)
    a0=o.copy([v]); a1=o.copy([v])
    left=one(o.intersect(a0,[b(-60,at)])); right=one(o.intersect(a1,[b(at if d>0 else at-d,90)])); o.translate([right],d,0,0)
    if d>0:
        r=(2,o.addRectangle(0,-60,z0-1,120,z1-z0+2)); o.rotate([r],0,0,z0-1,1,0,0,0)
        p=[o.addPoint(at,y,z) for y,z in((-60,z0-1),(60,z0-1),(60,z1+1),(-60,z1+1))]; s=o.addPlaneSurface([o.addCurveLoop([o.addLine(p[i-1],p[i]) for i in range(4)])])
        o.remove([r],recursive=True)
        face=[q for q in o.intersect(o.copy([v]),[(2,s)],removeTool=True)[0] if q[0]==2]
        slab=[q for q in o.extrude(face,d,0,0) if q[0]==3]; o.remove([v],recursive=True)
        return one(o.fuse([left],slab+[right]))
    o.remove([v],recursive=True); return one(o.fuse([left],[right]))
# ---- little finger: John's first bone scaled to 30.1, holes redrilled
f=30.1/P0
for side,name in(("L","Left"),("R","Right")):
    v=load("First Bone Plate "+name)
    save("LittlePlate"+side,redrill(v,f,[(0,0,2.04,0),(35.79,-6.25,.76,30.1-1.79),(-5.06,10.37,1.5,-5.06),(P0,0,1.6,30.1),(12,9.8,1.3,12*f),(19.5,9.4,1.3,19.5*f)]))
v=load("First Bone Spacer"); o.dilate([v],0,0,0,f,1,1); save("LittleSpacer",v)
for who,d in(("Little",18.15-22.14),("Middle",26.1-22.14)):
    for side,name in(("L","Left"),("R","Right")): save(f"{who}Mid{side}",stretch(load("Middle Bone Plate "+name),11.,d))
v=load("Fingertip"); save("MiddleTip",stretch(v,9.,25.2-20.2))
for n,src,old,new,r in(("LittleLinkPIP","LinkPIP",35.5,L["little"][0],1.06),("MiddleLinkDIP","LinkDIP",19.2,L["middle"][1],.8),("LittleLinkDIP","LinkDIP",19.2,L["little"][1],.8),("ThumbLink","LinkPIP",35.5,L["thumb"][0],1.06)):
    save(n,redrill(load(src),new/old,[(0,0,r,0),(old,0,r,new)]))
# ---- thumb: new short proximal plates, spacer and end piece
def plate(z0,z1):
    v=fuse(prism([(0,-5.5),(26,-6.5),(26,6.5),(-5.06,14.4),(-9.06,10.37),(-5.5,0)],z0,z1),cyl(0,0,5.5,z0,z1),cyl(ROD[0],ROD[1],4.03,z0,z1),cyl(26,0,6.5,z0,z1))
    return cut(v,cyl(0,0,2.04,-9,9),cyl(ROD[0],ROD[1],1.53,-9,9),cyl(26,0,1.53,-9,9),cyl(7,7,1.3,-9,9),cyl(11,7.6,1.3,-9,9))
save("ThumbPlateL",plate(-5.1,-2.2)); save("ThumbPlateR",plate(2.2,5.1))
v=prism([(5,2.6),(13,6.4),(13,9.4),(5,11.2)],-2.2,2.2); save("ThumbSpacer",cut(v,cyl(7,7,1.05,-3,3),cyl(11,7.6,1.05,-3,3)))
def tip():
    B=(-5.766,2.777); legs=[]
    for a,b in((-8.45,-5.5),(5.5,8.45)): legs+=[cyl(0,0,6.9,a,b),cyl(*B,3.54,a,b),box(-5.8,14.4,-3,5.9,a,b)]
    v=fuse(*legs,box(7.4,15.4,-5.9,5.9,-8.45,8.45),(3,o.addSphere(18.4,-1,0,8.6)))
    return cut(v,cyl(0,0,1.53,-10,10),cyl(*B,1.03,-10,10))
save("ThumbTipBlank",tip())
