"""Motion calculator. mesh geometry in local component axes, right handed +X towards fingers."""
from legacy import *
import csv,json
from scipy.spatial import cKDTree
def base(r):
 return T(-72,18,-25)@R(-r,0)
def thumb(c,r,design,full=False):
 x,rad,pitch=design
 s=S[round(c*10)]
 G=base(r)@T(x+72,rad)@R(pitch)
 def at(a,p=(0,0)):return G@T(*p)@R(np.degrees(s[a]))
 d={n:part(n,at('a1')) for n in ['PlateL','PlateR','Spacer']}
 d['LinkPIP']=part('LinkPIP',at('lp',kin.A))
 ip=at('a2',s['P'])
 if full:
  d['Pad']=part('V4Tip',ip)
  d['Carrier']=part('Carrier',base(r))
 else:d['Pad']=ball(pts([22,-1,0],ip),8.6,ip)
 A=at('act',kin.T)@R(180,0)
 for n in ['Housing','Lid','Plug','MotorEnd']:d[n]=part(n,A)
 d['Eye']=part('Eye',A@T(s['stroke']))
 return d
def ball(c,r,M=None):
 return (fcl.CollisionObject(fcl.Sphere(r),fcl.Transform(np.array(c,dtype=float))),None,M,None,None)
def can(x,z,r=33):
 M=T(x,-10,z)@R(90,0)
 return (fcl.CollisionObject(fcl.Cylinder(r,114),fcl.Transform(M[:3,:3],M[:3,3])),None,M,None,None)
def vs(a,b,limit=1000):
 best=(limit,'','')
 for n,v in a.items():
  for k,w in b.items():
   d=dist(v,w)
   if d<best[0]:best=(d,n,k)
 return best
@lru_cache(None)
def digitTip(i,w):return make(i,w)["Tip"]
def approach(des,which='I',gap=0):
 # Find opposing normals at a controlled gap. Refine using triangle distance and reject back-of-pad contact.
 y=21.5 if which=='I' else 0
 cand=[]
 fixed={i:digitTip(i,which) for i in range(13,41)}
 for j in range(1,42):
  A=thumb(j,90,des)['Pad'][2];p=pts([22,-1,0],A);r=-p[2]-25
  if r<26:continue
  roll=round(np.degrees(np.arccos((y-18)/r)),1)
  if roll>129:continue
  th=thumb(j,roll,des)['Pad'];M=th[2];p=pts([22,-1,0],M);prev=100
  for i,a in fixed.items():
   g,q=dist(a,th,True)
   if g<gap+.1:break
   if g>gap+4:prev=g;continue
   # closest points from FCL mesh/sphere may be in different orders, take direction from pad centre to nearest mesh point
   pa=pts(q[0],a[2]);d=pa-p;d=d/np.linalg.norm(d)
   af=float(d@a[2][:3,1]);at=float(-d@M[:3,1])
   fwd=-d@a[2][:3,0];twd=d@M[:3,0]
   if abs(np.linalg.norm(pa-p)-8.6-g)>.02:raise ValueError(q);
   if min(fwd,twd)<-.40 or min(af,at)<.04 or prev<g:continue
   score=min(af,at)+.25*(af+at)-.08*(g-gap)-max(0,6-j)*.03
   cand.append((round(score,3),i,j,roll,round(g,3),round(af,2),round(at,2)))
   prev=g
 return sorted(cand,reverse=True)
if __name__=='__main__':
 for D in [(-22,40,8),(-28,40,8),(-28,49,16),(-34,49,16),(-22,49,16),(-28,49,12),(-22,32,0)]:
  print(D)
  for w,g in [('I',0),('M',0),('I',10)]:
   a=approach(D,w,g)
   print(w,g,a[:1])

