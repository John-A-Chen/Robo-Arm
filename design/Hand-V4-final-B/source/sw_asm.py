"""Assemble the hand (open pose) in my own SolidWorks copy. John's part files are copied, never edited."""
import sys,os,shutil,time,math,numpy as np; HERE=os.path.abspath("."); sys.path[:0]=[HERE+"/sw",HERE,HERE+"/v4g"]
import swpid
for _ in range(90):
    try:
        if swpid.attach().RevisionNumber(): break
    except Exception: time.sleep(3)
from lib import *
import model as Mo, common as C
sw.CommandInProgress=False
R_="C:\\Users\\John\\Documents\\GitHub\\Robo-Arm\\"; D_=R_+"design\\Hand-V4-final-B\\"; SW_=D_+"solidworks\\"; PP=SW_+"parts\\"; os.makedirs(PP,exist_ok=True)
ON=R_+"cad\\One-finger test\\"; NB=R_+"cad\\N20 actuator B\\"
NATIVE=dict(PlateL=ON+"First Bone Plate Left",PlateR=ON+"First Bone Plate Right",Spacer=ON+"First Bone Spacer",MidL=ON+"Middle Bone Plate Left",MidR=ON+"Middle Bone Plate Right",Tip=ON+"Fingertip",LinkPIP=ON+"LinkPIP",LinkDIP=ON+"LinkDIP",Housing=NB+"Housing",Lid=NB+"Lid",Eye=NB+"Eye bolt M4x40",Motor=NB+"Motor N20 AliExpress encoder")
NICE=dict(IndexTip="Index Fingertip B",MiddleTip="Middle Fingertip",LittlePlateL="Little First Bone Plate Left",LittlePlateR="Little First Bone Plate Right",LittleSpacer="Little First Bone Spacer",LittleMidL="Little Middle Bone Plate Left",LittleMidR="Little Middle Bone Plate Right",MiddleMidL="Middle Finger Middle Plate Left",MiddleMidR="Middle Finger Middle Plate Right",LittleLinkPIP="Little LinkPIP",LittleLinkDIP="Little LinkDIP",MiddleLinkDIP="Middle LinkDIP",ThumbPlateL="Thumb Proximal Plate Left",ThumbPlateR="Thumb Proximal Plate Right",ThumbSpacer="Thumb Spacer",ThumbTip="Thumb Tip B",ThumbLink="Thumb Link")
OURS=dict(Palm="Palm B",ThumbBase="Thumb Base B",WristDisc="Wrist Disc B")
P4=np.array([[1.,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]])      # draft (x, y across, z up) -> SolidWorks (x, y up, z)
def meshpts(n):
    if n=="Motor": return None
    return np.load(f"v4g/mesh/{n}.npy").reshape(-1,3).astype(float)
def close_all(): sw.CloseAllDocuments(True)
def partbox(path):
    d=D(sw.OpenDoc6(path,1,1,"",I(),I())); assert d is not None,path
    b=np.array(d.GetPartBox(True))*1000; sw.CloseDoc(d.GetTitle); return b
close_all()      # my own copy only
paths={}
def part_path(n):
    if n in paths: return paths[n]
    if n in OURS: paths[n]=SW_+OURS[n]+".SLDPRT"; return paths[n]
    if n in NATIVE:
        src=NATIVE[n]+".SLDPRT"; dst=PP+os.path.basename(NATIVE[n])+".SLDPRT"; shutil.copy2(src,dst); m=meshpts(n)
        if m is None or np.abs(partbox(dst)-np.r_[m.min(0),m.max(0)]).max()<1.0: paths[n]=dst; return dst
        print("note:",n,"native file sits differently from its STEP, using the STEP",flush=True); os.remove(dst)
    nice=NICE.get(n,n); dst=PP+nice+".SLDPRT"
    step=D_+"step\\"+n+".step"
    if not os.path.exists(step):
        src=next(p for p in((R_+"cad\\One-finger test\\step\\"),(R_+"cad\\N20 actuator B\\step\\")) if os.path.exists(p+NATIVE[n].split("\\")[-1]+".STEP")); step=src+NATIVE[n].split("\\")[-1]+".STEP"
    e=I(); d=D(sw.LoadFile4(step,"r",D(sw.GetImportFileData(step)),e)); assert d is not None,(n,e.value)
    a,b=I(),I(); assert d.Extension.SaveAs3(dst,0,1,NO,NO,a,b),(n,a.value); sw.CloseDoc(d.GetTitle); paths[n]=dst; return dst
# servo envelope, built where it sits
x,y,z=C.XH,C.PIVOT[1],C.PIVOT[2]
sv=Part("Thumb Servo envelope B","#23262b"); sv.boss("xy",poly([(x-26,y-9.5),(x-3,y-9.5),(x-3,y+24.5),(x-26,y+24.5)]),z-10,z+10,"Servo body"); sv.finish(PP.rstrip("\\"))
close_all()
# motor position inside the actuator, read from the actuator assembly (opened read only)
a=D(sw.OpenDoc6(NB+"N20 Actuator B.SLDASM",2,1|2,"",I(),I())); assert a is not None
def mat(c):
    v=c.Transform2.ArrayData; M=np.eye(4); M[:3,:3]=np.array(v[:9]).reshape(3,3).T; M[:3,3]=np.array(v[9:12])*1000; return M
cs={D(c).Name2:D(c) for c in a.GetComponents(True)}
hs=next(v for k,v in cs.items() if k.startswith("Housing")); mo=next(v for k,v in cs.items() if k.startswith("Motor N20 AliExpress") or k.startswith("Motor N20"))
MOTOR=np.linalg.inv(mat(hs))@mat(mo); motor_file=mo.GetPathName
NATIVE["Motor"]=motor_file[:-7]
close_all()
# what goes where, in the open pose
lst=[("Palm",np.eye(4)),("WristDisc",np.eye(4))]
for f in("index","middle","ring","little"): lst+=Mo.finger(f,5)
lst+=Mo.thumb(5,0)
lst+=[("Motor",M@MOTOR) for n,M in list(lst) if n=="Housing"]
items=[]
for n,M in lst:
    T_=P4@M@np.linalg.inv(P4) if n in OURS else P4@M
    items.append((n,part_path(n),T_))
items.append(("Servo",PP+"Thumb Servo envelope B.SLDPRT",np.eye(4)))
print("parts ready:",len(set(p for _,p,_ in items)),"files,",len(items),"components",flush=True)
asm=D(sw.NewDocument(AT,0,0,0)); mu=D(sw.GetMathUtility); mu._FlagAsMethod("CreateTransform"); asm._FlagAsMethod("AddComponent5")
title=asm.GetTitle; opened=set(); placed=[]
for n,p,T_ in items:
    if p not in opened: assert sw.OpenDoc6(p,1,1,"",I(),I()) is not None,p; opened.add(p); sw.ActivateDoc3(title,False,0,I())
    c=D(asm.AddComponent5(p,0,"",False,"",0,0,0)); assert c is not None,p
    arr=[*T_[:3,:3].T.flatten(),*(T_[:3,3]*MM),1,0,0,0]
    c.Transform2=D(mu.CreateTransform(R8(arr))); placed.append((n,c,T_))
asm.ForceRebuild3(False)
bad=[]
for n,c,T_ in placed:
    if n in("Motor","Servo"): continue
    m=meshpts(n); 
    if n in OURS: m=m@P4[:3,:3].T
    q=m@T_[:3,:3].T+T_[:3,3]; want=np.r_[q.min(0),q.max(0)]; got=np.array(c.GetBox(False,False))*1000
    err=np.abs(got-want).max()
    if err>2.5: bad.append((n,c.Name2,round(float(err),1)))
print("components out of place:",bad or "none",flush=True)
out=SW_+"Hand V4 final B.SLDASM"; asm.ShowNamedView2("*Isometric",7); asm.ViewZoomtofit2()
e,w=I(),I(); assert asm.Extension.SaveAs3(out,0,1,NO,NO,e,w),e.value; print("saved",out,flush=True)
close_all(); sw.ExitApp(); print("closed my SolidWorks copy")
