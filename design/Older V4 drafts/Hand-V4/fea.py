"""Comparative linear static study. Constant strain tetrahedra, N and mm."""
import gmsh as g, sys, numpy as np,json, time,hashlib
import scipy.sparse as sp
from scipy.sparse.linalg import cg
from pathlib import Path
from skfem import MeshTet
from skfem.models.elasticity import lame_parameters
from pyamg import smoothed_aggregation_solver

from threadpoolctl import threadpool_limits
E,nu=3500.,.36
def test(file,h,label):
 g.initialize();o=g.model.occ
 for k,v in [('General.Terminal',0),('General.NumThreads',3),('Mesh.MeshSizeMax',h),('Mesh.MeshSizeMin',.65),('Mesh.MeshSizeExtendFromBoundary',0),('Mesh.MeshSizeFromCurvature',14),('Mesh.Algorithm3D',1 if h>3 else 10)]:g.option.setNumber(k,v)
 vol=o.importShapes(file);assert len(vol)==1
 o.synchronize();g.model.mesh.generate(3)
 nt,X,_=g.model.mesh.getNodes();tag=np.zeros(int(nt.max())+1,int);tag[nt.astype(int)]=np.arange(len(nt))
 t=tag[g.model.mesh.getElementsByType(4)[1].astype(int)].reshape(-1,4)
 g.finalize();used,t=np.unique(t,return_inverse=True);X=X.reshape(-1,3)[used];t=t.reshape(-1,4)
 m=MeshTet(X.T.copy(),t.T.copy());print(file,len(X),len(t),flush=True)
 surf=m.facets[:,m.boundary_facets()].T; tri=X[surf]
 A=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
 def parse(v):return [float(str(q).split()[0]) for q in v]
 from reactions import carrier,servo
 if 'Carrier' in file:
  clamp,loads=carrier(X,tri,surf,A)
  free=np.repeat(~clamp,3)
 else:
  clamp=np.zeros(len(X),bool)
  for y in (14.5,-35.5):
   for z in (0,-14.5):
    ii=(np.abs(np.hypot(X[:,1]-y,X[:,2]-z)-2.2)<.045)&(X[:,0]<(-130.55 if file.startswith("inputs/") else -127.75))
    assert sum(ii)>5;clamp|=ii
  free=np.repeat(~clamp,3)
  def load(case):
   F=np.zeros_like(X)
   for f in json.load(open('inputs/palm_'+case+'.test.txt'))['forces']:
    x,y,z=parse(f['faces'][0]);v=parse(f['force']);k=f['name'].split()[0];r=dict(Rear=2.05,Link=1.03,Knuckle=2.04)[k]
    select=np.all(np.abs(np.hypot(tri[:,:,0]-x,tri[:,:,2]-z)-r)<.055,axis=1)&(abs(tri[:,:,1].mean(axis=1)-y)<5)
    w=A[select];assert len(w)>3,(f,len(w))
    for j in range(3): np.add.at(F,surf[select,j],np.array(v)*w[:,None]/(3*w.sum()))
   return F
  loads={k:load(k) for k in ('open4','fist4','pinky160','side20')}
  if file.startswith('cad/'):loads['servo8']=servo(X,tri,surf,A)
 la,mu=lame_parameters(E,nu)
 # Assemble block rows directly to limit RAM.
 J=X[t[:,1:]]-X[t[:,0,None]];vol=np.abs(np.linalg.det(J))/6;print('Min volume',vol.min(),X[t[vol.argmin()]].mean(0));assert vol.min()>1e-12;G=np.linalg.inv(J).transpose(0,2,1);G=np.concatenate((-G.sum(1,keepdims=True),G),1)
 n=len(X);key,ind=np.unique((t[:,:,None]*n+t[:,None,:]).ravel(),return_inverse=True)
 data=np.empty((len(key),3,3));dot=G@G.transpose(0,2,1)
 for i in range(3):
  for j in range(3):
   w=(la*G[:,:,i,None]*G[:,None,:,j]+mu*G[:,:,j,None]*G[:,None,:,i]+(mu*dot if i==j else 0))*vol[:,None,None]
   data[:,i,j]=np.bincount(ind,w.ravel())
 K=sp.bsr_matrix((data,(key%n).astype('i'),np.r_[0,np.cumsum(np.bincount(key//n))].astype('i')),shape=(3*n,3*n)).tocsr()
 del data,ind,w,dot
 K=K[free][:,free].tobsr(blocksize=(3,3));x,y,z=(X-X.mean(0)).T
 B=np.zeros((3*n,6));B[:,:3]=np.tile(np.eye(3),(n,1))
 for i in range(3):B[:,i+3]=np.cross(X-X.mean(0),np.eye(3)[i]).ravel()/60
 B=B[free]
 ml=smoothed_aggregation_solver(K,B=B,symmetry='symmetric',strength=('symmetric',{'theta':.001}),smooth=('energy',{'degree':2}),max_coarse=150)
 print('ready',time.time()-start,flush=True)
 result=dict(file=file,sha256=hashlib.sha256(Path(file).read_bytes()).hexdigest(),h=h,tets=len(t),solid_mm3=float(vol.sum()),E=E,nu=nu,results={})
 for case,F in loads.items():
  rhs=F.ravel()[free];u,info=cg(K,rhs,rtol=1e-7,maxiter=1000,M=ml.aspreconditioner());assert info==0,info
  U=np.zeros(n*3);U[free]=u;U=U.reshape(-1,3);disp=np.linalg.norm(U,axis=1);H=U[t].transpose(0,2,1)@G
  S=mu*(H+H.transpose(0,2,1))+la*np.trace(H,axis1=1,axis2=2)[:,None,None]*np.eye(3)
  vm=np.sqrt(1.5*((S-np.trace(S,axis1=1,axis2=2)[:,None,None]/3*np.eye(3))**2).sum((1,2)))
  il=np.sqrt(np.maximum(0,S[:,2,2])**2+3*(S[:,0,2]**2+S[:,1,2]**2))
  sig=np.maximum(vm/39,il/35)
  a=dict(max_mm=float(disp.max()),vm_MPa=float(vm.max()),layer_MPa=float(il.max()),factor=float(1/sig.max()),hotspot=X[t[sig.argmax()]].mean(0).round(2).tolist(),residual=float(np.linalg.norm(K@u-rhs)/np.linalg.norm(rhs)))
  assert a['residual']<1e-5,a;result['results'][case]=a;print(case,a,time.time()-start,flush=True)
  Path('results/'+label+'.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
 start=time.time()
 with threadpool_limits(limits=1):test(sys.argv[1],float(sys.argv[2]),sys.argv[3])

