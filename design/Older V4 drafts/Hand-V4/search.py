"""Kinematic screening of independent thumb and digit commands. All measurements in mm, degrees."""
from legacy import S,R,T,pts,kin
import numpy as np, math, csv, json
def uv(a):
 return np.stack((np.cos(a),np.sin(a)),axis=-1)
def rot(v,a):
 return v[0]*uv(a)+v[1]*uv(a+np.pi/2)
def grid():
 states=S[:651:10]; s1,s2,s3=[np.array([s[k] for s in states]) for k in ['a1','a2','a3']]
 P=np.array([s['P'] for s in states]);Q=np.array([s['Q'] for s in states])
 out=[]
 for radius in [32,40,49]:
  for x in [-46,-40,-34,-28,-22]:
   for beta in range(0,49,4):
    b=math.radians(beta)
    # thumb local frame x toward fingers, y away from roll axis
    m=np.array([x,radius]);rear=m+rot([-50.04,9],b)
    lo=rear+rot([-9,-23.3],b)
    # Screen the aft corner and supply plug relative to the front bearing.
    if lo[1]<15 and (lo[0]<-56 or rear[1]<18):continue
    if rear[0]<-89:continue
    jt=m+37.583*uv(b+s1)
    centre=jt+rot([22,-1],b+s2)
    result=[]
    for y,k in [(21.5,1),(0,26.1/22.14)]:
     target=P+(Q-P)*k+rot([12.7*(1 if y else 25.2/20.2),-1],s3)
     # exact lateral alignment for the pad centre, then optimise curl pair
     phi=np.arccos(np.clip((y-18)/centre[:,1],-1,1))
     th=np.c_[centre[:,0],-25-centre[:,1]*np.sin(phi)]
     tn=np.c_[np.sin(b+s2),np.cos(b+s2)*np.sin(phi)]
     fn=uv(s3-np.pi/2)
     dx=target[:,None]-th[None,:];sep=np.linalg.norm(dx,axis=2);d=dx/np.maximum(sep[...,None],1e-6)
     ft=np.sum(-d*fn[:,None],axis=2);tt=np.sum(d*tn[None,:],axis=2)
     # Closest point on the closing side of each rounded pad. Penalise tangential contact and departure from normal.
     tipdir=np.sum(-d*uv(s3)[:,None],axis=2)
     thumbdir=np.sum(d*np.c_[np.cos(b+s2),-np.sin(b+s2)*np.sin(phi)][None,:],axis=2)
     score=abs(sep-16.4)*2+5*(2-ft-tt)+30*np.maximum(-tipdir-.28,0)+30*np.maximum(-thumbdir-.28,0)
     score[1:,:]+=30*(np.diff(sep,axis=0)>0)
     score[:,1:]+=30*(np.diff(sep,axis=1)>0)
     score+=np.maximum(np.degrees(phi)-129,0)[None,:]*4
     score[:,(centre[:,1]<24)|(np.degrees(phi)<60)]=1e3;score[:,:2]+=5;score+=np.maximum(0,10-np.arange(66))[None,:]*0.08;ix,tc=np.unravel_index(score.argmin(),score.shape)
     result.extend([round(score[ix,tc],2),int(ix),int(tc),round(float(np.degrees(phi[tc])),2),round(ft[ix,tc],2),round(tt[ix,tc],2)])
    out.append([round(result[0]+result[6],2),x,radius,beta,*rear.round(2),*lo.round(2),*result])
 return sorted(out)
if __name__=='__main__':
 out=grid()
 with open('results/search.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow('score x radius pitch rearX rearR plugX plugR scoreI i t roll iFacing tFacing scoreM m t2 roll2 mFacing tFacing2'.split());w.writerows(out)
 print(len(out))
 for r in (32,40,49):
  for a in [l for l in out if l[2]==r][:6]:print(*a)

