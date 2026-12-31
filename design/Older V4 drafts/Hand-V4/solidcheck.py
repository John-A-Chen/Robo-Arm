"""Boolean overlap check on the actual exported static pinch. Preserve originals."""
from geometry import *
import csv
start()
import sys
full='--layout' in sys.argv
name='cad/Hand-layout' if full else 'cad/Thumb-index-fit'
labels=[r['part'] for r in csv.DictReader(open(name+'.csv'))]
b=o.importShapes(name+'.step')
vol=[float(r['volume_mm3']) for r in csv.DictReader(open(name+'.csv'))]
assert len(b)==len(labels)
err=np.array([abs(o.getMass(*s)-v)/v for s,v in zip(b,vol)])
print('Max relative reimport volume change',err.max(),[(k,labels[k],err[k]) for k in np.where(err>1e-3)[0]])
assert max(err)<.02
bb=np.array([o.getBoundingBox(*s) for s in b])
report={'bodies':len(b),'pairs':len(b)*(len(b)-1)//2,'booleans':0,'overlaps_mm3':[], 'failed':[]}
for i,s in enumerate(b):
 for j,t in enumerate(b[:i]):
  lo=np.maximum(bb[i,:3],bb[j,:3])
  hi=np.minimum(bb[i,3:],bb[j,3:])
  if np.any(hi-lo<1e-6):continue
  report['booleans']+=1
  try:
   c,_=o.intersect([s],[t],removeObject=False,removeTool=False)
   v=sum(o.getMass(*e) for e in c if e[0]==3)
   if v>1e-6:report['overlaps_mm3'].append([labels[j],labels[i],round(v,6)])
  except Exception as e:report['failed'].append([labels[j],labels[i],str(e)])
print(report)
Path('results/layout-solids.json' if full else 'results/fit-solids.json').write_text(json.dumps(report,indent=2))
g.finalize()
