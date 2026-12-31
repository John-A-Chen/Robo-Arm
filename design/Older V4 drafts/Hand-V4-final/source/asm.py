"""Write the whole hand as STEP in the open and pinch poses, with a CSV naming the bodies in export order."""
import sys,json,csv,numpy as np,gmsh; sys.path.insert(0,"v4f"); from model import *; from mesh import F
OUT=sys.argv[1]; P=json.load(open("v4f/pinch.json"))
gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); o=gmsh.model.occ
def place(v,M): o.affineTransform(v,list(M[:3].ravel())); return v
for name,curls,roll,tc in(("open",dict(index=5,middle=5,ring=5,little=5),0,5),("pinch",dict(index=P["index_curl"],middle=8,ring=10,little=12),P["roll"],P["thumb_curl"])):
    gmsh.clear(); rows=[]
    lst=[("Palm",np.eye(4),"palm"),("WristDisc",np.eye(4),"wrist")]
    for f,c in curls.items(): lst+=[(n,M,f) for n,M in finger(f,c)]
    lst+=[(n,M,"thumb") for n,M in thumb(tc,roll)]
    def add(v,n,g):
        for q in v:
            if q[0]==3: rows.append((len(rows)+1,g,n,round(o.getMass(*q),1)))
    for n,M,g in lst: add(place([q for q in o.importShapes(F[n]) if q[0]==3],M),n,g)
    x,y,z=XH,PIVOT[1],PIVOT[2]; add([(3,o.addBox(x-26,y-24.5,z-10,23,34,20))],"Servo envelope","thumb")
    o.synchronize(); gmsh.write(f"{OUT}/Hand-V4-final-{name}.step")
    with open(f"{OUT}/Hand-V4-final-{name}.csv","w",newline="") as fh: w=csv.writer(fh); w.writerow(["body","group","part","volume mm3"]); w.writerows(rows)
    print(name,len(rows),"bodies",flush=True)
