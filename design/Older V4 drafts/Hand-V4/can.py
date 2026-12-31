"""Can fits with axis across hand. Project each mesh to its XZ outline. Then verify final poses in 3D."""
from motion import *
from aperture import outline
D=json.load(open('results/geometry.json'))
def scan():
 centres=np.mgrid[25:64:1,-60:-39:1].reshape(2,-1).T
 data={}
 for name in 'IMPT':
  for curl in range(0,25):
   a=thumb(curl,90,D,True) if name=='T' else make(curl,name)
   for k in (['Pad','PlateL','LinkPIP','Carrier'] if name=='T' else ['Tip','MidL','PlateL','LinkDIP','LinkPIP']):
    pts2=outline({k:a[k]});u=np.unique(np.round(pts2,1),axis=0);d=cKDTree(u).query(centres)[0]-33
    data.setdefault((name,k),[]).append(d)
 results=[]
 for i,c in enumerate(centres):
  report=[];score=0
  for name in 'IMPT':
   z,parts=zip(*[(np.array(v)[:,i],n[1]) for n,v in data.items() if n[0]==name])
   z=np.stack(z);q=np.flatnonzero(z.min(0)<.3);k=int(q[0]) if len(q) else 24
   if k==0 or k==24:break
   target='Pad' if name=='T' else 'Tip'
   if parts[z[:,k].argmin()]!=target:score-=15
   score+=k
   report.append((k,parts[z[:,k].argmin()]))
  if len(report)==4:results.append([int(score),*c.tolist(),*report])
 print(sorted(results,reverse=True)[:6])
if __name__=='__main__':scan()
