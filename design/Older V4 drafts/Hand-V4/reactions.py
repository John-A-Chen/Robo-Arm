"""Joint reactions for the V4 carrier at the index pose. N, mm."""
import numpy as np,json
def carrier(X,tri,surf,A):
 from motion import S,kin
 from search import rot
 s=S[175];F=json.load(open('results/flats.json'));d=np.array(F['thumbN'])[:2];d/=np.linalg.norm(d)
 u=(s['R']-kin.T);u/=np.linalg.norm(u);l=(s['B']-kin.A)/kin.LP
 P=s['P'];R=s['R'];B=s['B'];C=P+rot([22,-1],s['a2'])+7.94*rot(d,s['a2']);force=-rot(d,s['a2'])
 cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
 h,j=np.linalg.solve([[cross(B-P,l),cross(C-P,force)],[cross(B,l),cross(C,force)]],[0,-cross(R,60*u)])
 assert j>0
 print('Ideal in-plane force at 60 N',j,'N')
 home=np.array([44,49]);beta=np.radians(16)
 clamp=np.zeros(len(X),bool)
 for y in [-4.243,4.243]:
  for z in [-4.243,4.243]:
   hit=(X[:,0]<-19.99)&(abs(np.hypot(X[:,1]-y,X[:,2]-z)-1.15)<.035)
   assert hit.sum()>5;clamp|=hit
 clamp|=(X[:,0]>4.45)&(X[:,0]<9.55)&(abs(np.hypot(X[:,1],X[:,2])-2.52)<.035)
 axial=np.zeros_like(X);side=np.zeros_like(X)
 for pos,r,v in [(kin.T,2.05,-60*u),(kin.A,1.03,-h*l),(np.zeros(2),2.04,j*force+h*l+60*u)]:
  x,y=home+rot(pos,beta)
  for sign in [-1,1]:
   select=np.all(abs(np.hypot(tri[:,:,0]-x,tri[:,:,1]-y)-r)<.05,axis=1)&(tri[:,:,2].mean(1)*sign>0)
   assert select.sum()>6
   w=A[select]/A[select].sum();z=(w*tri[select,:,2].mean(1)).sum()
   for k in range(3):
    np.add.at(axial,surf[select,k],np.r_[rot(v,beta)/2,0]*w[:,None]/3)
    if r==2.04:np.add.at(side,surf[select,k],np.r_[-rot(C,beta)*4/z,4]*w[:,None]/3)
 return clamp,{'pinch60':axial,'overload100':axial*100/60,'side8':side}
def servo(X,tri,surf,A):
 # Compare V3 nominal 8 N thumb support reactions on V4 front pin and servo seat
 F=np.zeros_like(X)
 for test,v in [(np.all(abs(np.hypot(tri[:,:,1]-18,tri[:,:,2]+25)-2.02)<.05,axis=1)&(abs(tri[:,:,0].mean(1)+60)<2),[0,18,8]),
  (np.all(abs(tri[:,:,1]-28.2)<.02,axis=1)&(abs(tri[:,:,2].mean(1)+8)<4)&(abs(tri[:,:,0].mean(1)+111)<10),[0,40,0]),
  (np.all(abs(tri[:,:,1]-7.8)<.02,axis=1)&(abs(tri[:,:,2].mean(1)+18)<4)&(abs(tri[:,:,0].mean(1)+111)<10),[0,-58,0])]:
  assert test.sum()>3
  for k in range(3):np.add.at(F,surf[test,k],np.asarray(v)*A[test,None]/(3*A[test].sum()))
 return F
