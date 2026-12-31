"""Reinforced V4 palm and servo bridge. Build from retained STEP geometry."""
from geometry import *
def palm():
 v=load('inputs/palm.step')
 # Stiffen the channel between wrist and actuator pivots. Maintain open cable runs.
 ribs=[box(-124,-64,-43,-38,1,6.5),
       box(-124,-65,-33.4,-30.8,2,12),box(-124,-65,-11.9,-9.2,2,12),
       box(-124,-64,31.1,35.2,2,12),
       box(-119,-72,-41,-10,10,12.6),
       box(-122,-118,-41,-9,-16.9,5),
       box(-80,-76,-41,-9,-16.9,6)]
 for lo,hi in [(31.05,35.2),(9.55,12.35),(-11.95,-9.15),(-33.45,-30.65),(-56.3,-52.15)]:
  ribs.append(prism([(-58,10),(-57,15),(-52,18),(-47,18),(-38,12),(-38,10)],lo,hi,1))
 # index-side deck flange, wrist and web closing the rear diaphragm
 ribs.extend([box(-98,-64,28.5,35.2,-7.2,-1.8),box(-135,-125.3,-9.3,35.2,-26,-19),box(-135,-125.3,-41,34.7,4,7.4)])
 v=fuse(v,*ribs)
 tools=[rod([-137,-10.5,-7.6],[-68,-10.5,-7.6],5.15),box(-97.5,-95.7,1.55,9,-28,-9.6),
  box(-130.6,-127.2,10.9,18.1,-28,-15),
  box(-130.6,-127.2,10.9,18.1,1,9),box(-130.6,-127.2,-39.1,-31.9,1,9),
  rod([-130,7.178,10.078],[-65,7.178,10.078],3.4),
  rod([-130,-28.178,10.078],[-65,-28.178,10.078],3.4)]
 for y in [4.7,30.95]:tools.append(cyl(-118,y,-3.5,16,1.55))
 # clear the servo retaining strap
 tools.append(box(-122.2,-113.8,1.4,37,4,16))
 v=cut(v,*tools)
 # lengthen the loaded M4 bore from 4.4 to 7.2. Keep nut insertion open.
 for y in [-35.5,14.5]:
  v=fuse(v,box(-131,-123.4,y-4.6,y+4.6,-25.8,7.35))
  v=cut(v,box(-127.8,-124.4,y-3.6,y+3.6,-3.6,16),box(-127.8,-124.4,y-3.6,y+3.6,-34,-10.9),
        *[rod([-137,y,z],[-122.9,y,z],2.2) for z in (0,-14.5)])
 # Restore the full 4.10 mm channel after adding the boss caps. Keep the blind stop.
 v=cut(v,rod([-50.04,-55.1,9],[-50.04,36,9],2.05))
 return v
def strap():
 v=fuse(box(-122,-114,1.9,33.5,4,7),box(-121,-115,9,27,-.2,5))
 return cut(v,*[cyl(-118,y,2,9,1.15) for y in (4.7,30.95)])
if __name__=='__main__':
 start();write('Palm',palm());mesh('Palm');write('Clamp',strap());mesh('Clamp');g.finalize()

