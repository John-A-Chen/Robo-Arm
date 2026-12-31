# Hand-V4-final palm, thumb base and wrist disc. Built John's way: parallel walls, perpendicular ribs, thumb-side walls different.
# Frame: x to the fingertips, y to the thumb side, z back of the hand, middle knuckle at 0.
import sys,os,math,json
sys.path.insert(0,"v4g"); from common import *
import numpy as np
D,MAT=sys.argv[1:3]; os.makedirs(D+"/project",exist_ok=True); P=D+"/project/"
poly=lambda L:"polygon(["+", ".join(f"[{x:.3f} mm, {y:.3f} mm]" for x,y in L)+"])"
c=lambda r,x,y:f"circle(r: {r} mm, center: [{x:.3f} mm, {y:.3f} mm])"
rect=lambda x0,x1,y0,y1:f"rect({x1-x0:g} mm, {y1-y0:g} mm, center: [{(x0+x1)/2:g} mm, {(y0+y1)/2:g} mm])"
def S(pl,sg):
    def e(n,a,b,o): return f"  sketch {n}_s on {pl}({(a if sg>0 else -b):g} mm) {{ outline = {o} }}\n  {n} = extrude({n}_s, {b-a:g} mm)\n"
    def k(n,a,b,o): return f"  sketch {n}_s on {pl}({(b if sg>0 else -a):g} mm) {{ outline = {o} }}\n  {n} = cut({n}_s, depth: {b-a:g} mm)\n"
    return e,k
ey,ky=S("xz",-1); ez,kz=S("xy",1); ex,kx=S("yz",1)
dens={"PLA":"","ABS":"","PA6-CF":" (density: 0.00117 g/mm3)"}[MAT]
head=lambda n,col:f'partdown 3\npart "{n}" {{\n  material "{MAT}"{dens}\n  made by print(walls: 6, infill: 100, supports: false)\n  color "{col}"\n'
end="  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n}\n"
ZB=-20.; TOP=20.; WI=XH-26; WX=WI-8; TR=(-50.04,9.); PY,PZ=PIVOT[1],PIVOT[2]
WALLS=dict(little=(-56.3,-52.15),ring=(-33.45,-30.65),middle=(-11.95,-9.15),index=(9.55,12.35),thumb=(31.05,35.2))
front=[(8.2,-8),(8.7,0),(0,8.7),(-8,8.7),(-24,15),(-56.7,15),(-62,TOP),(WI,TOP)]
full=[(WI,ZB),(1,ZB)]+front
beside=[(-59,ZB),(1,ZB)]+front+[(WI,17),(-66,17),(-66,-11),(-59,-11)]        # wall 4: ends behind the fingers, carries on as a rail above the thumb bracket
outer=[(-40,ZB),(-20,ZB),(-9,-14),(1,-14)]+front+[(WI,14),(-64,14),(-57.2,9.8),(-57.2,-8),(-50,-8)]      # wall 5: full as far back as the thumb allows, then a rail
shape=dict(little=full,ring=full,middle=full,index=beside,thumb=outer)
cheek=[(-8.6,ZB),(1,ZB),(7.6,-7),(8.7,0),(-8.7,0),(-8.6,-1.6)]
p=head("Palm","#30343a")+"  // Five walls on parallel planes. Three are the same; the two by the thumb become rails behind the fingers\n"
for n,(a,b) in WALLS.items(): p+=ey(f"wall_{n}",a,b,f"{poly(shape[n])} + {c(8.7,0,0)}")
p+=ey("wall_thumb_outer",35.15,37.0,poly([(-40,ZB),(-20,ZB),(-9,-14),(1,-14)]+front+[(WI,14),(-64,14),(-58,9.8),(-55,9.8),(-52,1),(-46,-14)])+" + "+c(8.7,0,0))      # thicker outside, except where the thumb motor passes\np+="  // Knuckle blocks, one per finger\n"
for i,(f,y) in enumerate(FY.items()): p+=ey(f"knuckle_{f}",y-9.4,y+9.8,f"{poly([(q[0],max(q[1],-14)) for q in cheek] if f=='index' else cheek)} + {c(8.7,0,0)}")
p+="  // Ribs across the walls\n"
Y0,Y1=-56.3,35.2
p+=ez("rib_front",ZB,-15.5,rect(-40,-34,Y0,Y1))+ez("rib_front_wide",ZB,-15.5,rect(-34,-25,Y0,-9.15))
p+=ex("rib_rear",-66,-62,poly([(Y0,ZB),(-9.15,ZB),(-9.15,-11),(12.35,-11),(12.35,TOP),(Y0,TOP)]))+ez("strap_thumb",14,TOP,rect(-62.5,-59.6,9.55,Y1))+ex("rib_top",-66,-62,poly([(12,14),(Y1,14),(Y1,TOP),(12,TOP)]))      # notched where the thumb motor swings under
p+=ez("deck",17,TOP,rect(WI,-59.6,Y0,Y1))
p+=ez("floor",ZB,-16.5,rect(-59,-22,-9.15,12.35))+ez("floor_side",ZB,-16.5,rect(-64,-22,Y0,-9.15))+ez("floor_index",ZB,-16.5,rect(-51,-22,12.35,31.05))+ez("floor_rear",ZB,-17,rect(WI,-63,Y0,-9.15))+ez("gusset",ZB,-15.5,poly([(-34.5,12),(-27,12),(-34.5,19.5)]))
p+="  // Front pin of the thumb: a block on wall 4, between the index and middle actuators' back ends\n"
p+=ex("pin_boss",-66,-60,c(3.8,PY,PZ))      # round, so the horn screws pass outside it
p+=ex("end_wall",WX,WI,rect(Y0,37,ZB,TOP))
p+="  // Servo cradle behind the bracket, on the roll axis\n"
p+=ex("servo_face",XH-3,XH,rect(-9.15,37,-13,TOP))
p+=ez("servo_floor",-13,-10,rect(WI-.5,XH-2,-9.15,37))
p+=kz("tie_slot",-14,-9,rect(-104,-99,-.3,1.7))      # a cable tie holds the servo to the floor of the cradle
for f,y in FY.items():
    p+=ky(f"way_{f}",y-5.3,y+5.3,poly([(-9.5,-13),(-9.5,-24),(22,-24),(22,12),(-9.5,12)]))
    p+=ky(f"tips_{f}",y-(8.9 if f=="little" else 9.1),y+9.1,poly([(-22,-24),(-5,-24),(-5,-17.8),(-20.8,-17.8),(-22,-19)]) if f!="little" else poly([(-23.6,-30),(-2,-30),(-2,-10),(-23.6,-10)]))
p+=ky("tip_room_middle",-9.1,9.1,poly([(-36,-30),(-22,-30),(-22,-14.5),(-36,-14.5)]))      # the longest fingertip reaches furthest back
p+="  // Openings: matching windows in the deck and floor, cable holes through the rear rib\n"
for f,y in FY.items():
    p+=kz(f"window_{f}",TOP-4,TOP+1,"round("+rect(-102,-75,y-6,y+6)+", 2 mm)")
    if f!="index": p+=kx(f"wire_{f}",-67,-61,"round("+rect(y-6,y+6,-8,4)+", 2 mm)")
    if f!="index": p+=kz(f"floor_a_{f}",ZB-1,-15,"round("+rect(-56,-44,y-6,y+6)+", 2 mm)")
    if f in("little","ring"): p+=kz(f"floor_b_{f}",ZB-1,-15,"round("+rect(-100,-74,y-6,y+6)+", 2 mm)")
p+=kx("horn_way",XH-3.5,XH+.5,c(8.6,PY,PZ)+" + "+rect(PY,45,PZ-8.6,PZ+8.6))+kx("servo_body",XH-26,XH-3,rect(PY-9.6,PY+24.6,PZ-10.1,PZ+10.1))
p+="  // Rods slide in from the thumb side\n"
for n,rr,q in(("knuckle_rod",2.04,(0,0)),("link_rod",1.03,(-2.45,-7.3)),("rear_rod",2.05,TR)): p+=ky(n,-55.1,37,c(rr,*q))+ky(n+"_out",-61,-54.6,c(.8,*q))
p+=kx("thumb_pin",-66.5,-59.5,c(2.07,PY,PZ))
Q=4.243
p+=kx("horn_key",-67,-58,"+".join(c(1.9,PY-Q-.8,PZ+sy*Q) for sy in(1,-1)))      # a ball-end driver leans 2.4 degrees to pass beside the knuckle blocks
p+=kx("pin_rod",WX-1,WI+1,c(2.6,PY,PZ))      # the dowel is pushed in from the wrist end
p+="  // Wrist screws, nut slots and screw head pockets\n"
WR=[(17.,12.),(-37.5,12.),(17.,-16.),(-37.5,-16.)]
DY,DZ=-10.5,-4.
M6=[(DY+sx*17.678,DZ+sy*17.678) for sx in(1,-1) for sy in(1,-1)]
p+=kx("wrist_screws",WX-1,WI+1,"+".join(c(2.2,*q) for q in WR))
p+=kx("wrist_nuts",WX+3,WX+6.4,"+".join(rect(q[0]-3.6,q[0]+3.6,*((q[1]-3.6,TOP+1) if q[1]>-5 else (ZB-1,q[1]+3.6))) for q in WR))
p+=kx("m6_heads",WX-1,WI+.5,"+".join(c(5.4,*q) for q in M6))+kx("m6_keys",WI,XH+1,"+".join(c(3.3,*q) for q in M6 if q[1]>0))
p+=end
# ---- thumb bracket, in its own frame: X along the roll axis from the pivot, Y out from the axis, Z across the thumb
J=(JX,RAD); M=T(JX,RAD)@R(PITCH)
pt=lambda x,y:tuple((M@[x,y,0,1])[:2])
TP=pt(-50.04,9); AP=pt(-2.45,-7.3); X0=XH-PIVOT[0]
side=[(X0,-9),(14,-9),(14,27),(JX+8.7,RAD-10),(JX+8.7,RAD),(JX+4,RAD+8),(JX-8,RAD+8),(10,50),(X0,44)]
b=head("Thumb base","#2f62c8")+"  // Two matching side plates shaped as an L: out from the axis behind the fingers, then forward\n"
for n,z0,z1 in(("side_left",9.4,13.5),("side_right",-13.5,-9.4)): b+=ez(n,z0,z1,f"{poly(side)} + {c(8.7,*J)} + {c(3.6,*AP)}")
for n,z0,z1 in(("cheek_left",5.3,9.7),("cheek_right",-9.7,-5.3)): b+=ez(n,z0,z1,f"{poly([pt(-8.4,-6.5),pt(0,-8.7),pt(2,0),pt(-8.4,0)])} + {c(8.7,*J)} + {c(3.6,*AP)}")
b+=ez("back_plate",-13.5,13.5,rect(X0,X0+4,-10,44))
b+=ez("pin_plate",-13.5,13.5,rect(7.5,14.6,-9,12.5))
for n,rr,q in(("knuckle_pin",2.04,J),("link_pin",1.03,AP),("rear_pin",2.05,TP)): b+=kz(n,-14,14,c(rr,*q))
b+=kx("bush",X0-1,X0+4.5,c(2.52,0,0))+kx("front_pin",7,15,c(1.98,0,0))
q=4.243; b+=kx("horn_screws",X0-1,X0+4.5,"+".join(c(1.15,sx*q,sy*q) for sx in(1,-1) for sy in(1,-1)))
b+=kx("key_holes",7,15.5,"+".join(c(1.8,sx*q,sy*q) for sx in(1,-1) for sy in(1,-1)))+end
w=head("Wrist disc","#8a8f96")+ex("disc",WX-8,WX,c(36,DY,DZ))
w+=kx("m6",WX-9,WX+1,"+".join(c(3.3,*q) for q in M6))+kx("m4",WX-9,WX+1,"+".join(c(2.2,*q) for q in WR))+kx("m4_heads",WX-8.5,WX-3.5,"+".join(c(4.1,*q) for q in WR))+kx("cable",WX-9,WX+1,c(5,DY,DZ))+end
for n,t in(("palm.part",p),("thumb.part",b),("wrist.part",w)): open(P+n+".txt","w",encoding="utf8",newline="\n").write(t)
open(P+"main.asm.txt","w",newline="\n").write('partdown 3\nassembly "Hand" {\n  use palm = part("palm.part")\n  use thumb = part("thumb.part")\n  use wrist = part("wrist.part")\n  joint palm_at = fixed(world, palm.o, same_way: true)\n  joint wrist_at = fixed(palm.o, wrist.o, same_way: true)\n  joint thumb_at = fixed(world, thumb.o, same_way: true)\n}\n')
# ---- load tests: the same finger loads as version 3, on the new shape
n3=lambda v:[f"{x:.1f} N" if abs(x)>.05 else 0 for x in v]; m=lambda q:[f"{round(float(x),2)} mm" if x else 0 for x in q]
def state(TT,cl,k):
    kin.T=np.array(TT); kin.CLOSED=cl; setk_keep=(37.583,22.14,35.5,19.2)
    kin.P0=np.array([37.583,0.]); kin.Q0=np.array([22.138,-.398]); kin.C0=C0; kin.LP=35.5; kin.LD=19.2
    q=kin.solve([i*.5 for i in range(int(k*2)+2)])[int(k*2)]; u=np.array([math.cos(q["act"]),math.sin(q["act"])]); R_=q["R"]; return u,abs(R_[0]*u[1]-R_[1]*u[0])
F=((-74.1,141.5),(156.1,-140.4),(-99.8,-6.8)); O=((-91.4,-26.2),(189.7,44.7),(-99.2,-12.5))
def loads(k,G,N):
    A0,K0,T0=map(np.array,G); _,a0=state((-77.5,1.25),72.5,k); u,a=state(TR,45.,k); f=a/a0*N/100; Av=A0*f; t=-u*N; return Av,(A0+K0+T0)*f-Av-t,t
cl=[{"name":f"Screw {i+1}","faces":[m((WX+1.5,q[0],q[1]))]} for i,q in enumerate(WR)]
MID=[33.2,10.95,-10.55,-32.05,-53.6]; KN=[30,10.95,-10.55,-32.05,-51]
def test(nm,fing,k,G,N,side_=0,pk=0):
    W=[]; Av,K,t=loads(k,G,N); add=lambda na,q,v: W.append({"name":na,"faces":[m(q)],"force":n3(v),"supports":False}) if max(map(abs,v))>.05 else None
    for w in range(5):
        hi=w in fing; lo=(w-1) in fing
        c_=(.44 if hi else 0)+(.56 if lo else 0); h=(.5 if hi else 0)+(.5 if lo else 0)
        add(f"Rear rod {w+1}",(TR[0],MID[w],TR[1]),(t[0]*c_,0,t[1]*c_)); add(f"Link rod {w+1}",(-2.45,KN[w],-7.3),(Av[0]*h,0,Av[1]*h))
        sx={(4 if pk else 0):-1,(3 if pk else 1):1}.get(w,0)*side_*78/16; add(f"Knuckle {w+1}",(0,KN[w],0),(K[0]*h+sx,(-side_ if pk else side_) if w==(4 if pk else 0) else 0,K[1]*h))
    json.dump({"title":"Palm, "+nm,"inputs":[f"{N or side_} N"],"format":"5.0","target":2.5,"down":[0,0,0],"loadDuration":"60 s","body":"palm","maxDeflection":"0.5 mm","clamps":cl,"forces":W},open(P+f"palm_{nm}.test.txt","w"),indent=1)
test("fist4",(0,1,2,3),64,F,100); test("open4",(0,1,2,3),1,O,100); test("pinky160",(3,),64,F,160); test("side20",(),1,O,0,20); test("sideP",(),1,O,0,20,1)
json.dump({"title":"Palm, thumb servo at its limit","inputs":["8 N"],"format":"5.0","target":2.5,"down":[0,0,0],"loadDuration":"60 s","body":"palm","maxDeflection":"0.5 mm","clamps":cl,"forces":[{"name":na,"faces":[m(q)],"force":n3(v),"supports":False} for na,q,v in(("Front pin",(-63,PY,PZ+2.07),(0,18,8)),("Face screw, outer",(XH,PY+9,PZ-9.5),(0,-9,52)),("Face screw, inner",(XH,PY-15.4,PZ-9.5),(0,-9,-52)))]},open(P+"palm_servo8.test.txt","w"),indent=1)
# thumb base: held at the horn screws and the front pin
tcl=[{"name":f"Horn screw {i+1}","faces":[m((X0+1.7,sx*4.243,sy*4.243))]} for i,(sx,sy) in enumerate([(1,1),(1,-1),(-1,1),(-1,-1)])]+[{"name":"Front pin","faces":[m((12,0,-1.98))]}]
L_=math.radians(PITCH)
def ttest(nm,k,G,N,side_=0):
    W=[]; Av,K,t=loads(k,G,N) if N else (np.zeros(2),)*3; V=lambda f:(f[0]*math.cos(L_)-f[1]*math.sin(L_),f[0]*math.sin(L_)+f[1]*math.cos(L_))
    for w,(zk,zr) in enumerate(((-7.5,-11),(7.5,11))):
        for na,q,f,z in(("Rear pin",TP,t,zr),("Link pin",AP,Av,zk),("Knuckle",J,K,zk)):
            v=np.array(V(f))/2
            if na=="Knuckle": v=v+np.array(V(((-1 if w else 1)*side_*(26+27)/15,0)))
            u=[float(v[0]),float(v[1]),side_/2 if na=="Knuckle" else 0]
            if max(map(abs,u))>.05: W.append({"name":f"{na} {w+1}","faces":[m((q[0],q[1],z))],"force":n3(u),"supports":False})
    json.dump({"title":"Thumb base, "+nm,"inputs":[f"{N or side_} N"],"format":"5.0","target":2.5,"down":[0,0,-1],"loadDuration":"60 s","body":"thumb","maxDeflection":"0.5 mm","clamps":tcl,"forces":W},open(P+f"thumb_{nm}.test.txt","w"),indent=1)
ttest("grip",64,F,100); ttest("open",1,O,100); ttest("side",1,O,0,8)
