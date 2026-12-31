"""Derive opposing flats in separate bodies. Keep the stock finger in other lanes."""
from geometry import *
angle=59.8
def trim(v,d):
 a=math.radians(angle)
 tool=box(d,70,-45,45,-22,22)
 o.rotate([tool],0,0,0,0,0,1,a-math.pi/2)
 return cut(v,tool)
if __name__=='__main__':
 start()
 a=math.radians(angle);n=np.array([math.sin(a),-math.cos(a),0])
 from motion import thumb,make
 D=json.load(open('results/geometry.json'))
 v=load('inputs/index_original.step')
 d=float(np.max(np.load('inputs/Tip.npy').reshape(-1,3)@n)-.64)
 write('IndexPad',trim(v,d));mesh('IndexPad',size=1.7)
 # Transform the index plane back into the thumb IP frame at the design pinch.
 target=[84.9,17.5,30.4]
 A=thumb(target[1],target[0],D)['Pad'][2];B=make(target[2])['Tip'][2]
 N=-B[:3,:3]@n;nt=A[:3,:3].T@N
 dt=float((B[:3,3]-A[:3,3])@N-d-.12)
 print(nt,dt,'cut depth',nt@[22,-1,0]+8.6-dt)
 assert 0.35<nt@[22,-1,0]+8.6-dt<1
 tool=box(dt,75,-45,45,-22,22)
 o.rotate([tool],0,0,0,0,1,0,-math.asin(nt[2]))
 o.rotate([tool],0,0,0,0,0,1,math.atan2(nt[1],nt[0]))
 write('ThumbPad',cut(load('cad/V4Tip.step'),tool));mesh('ThumbPad',size=1.7)
 Path('results/flats.json').write_text(json.dumps(dict(angle=angle,thumb=dt,index=d,thumbN=nt.tolist(),indexN=n.tolist(),target=target)))
 g.finalize()
