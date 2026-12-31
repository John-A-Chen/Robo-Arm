import sys,json,numpy as np; sys.path.insert(0,"v4f"); from common import *
CU=np.arange(0,64.1,1.)
def ang(S): a=np.unwrap([s["a2"]-s["a1"] for s in S]); b=np.unwrap([s["a3"]-s["a2"] for s in S]); return np.degrees(a),np.degrees(b)
setk(P0,22.14,35.5,19.2); ref=kin.solve(CU); pip0,dip0=ang(ref)
out={"index":(35.5,19.2),"ring":(35.5,19.2)}
for f in("middle","little","thumb"):
    L1,L2,_=LEN[f]
    def err(LP,LD):
        setk(L1,L2 or 22.14,LP,LD); S=kin.solve(CU); p,d=ang(S)
        return float(np.sqrt(np.mean((p-pip0)**2))), float(np.sqrt(np.mean((d-dip0)**2))) if L2 else 0.
    base=35.5-(P0-L1); LP=min(np.arange(base-2,base+2.01,.02),key=lambda v:err(v,19.2-(22.14-(L2 or 22.14)))[0]); LD=None
    if L2: LD=min(np.arange(19.2-(22.14-L2)-3,19.2-(22.14-L2)+3.01,.02),key=lambda v:err(LP,v)[1])
    e=err(LP,LD or 19.2); out[f]=(round(float(LP),2),round(float(LD),2) if LD is not None else None); print(f,"LinkPIP %.2f LinkDIP %s | curl matches the index within %.1f / %.1f deg"%(LP,None if LD is None else round(float(LD),2),*e))
json.dump(out,open("v4f/links.json","w"))
