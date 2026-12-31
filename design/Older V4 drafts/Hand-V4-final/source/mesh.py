import gmsh,sys,numpy as np
from concurrent.futures import ProcessPoolExecutor
R="C:/Users/John/Documents/GitHub/Robo-Arm/cad/"; A_=R+"N20 actuator B/step/"; G=R+"One-finger test/step/"
F={"Palm":"v4f/palm.step","ThumbBase":"v4f/thumb.step","WristDisc":"v4f/wrist.step","Housing":A_+"Housing.STEP","Lid":A_+"Lid.STEP","Eye":A_+"Eye bolt M4x40.STEP"}
F|={k:G+v+".STEP" for k,v in {"PlateL":"First Bone Plate Left","PlateR":"First Bone Plate Right","Spacer":"First Bone Spacer","MidL":"Middle Bone Plate Left","MidR":"Middle Bone Plate Right","Tip":"Fingertip","LinkPIP":"LinkPIP","LinkDIP":"LinkDIP"}.items()}
for n in "LittlePlateL LittlePlateR LittleSpacer LittleMidL LittleMidR MiddleMidL MiddleMidR MiddleTip LittleLinkPIP MiddleLinkDIP LittleLinkDIP ThumbLink ThumbPlateL ThumbPlateR ThumbSpacer ThumbTipBlank ThumbTip IndexTip".split(): F[n]=f"v4f/step/{n}.step"
def one(n):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); gmsh.option.setNumber("General.NumThreads",1); o=gmsh.model.occ; o.importShapes(F[n]); o.synchronize()
    for k,v in(("Mesh.MeshSizeFromCurvature",28),("Mesh.MeshSizeMax",5),("Mesh.MeshSizeMin",.15),("Mesh.Algorithm",6)): gmsh.option.setNumber(k,v)
    gmsh.model.mesh.generate(2); t,c,_=gmsh.model.mesh.getNodes(); ix=np.zeros(int(t.max())+1,int); ix[t.astype(int)]=np.arange(len(t)); X=c.reshape(-1,3)
    e=gmsh.model.mesh.getElementsByType(2)[1].astype(int); T_=X[ix[e]].reshape(-1,3,3); np.save(f"v4f/mesh/{n}.npy",T_.astype("f4")); gmsh.finalize(); return n,len(T_)
if __name__=="__main__":
    import os
    L=sys.argv[1].split(",") if len(sys.argv)>1 else [n for n in F if os.path.exists(F[n])]
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one,L): pass
    print("meshed",len(L))
