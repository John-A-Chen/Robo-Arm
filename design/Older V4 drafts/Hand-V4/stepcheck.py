from geometry import *
from validate import poses,thumb,make,D,base
from scipy.spatial.transform import Rotation
def place(v,M):
 a=Rotation.from_matrix(M[:3,:3]).as_rotvec();l=np.linalg.norm(a)
 if l>1e-10:o.rotate([v],0,0,0,*(a/l),l)
 o.translate([v],*M[:3,3]);return v
start()
r,t,i,*_=poses['index']
a=place(load('cad/ThumbPad.step'),thumb(t,r,D)['Pad'][2]);b=place(load('cad/IndexPad.step'),make(i)['Tip'][2])
gap=o.getDistance(*a,*b)[0]
print('STEP gap',gap,flush=True);assert abs(gap-.12)<.0001
p=load('cad/Palm.step');c=load('cad/Carrier.step')
res=dict(tipGap=gap,carrierGap={})
for x in [0,22,23,71,84.9,90,111.1,126,127,130]:
 v=place(o.copy([c])[0],base(x));d=o.getDistance(*p,*v)[0];o.remove([v],recursive=True)
 print(x,d,flush=True);res['carrierGap'][x]=d
 assert d>.69
Path('results/step.json').write_text(json.dumps(res,indent=2))
g.finalize()
