"""Finish the proximal pivot bores on local copies. Keep the original CAD unchanged."""
from geometry import *
start()
for side,name in [('L','Left'),('R','Right')]:
 v=load('../../cad/One-finger test/step/First Bone Plate '+name+'.STEP')
 part='PivotPlate'+side
 write(part,cut(v,cyl(0,0,-15,15,2.04)))
 mesh(part,size=2)
g.finalize()
