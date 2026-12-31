"""Restore circular shaft holes after scaling the reference little finger for packaging."""
from geometry import *
start()
for k in ('PlateL','PlateR','LinkPIP'):
 v=load('../../cad/One-finger test/step/First Bone Plate '+('Left' if k=='PlateL' else 'Right')+'.STEP' if k!='LinkPIP' else '../../cad/One-finger test/step/LinkPIP.STEP')
 o.dilate([v],0,0,0,30.1/37.58,1,1)
 write('Little'+k,cut(v,cyl(0,0,-15,15,1.03 if k=='LinkPIP' else 2.04)))
 mesh('Little'+k,size=2)
g.finalize()
