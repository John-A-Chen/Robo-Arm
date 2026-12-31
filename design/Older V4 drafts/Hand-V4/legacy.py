"""mm and degrees. Run from this folder with numpy, python-fcl, manifold3d. 
Replicates transforms of hand16/render.py including its scaled placeholders.
Uses the archived four-bar solver, not its point-pad screening criterion."""
from pathlib import Path
import numpy as np, math, fcl, manifold3d as m
from inputs import kin
from functools import lru_cache
kin.T=np.array([-50.04,9.]);kin.CLOSED=45.
S=kin.solve(np.arange(754)*.1)
def T(x=0,y=0,z=0):
 a=np.eye(4); a[:3,3]=x,y,z; return a
def R(deg,axis=2):
 a=T(); b=np.radians(deg);c,s=np.cos(b),np.sin(b);i,j=(axis+1)%3,(axis+2)%3
 a[i,i]=a[j,j]=c; a[i,j]=-s;a[j,i]=s;return a
def pts(q,M):return np.array(q)@M[:3,:3].T+M[:3,3]
@lru_cache(None)
def model(n,k):
 if n=='Plug' or n=='MotorEnd':
  a,b=([-9,17.7,-6.5],[10.3,5.6,13]) if n=='Plug' else ([-3.8,5.1,-6.5],[6,17.8,13])
  solid=m.Manifold.cube(b).translate(a);ms=solid.to_mesh();u,i=ms.vert_properties,ms.tri_verts
 else:
  v=np.load('inputs/'+n+'.npy').reshape(-1,3);v[:,0]*=k
  u,i=np.unique(v,axis=0,return_inverse=True);i=i.reshape(-1,3).astype('uint32')
  solid=m.Manifold(m.Mesh(u,i));assert solid.status()==m.Error.NoError,(n,solid.status())
 bvh=fcl.BVHModel(); bvh.beginModel(len(i),len(u)); bvh.addSubModel(u.astype(float),i.astype(np.int32));bvh.endModel()
 return bvh,solid,u,i
def part(n,A,k=1):
 b,solid,u,i=model(n,k)
 return fcl.CollisionObject(b,fcl.Transform(A[:3,:3],A[:3,3])),solid.transform(A[:3]),A,u,i
def dist(a,b,detail=False):
 res=fcl.DistanceResult()
 d=fcl.distance(a[0],b[0],fcl.DistanceRequest(enable_nearest_points=detail),res)
 if detail:return d,res.nearest_points
 return d
def make(cu,digit='I',roll=0,y=18,arm=70,lean=46,x=-72,z=-25):
 s=S[round(10*cu)];short=digit in 'TP';f=30.1/37.58 if short else 1;g=18.15/22.14 if short else 26.1/22.14 if digit=='M' else 1
 P=s['P']*f;Q=P+(s['Q']-s['P'])*g
 out={}
 if digit=='T':
  base=T(x,y,z)@R(-roll,0);G=base@R(90-lean)@T(arm)
  out['Base']=part('thumb',base)
 else:G=T(0,{'I':21.5,'M':0,'R':-21.5,'P':-43}[digit])@R(90,0)
 def at(a,p=(0,0)):return G@T(*p)@R(np.degrees(s[a]))
 for n in ['PlateL','PlateR','Spacer']:out[n]=part(n,at('a1'),f)
 for n in ['MidL','MidR']:out[n]=part(n,at('a2',P),g)
 out['Tip']=part('Tip',at('a3',Q),25.2/20.2 if digit=='M' else 1)
 out['LinkPIP']=part('LinkPIP',at('lp',kin.A),f)
 out['LinkDIP']=part('LinkDIP',at('ld',s['C']*f),g)
 A=at('act',kin.T)@R(180,0)
 for n in ['Housing','Lid','Plug','MotorEnd']:out[n]=part(n,A)
 out['Eye']=part('Eye',A@T(s['stroke']))
 return out
def pairs(A,B,lim=1,volume=False):
 for n,a in A.items():
  for k,b in B.items():
   d=dist(a,b)
   if d<lim:yield n,k,round(d,4),round((a[1]^b[1]).volume(),3) if volume and d<1e-5 else None
def pose(r,t,i,mc=20):
 th=make(t,'T',r);ix=make(i);mi=make(mc,'M')
 for na,other in [('index',ix),('middle',mi),('palm',{'palm':part('palm',T())}),('own',{'base':th['Base']})]:
  print(na,list(pairs({k:v for k,v in th.items() if na!='own' or k!='Base'},other,1,True)))
 print('tip gap',dist(th['Tip'],ix['Tip'],True))
if __name__=='__main__':
 print('tip volume',model('Tip',1)[1].volume())
 pose(80,56,56)
 for a in (5,20,30,35,38,40,42,44,46,48,50,52,54,56,60,64,75.3):
  t=make(a,'T',80)['Tip'];i=make(a)['Tip'];print(a,round(S[round(a*10)]['stroke'],2),dist(t,i),round((t[1]^i[1]).volume(),1))
