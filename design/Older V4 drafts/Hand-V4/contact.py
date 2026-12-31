"""Project the actual flat boundaries onto the common tangent plane. Area is available overlap, not pressure area."""
from validate import *
from scipy.spatial import ConvexHull
F=json.load(open('results/flats.json'));r,t,i=F['target']
a=thumb(t,r,D)['Pad'];b=make(i)['Tip']
W=a[2][:3,:3]@F['thumbN'];J=b[2][:3,:3]@F['indexN']
assert np.linalg.norm(W+J)<1e-8
e=np.cross(W,[0.,1.,0]);e/=np.linalg.norm(e);frame=np.stack([e,np.cross(W,e)],axis=1)
def extract(k,n,d):
 u=k[3];points=pts(u[abs(u@n-d)<.0001],k[2]);proj=points@frame
 arcs=ConvexHull(proj)
 return m.CrossSection([proj[arcs.vertices]]),points
ta,pt=extract(a,F['thumbN'],F['thumb']);ib,pi=extract(b,F['indexN'],F['index'])
shared=ta^ib
gap=dist(a,b);print('flat areas and projected overlap',ta.area(),ib.area(),shared.area(),'gap',gap)
print('projected mean offset',(pi@W).mean()-(pt@W).mean())
assert shared.area()>20 and abs(gap-.12)<1e-4
row=dict(thumb=ta.area(),index=ib.area(),common=shared.area(),normal_error_deg=0,gap=gap)
for key in ['index','middle','gauge','can']:
 r,t,*z=poses[key];w='M' if key=='middle' else 'I';u=digits='IMRP'.index(w)
 tt=thumb(t,r,D)['Pad'];other=object_of(key);v={}
 for n in range(0,31):
  j=z[u]+n*.1;bb=make(j,w)['Tip']
  g=dist(bb,next(iter(other.values()))) if other else dist(bb,tt)
  if g<1e-6:break
  v=dict(clear_deg=round(j,1),gap=g)
 assert n<30
 v['next_intersection_deg']=round(j,1);row[key]=v
 print(key,v)
Path('results/contact.json').write_text(json.dumps(row,indent=2))
