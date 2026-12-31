"""Sample closure paths and all relevant cross-module collisions, including mounting and object clearances."""
from motion import *
from itertools import combinations
D=json.load(open('results/geometry.json'))
poses={'open':[0,0,0,0,0,0],'index':[84.9,17.5,30.4,5,5,5],'middle':[111.1,10,5,29.4,5,5],'gauge':[85.4,14,26.2,5,5,5],'can':[90,2.9,8.8,8.3,8.8,10.3]}
from motion import make as raw_digit, thumb as raw_thumb
def finish(v,w):
 for key in ['PlateL','PlateR']:
  v[key]=part(('Little' if w=='P' else 'Pivot')+key,v[key][2])
 if w=='P':v['LinkPIP']=part('LittleLinkPIP',v['LinkPIP'][2])
 return v
def make(c,w='I'):
 v=finish(raw_digit(c,w),w)
 if w=='I':v['Tip']=part('IndexPad',v['Tip'][2])
 return v
def thumb(c,r,D,full=True):
 v=finish(raw_thumb(c,r,D,True),"T");v['Pad']=part('ThumbPad',v['Pad'][2]);return v
def meshes():
 return {'Palm':part('Palm',T()),'Wrist':part('wrist',T()),'Clamp':part('Clamp',T())}
def proxy(shape,centre,angle=0):
 m=T(*centre)@R(angle,1)
 return fcl.CollisionObject(shape,fcl.Transform(m[:3,:3],m[:3,3])),None,m,None,None
def extras():
 return {'Servo':proxy(fcl.Box(23.,20.,34.),(-111.,18.,-17.5)),'Horn':proxy(fcl.Cylinder(8,3),(-98,18,-25),90),'Pivot':proxy(fcl.Cylinder(2,9),(-62.9,18,-25),90)}
def object_of(name):
 return {'Ball':ball([37.121,21.449,-56.898],5)} if name=='gauge' else {'Can':can(63,-60)} if name=='can' else {}
def nearby(A,B,lim=1,ignore=()):
 # oriented local bounding boxes, projected to world AABBs
 def bbox(z):
  if z[3] is None:return np.zeros(3),np.full(3,1e6)
  idx=id(z[3])
  if idx not in bounds:
   lo,hi=z[3].min(0),z[3].max(0);bounds[idx]=((hi+lo)/2,(hi-lo)/2)
  c,h=bounds[idx];return pts(c,z[2]),abs(z[2][:3,:3])@h
 info={n:bbox(p) for n,p in B.items()}
 best=(lim,'','')
 for n,p in A.items():
  a,b=bbox(p)
  for k,u in B.items():
   if (n,k) in ignore:continue
   c,d=info[k]
   if np.max(abs(a-c)-b-d)>=best[0]:continue
   e=dist(p,u)
   if e<best[0]:best=(e,n,k)
 return best
bounds={}
def run():
 fixed=meshes();ex=extras()
 print('static',list(pairs({'Palm':fixed['Palm']},{'Clamp':fixed['Clamp'],'Wrist':fixed['Wrist']},.3,True)),list(pairs(ex,fixed,.3,False)),flush=True)
 out={}
 def log(name,pairs):
  w=out.setdefault(name,{}); 
  for k,v in pairs.items():
   if k not in w or w[k][0]>v[0]:w[k]=list(v)
 for a in np.arange(0,130.01,.25):
  v=part('Carrier',base(a))
  log('roll',{'carrier/palm':(dist(v,fixed['Palm']),float(a))})
 print('roll',out,flush=True)
 for a in np.arange(0,130.1,2):
  th=thumb(0,a,D,True)
  log('swing',{'thumb/fixed':(*nearby(th,fixed),float(a)),'thumb/hardware':(*nearby(th,ex,1,[('Carrier','Horn')]),float(a)),'thumb/index':(*nearby(th,make(0)),float(a))})
 print('swing',out['swing'],flush=True)
 for c in np.arange(0,65.01,1):
  th=thumb(c,90,D,True)
  log('self',{'fork/plates':(*nearby({'Pad':th['Pad']},{n:th[n] for n in ['PlateL','PlateR','LinkPIP','Spacer','Eye','Housing','Lid']}),float(c)),
  'carrier/drive':(*nearby({'Carrier':th['Carrier']},{k:v for k,v in th.items() if k!='Carrier'}),float(c))})
 print('self',out['self'],flush=True)
 for name in ['gauge','can']:
  a=thumb(0,poses[name][0],D,True)
  parts={**fixed,**ex,**a}
  for w in 'IMRP':parts.update({w+'/'+k:v for k,v in make(0,w).items()})
  for offset in range(0,91,3):
   b={'Ball':ball([37.121,21.449+offset,-56.898],5)} if name=='gauge' else {'Can':can(63+offset,-60)}
   log('insertion',{name:(*nearby(parts,b,50),offset)})
 print('insertion',out['insertion'],flush=True)
 for name,angles in poses.items():
  for j in range(1 if name=='open' else 13):
   r,t,*f=[angles[0]]+[round(q*j/12,1) for q in angles[1:]]
   th=thumb(t,r,D,True);fingers=[make(c,w) for w,c in zip('IMRP',f)]
   pairs_={'thumb/mount':nearby(th,fixed),'thumb/hardware':nearby(th,ex,1,[('Carrier','Horn')])}
   for w,u in zip('IMRP',fingers):
    pairs_['thumb/'+w]=nearby(th,u,1)
    pairs_[w+'/palm']=nearby(u,fixed,1)
    if object_of(name):pairs_[w+'/object']=nearby(u,object_of(name),20)
   if object_of(name):
    pairs_['thumb/object']=nearby(th,object_of(name),20)
    pairs_['palm/object']=nearby(fixed,object_of(name),20)
   for i in range(3):pairs_['IMRP'[i]+'/adjacent']=nearby(fingers[i],fingers[i+1],4)
   log(name,{k:(*v,j) for k,v in pairs_.items()})
  print(name,{k:v for k,v in out[name].items() if v[0]<.20 or 'object' in k},flush=True)
  Path('results/checks.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':
 Path('results/poses.json').write_text(json.dumps(poses));run()
