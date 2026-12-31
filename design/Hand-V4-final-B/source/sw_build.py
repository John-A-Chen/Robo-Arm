"""Rebuild the palm, thumb base and wrist disc as native SolidWorks parts: walls on parallel planes, ribs across, cuts."""
import sys,os,re,math,time; HERE=os.path.abspath("."); sys.path[:0]=[HERE+"/sw",HERE]
src=open("v4g/gen.py",encoding="utf8").read()
i=src.index("\n",src.index("\nend=")+1)+1
patch='''
OPS=[]
def _rec(axis,cut):
    def f(n,a,b,o): OPS.append((n,axis,a,b,cut,o)); return ""
    return f
ey,ky,ez,kz,ex,kx=_rec("y",False),_rec("y",True),_rec("z",False),_rec("z",True),_rec("x",False),_rec("x",True)
def head(n,col): OPS.append(("__part__",n,col)); return ""
'''
G={"__name__":"gen"}; sys.argv=["gen","v4g/swtmp","PLA"]; exec(src[:i]+patch+src[i:],G); OPS=G["OPS"]
parts=[]
for op in OPS:
    if op[0]=="__part__": parts.append((op[1],op[2],[]))
    else: parts[-1][2].append(op)
num=r"(-?[\d.]+) mm"
def shapes(o):
    out=[]
    for s in re.split(r"\+(?=\s*(?:circle|rect|polygon|round))",o):
        s=s.strip()
        if s.startswith("polygon"): out.append(("poly",[(float(a),float(b)) for a,b in re.findall(r"\["+num+", "+num+r"\]",s)],0))
        elif s.startswith("circle"): r,x,y=map(float,re.findall(num,s)); out.append(("circle",(x,y,r),0))
        else:
            v=list(map(float,re.findall(num,s))); w,h,x,y=v[:4]; rr=v[4] if s.startswith("round") else 0
            out.append(("poly",[(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)],rr))
    return out
import swpid
for _ in range(60):
    try:
        if swpid.attach().RevisionNumber(): break
    except Exception: time.sleep(5)
import lib
def clean(pts):
    q=[]
    for p in pts:
        if not q or math.dist(p,q[-1])>.02: q.append(p)
    if math.dist(q[0],q[-1])<.02: q.pop()
    return q
lib.sw.CloseAllDocuments(True)      # only my own copy of SolidWorks
OUT=sys_out=os.path.abspath("C:/Users/John/Documents/GitHub/Robo-Arm/design/Hand-V4-final-B/solidworks"); os.makedirs(OUT,exist_ok=True)
NICE={"Palm":"Palm B","Thumb base":"Thumb Base B","Wrist disc":"Wrist Disc B"}
want=sys.argv_extra if hasattr(sys,"argv_extra") else os.environ.get("ONLY")
for name,col,ops in parts:
    if want and name not in want.split(","): continue
    p=lib.Part(NICE[name],col); skipped=[]
    for n,axis,a,b,cut,o in ops:
        plane,lo,hi={"y":("xz",-b,-a),"z":("xy",a,b),"x":("yz",a,b)}[axis]
        sh=shapes(o); groups=[sh] if cut and all(s[0]=="circle" for s in sh) else [[s] for s in sh]
        for k,g in enumerate(groups):
            title=(("Cut " if cut else "")+n.replace("_"," ")).strip()+("" if len(groups)==1 else f" {k+1}")
            if g[0][0]=="circle": draw=lib.circ(*[s[1] for s in g])
            else: draw=lib.poly(clean(g[0][1]),g[0][2])
            try: p.ext(plane,draw,lo,hi,title,cut=cut)
            except Exception as e: skipped.append((title,str(e)[:80]))
    print(name,"features skipped:",skipped or "none",flush=True)
    p.finish(OUT)
