"""blender -b --python v4g/render.py -- <out prefix> <views> <finger curls i,m,r,l> <thumb roll> <thumb curl> [WxH]"""
import bpy,sys,os,math,numpy as np
from mathutils import Vector,Matrix
sys.path.insert(0,os.path.abspath("v4g")); import common as C, model as Mo
OUT,VIEWS,CU,ROLL,TC=sys.argv[sys.argv.index("--")+1:][:5]; CU=[float(x) for x in CU.split(",")]; CU=CU*4 if len(CU)==1 else CU; ROLL=float(ROLL); TC=float(TC); RES=sys.argv[-1] if "x" in sys.argv[-1] and sys.argv[-1][0].isdigit() else "1500x1100"
S=.1
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(n,c,r=.45,m=0):
    x=bpy.data.materials.new(n); x.use_nodes=True; b=x.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=r; b.inputs["Metallic"].default_value=m; return x
M=dict(white=mat("w",(.78,.79,.80),.42),grey=mat("g",(.33,.35,.38),.42),blue=mat("b",(.03,.12,.42),.4),orange=mat("o",(.72,.17,.03),.4),dark=mat("d",(.10,.12,.15),.5),case=mat("c",(.05,.055,.06),.42),lid=mat("l",(.16,.17,.19),.45),steel=mat("s",(.62,.63,.65),.25,1),brass=mat("br",(.65,.42,.13),.3,1),servo=mat("sv",(.025,.027,.03),.4),wrist=mat("wr",(.33,.35,.38),.45),motor=mat("mo",(.55,.56,.58),.3,1))
CA={}
def mesh(n):
    if n not in CA:
        T=np.load(f"v4g/mesh/{n}.npy").reshape(-1,3)*S; u,ix=np.unique(np.round(T,5),axis=0,return_inverse=True); F=ix.reshape(-1,3); F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
        me=bpy.data.meshes.new(n); me.from_pydata(u.tolist(),[],F.tolist()); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(28)); CA[n]=me
    return CA[n]
def boxm(n,x,y,z,a,b,c):
    v=[(x+i*a,y+j*b,z+k*c) for i in(0,1) for j in(0,1) for k in(0,1)]; me=bpy.data.meshes.new(n); me.from_pydata([[q*S for q in p] for p in v],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); return me
def cylm(n,p,ax,L,r,k=48):
    a=np.array(p,float); d=np.zeros(3); d[ax]=1; u=np.roll(d,1); w=np.roll(d,2); R=[a+r*(math.cos(2*math.pi*i/k)*u+math.sin(2*math.pi*i/k)*w) for i in range(k)]; V=R+[q+d*L for q in R]; F=[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]+[tuple(range(k))[::-1],tuple(range(k,2*k))]
    me=bpy.data.meshes.new(n); me.from_pydata([[q*S for q in p] for p in V],[],F); return me
def add(me,m,Mx,bev=0):
    o=bpy.data.objects.new(me.name,me); me=o.data; me.materials.clear(); me.materials.append(M[m]); sc.collection.objects.link(o); L=Mx.copy(); L.translation*=S; o.matrix_world=L
    if bev: b=o.modifiers.new("b","BEVEL"); b.width=bev*S; b.segments=3
    return o
mx=lambda a:Matrix([[float(v) for v in r] for r in a])
COL=dict(Palm="dark",ThumbBase="white",WristDisc="wrist",Housing="case",Lid="lid",Eye="steel")
def colour(n):
    if n in COL: return COL[n]
    if "Link" in n: return "blue" if "PIP" in n or n=="ThumbLink" else "orange"
    return "grey" if "Mid" in n else "white"
def place(lst):
    for n,T_ in lst:
        add(mesh(n),colour(n),mx(T_))
        if n=="Housing":
            add(cylm("motor",(-3.6,11.5,-1.5),0,9.4,5.6),"motor",mx(T_))
            add(boxm("plug",-9,17.7,-6.5,10.3,5.6,13),"case",mx(T_))
I=Matrix.Identity(4)
for i,f in enumerate(("index","middle","ring","little")):
    place(Mo.finger(f,CU[i]))
    add(cylm("axle",(0,0,-12),2,24,2),"steel",mx(C.finger_frame(f)))
place(Mo.thumb(TC,ROLL)); place([("Palm",np.eye(4)),("WristDisc",np.eye(4))])
x,y,z=C.XH,C.PIVOT[1],C.PIVOT[2]
add(boxm("servo",x-26,y-9.5,z-10,23,34,20),"servo",I,1.2); add(cylm("horn",(x,y,z),0,-3,8),"steel",I)
W=bpy.data.worlds.new("W"); sc.world=W; W.use_nodes=True; W.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); W.node_tree.nodes["Background"].inputs[1].default_value=.55
def area(loc,to,size,e):
    d=bpy.data.lights.new("a","AREA"); d.energy=e; d.size=size; o=bpy.data.objects.new("a",d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
area((8,16,20),(0,0,0),12,4200); area((-18,-14,12),(0,0,0),12,2600); area((10,-10,-16),(0,0,0),12,1800)
cam=bpy.data.cameras.new("C"); co=bpy.data.objects.new("C",cam); sc.collection.objects.link(co); sc.camera=co; cam.clip_end=900; cam.type="ORTHO"
V={"iso":((14,30,19),(-1.9,1.6,-.6),27),"top":((0,0,60),(-1.9,1.8,0),28),"under":((8,16,-34),(-1.9,1.8,-.6),27),"side":((-1.9,60,-1.5),(-1.9,0,-1.5),27),"palm3":((22,24,20),(-5.6,-1,0),20),"pinch":((-2,60,-1.5),(1,0,-2.5),15),"ok":((20,48,10),(.5,2,-2),17),"front":((60,14,10),(-1,1.8,-1.5),21)}
sc.render.engine="BLENDER_EEVEE"; sc.eevee.taa_render_samples=48; sc.eevee.use_raytracing=True; sc.render.resolution_x,sc.render.resolution_y=[int(q) for q in RES.split("x")]; sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"; sc.render.film_transparent=True; sc.render.image_settings.file_format="PNG"
if os.environ.get("ONLY"):
    for o in sc.objects:
        if o.type=="MESH" and not any(o.data.name.startswith(k) for k in os.environ["ONLY"].split(",")): o.hide_render=True
for v in VIEWS.split(","):
    l,t,w=V[v]
    co.location=l; co.rotation_euler=(Vector(t)-Vector(l)).to_track_quat("-Z","Y").to_euler()
    if v=="top": co.location=(t[0],t[1],60); co.rotation_euler=(0,0,-math.pi/2)
    cam.ortho_scale=w*float(os.environ.get("PULL","1")); sc.render.filepath=os.path.abspath(f"{OUT}_{v}.png"); bpy.ops.render.render(write_still=True)
