"""Find the pinch pose, then cut matching flats on the thumb and index ends so they meet squarely."""
import sys,json,math,numpy as np,gmsh; sys.path.insert(0,"v4g"); from model import *
from scipy.spatial import cKDTree
tri=np.load("v4g/mesh/IndexTip.npy").astype(float); rng=np.random.RandomState(0)
u=rng.rand(len(tri),40,2); flip=u.sum(-1)>1; u[flip]=1-u[flip]
pts=(tri[:,None,0]+u[...,:1]*(tri[:,None,1]-tri[:,None,0])+u[...,1:]*(tri[:,None,2]-tri[:,None,0])).reshape(-1,3); tree=cKDTree(pts)
S0=np.array([18.4,-1,0,1.]); best=(1e9,)
IC={c:dict(finger("index",c))["IndexTip"] for c in np.arange(30,44.1,1.)}
for tc in np.arange(8,32.1,1.):
    base=dict(thumb(tc,0))["ThumbTip"]; rel=np.linalg.inv(thumb_frame(0))@base
    for roll in np.arange(68,94.1,.5):
        M=thumb_frame(roll)@rel; s=(M@S0)[:3]
        for ic,I in IC.items():
            si=(np.linalg.inv(I)@np.r_[s,1])[:3]; d,i=tree.query(si); p=pts[i]; nw=I[:3,:3]@(p-si); nw/=np.linalg.norm(nw); nt=M[:3,:3].T@nw
            ang=math.degrees(math.acos(max(-1,min(1,float(M[:3,0]@I[:3,0])))))
            w=(I@np.r_[p,1])[:3]
            cost=abs(d-6.4)+.3*max(0,11-p[0])+.3*max(0,p[1]+3)+3*max(0,.35-nt[0])+3*max(0,.3+nt[1])+.25*abs(w[1]-FY["index"])+.02*max(0,95-ang)+.03*max(0,ang-125)+.02*max(0,14-tc)+.04*max(0,ic-38)
            if cost<best[0]: best=(cost,float(tc),float(roll),float(ic),float(d),p,si,ang,w)
cost,tc,roll,ic,d,p,si,ang,w=best
print("pinch: thumb curl %g, roll %g, index curl %g | centre to index surface %.2f | distal axes %.0f deg | contact at y %.1f (index centre 21.5) | index contact point"%(tc,roll,ic,d,ang,w[1]),p.round(1))
I=IC[ic]; base=dict(thumb(tc,0))["ThumbTip"]; M=thumb_frame(roll)@np.linalg.inv(thumb_frame(0))@base; s=(M@S0)[:3]
pw=(I@np.r_[p,1])[:3]; n=(pw-s)/np.linalg.norm(pw-s)
gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); o=gmsh.model.occ
def halfspace(point,normal):
    b=(3,o.addBox(0,-30,-30,60,60,60)); x=np.array([1.,0,0]); ax=np.cross(x,normal); a=math.atan2(np.linalg.norm(ax),float(x@normal))
    if np.linalg.norm(ax)>1e-9: ax/=np.linalg.norm(ax); o.rotate([b],0,0,0,*ax,a)
    o.translate([b],*point); return b
def cutpart(src,dst,dist_,sign):
    A_=M if src=="ThumbTipBlank" else I; inv=np.linalg.inv(A_)
    pl=s+n*dist_; lp=(inv@np.r_[pl,1])[:3]; ln=A_[:3,:3].T@(n*sign)
    gmsh.clear(); v=[q for q in o.importShapes(f"v4g/step/{src}.step" if src!="Fingertip" else "C:/Users/John/Documents/GitHub/Robo-Arm/cad/One-finger test/step/Fingertip.STEP") if q[0]==3]
    m0=sum(o.getMass(*q) for q in v)
    tool=halfspace(lp,ln) if sign>0 else (3,o.addCylinder(*lp,*(ln*12),6.5))
    if False:   # only a disc round the contact, so nothing else on that side of the tip is trimmed
        pass
    r=[q for q in o.cut(v,[tool])[0] if q[0]==3]; assert len(r)==1,len(r)
    m1=o.getMass(*r[0]); o.synchronize(); gmsh.write(f"v4g/step/{dst}.step"); print(dst,"removed %.0f mm3"%(m0-m1))
cutpart("ThumbTipBlank","ThumbTip",7.4,1)      # thumb: keep the side nearer its own centre
cutpart("Fingertip","IndexTip",7.55,-1)        # index: keep the side away from the thumb
json.dump(dict(thumb_curl=tc,roll=roll,index_curl=ic,normal=n.tolist()),open("v4g/pinch.json","w"))
