"""Export the nominal full reference pose and a separate true-size index/thumb fit assembly."""
from geometry import *
from validate import D,poses,make,thumb,base,T,R,pts
from scipy.spatial.transform import Rotation
import csv
start()
parts={}
G='../../cad/One-finger test/step/'
B='../../cad/N20 actuator B/step/'
for n,f in [('PlateL','First Bone Plate Left'),('PlateR','First Bone Plate Right'),('Spacer','First Bone Spacer'),('MidL','Middle Bone Plate Left'),('MidR','Middle Bone Plate Right'),('LinkPIP','LinkPIP'),('LinkDIP','LinkDIP'),('Tip','Fingertip')]:
 parts[n]=G+f+'.STEP'
for n,f in [('Housing','Housing'),('Eye','Eye bolt M4x40'),('Lid','Lid')]:parts[n]=B+f+'.STEP'
for n in ['Palm','Clamp','IndexPad','Carrier','ThumbPad']:parts[n]='cad/'+n+'.step'
parts['Wrist']='inputs/wrist.step'
r,t,*f=poses['index']
def put(v,M):
 a=Rotation.from_matrix(M[:3,:3]).as_rotvec()
 l=np.linalg.norm(a)
 if l>1e-8:o.rotate([v],0,0,0,*(a/l),l)
 o.translate([v],*M[:3,3])
 return v
def record(label,v):
 rows.append([len(rows)+1,label,*np.round(o.getCenterOfMass(*v),5),round(o.getMass(*v),4)])
def append(lane,d):
 for n,z in d.items():
  p={'Pad':'ThumbPad','Tip':'IndexPad' if lane=='I' else 'Tip'}.get(n,n)
  if n=='MotorEnd':v=cut(box(-3.8,2.2,5.1,22.9,-6.5,6.5),box(-9,1.3,17.7,23.3,-7,7))
  elif n=='Plug':v=box(-9,1.3,17.7,23.3,-6.5,6.5)
  elif lane=='P' and n in ['PlateL','PlateR','LinkPIP']:v=load('cad/Little'+n+'.step')
  elif n in ['PlateL','PlateR']:v=load('cad/Pivot'+n+'.step')
  else:v=load(parts[p])
  ratio=1
  if lane=='P' and n=='Spacer':ratio=30.1/37.58
  if n in ['MidL','MidR','LinkDIP']:ratio={'M':26.1/22.14,'P':18.15/22.14}.get(lane,1)
  if n=='Tip' and lane=='M':ratio=25.2/20.2
  if ratio!=1:o.dilate([v],0,0,0,ratio,1,1)
  record(lane+' '+p,put(v,z[2]))
def export(name):
 o.synchronize();assert len(g.model.getEntities(3))==len(rows)
 g.write('cad/'+name+'.step')
 with open('cad/'+name+'.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['number','part','centroidX','centroidY','centroidZ','volume_mm3']);w.writerows(rows)
 print(name,len(rows),flush=True)
rows=[]
for n in ('Palm','Clamp','Wrist'):record(n,load(parts[n]))
record('Servo envelope',box(-122.5,-99.5,8,28,-34.5,-.5))
record('Horn envelope',rod([-99.5,18,-25],[-96.5,18,-25],8))
record('Forward pivot',rod([-67.4,18,-25],[-58.4,18,-25],2))
append('T',thumb(t,r,D,True));append('I',make(f[0]))
# pin-length study, slip-fit allowances and retention to be established
for a,b,size,title in [(0,0,2,'MCP'),(-2.45,-7.3,1,'link'),(-50.04,9,2,'rear')]:
 record('Palm '+title,rod([a,-55.05,b],[a,35.1,b],size))
 M=base(r)@T(D[0]+72,D[1])@R(D[2])
 record('Thumb '+title,put(cyl(a,b,-13.35,13.35,size),M))
ip=thumb(t,r,D,True)['Pad'][2]
for x,y,z,label in [(0,0,1.5,'IP'),(-5.766,2.777,1,'coupler')]:record('Thumb '+label,put(cyl(x,y,-8.4,8.4,z),ip))
export('Thumb-index-fit')
for lane,c in zip('MRP',f[1:]):append(lane,make(c,lane))
export('Hand-layout')
for n in ('Thumb-index-fit','Hand-layout'):
 g.clear();s=o.importShapes('cad/'+n+'.step');print('Reopened',n,len(s),min(o.getMass(*q) for q in s),flush=True)
 assert len(s)==len(list(csv.reader(open('cad/'+n+'.csv'))))-1
g.finalize()
