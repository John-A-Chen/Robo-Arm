"""Assemble the LA-WR actuator from the shared parts, with one configuration per stroke.

Run (SolidWorks open, parts built):  python build_assembly.py
Each configuration (S10..S30) picks the matching tube and rod configurations and sets two mates:
  Distance1       housing to tube front end = stroke + 48.7
  LimitDistance1  end cap to rod-end hole: 8.8 retracted to 8.8 + stroke extended (drag the rod end to extend)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swlib import *
import pythoncom
import win32com.client as w

HERE = os.path.dirname(os.path.abspath(__file__))
ASM = os.path.join(HERE, "LAWR actuator.SLDASM")
STROKES = [10, 15, 20, 25, 30]
P = {k: os.path.join(HERE, f"LAWR {k}.SLDPRT") for k in ("housing", "cable", "outer tube", "end cap", "rod end", "inner rod")}
S0 = 20
tube_front = lambda s: s + 48.7          # = s + 57.5 - 5.8 - 3.0


def mate(doc, asm, a, b, kind, dist=0.0, hi=0.0, lo=0.0, flip=False):
    doc.ClearSelection2(True)
    select(doc, a + "@" + asm, "PLANE", False, 1)
    select(doc, b + "@" + asm, "PLANE", True, 1)
    m = doc.AddMate5(kind, 0, flip, dist * MM, hi * MM, lo * MM, 1, 1, 0, 0, 0, False, False, 0, byref_int())
    doc.ClearSelection2(True)
    if m is None:
        raise RuntimeError(f"mate failed {a} / {b}")
    return m


close_folder_docs(HERE)
for p in P.values():                                   # parts must be open for AddComponent
    sw.OpenDoc6(p, 1, 1, "", byref_int(), byref_int())
doc = sw.NewDocument(ASM_T, 0, 0, 0)
sw.ActivateDoc3(doc.GetTitle, False, 0, byref_int())
A = S0 + 57.5
place = {"housing": (0, 0, 0), "cable": (3.17, 7.4, 0), "outer tube": (tube_front(S0), 0, 0),
         "end cap": (tube_front(S0), 0, 0), "rod end": (A, 0, 0), "inner rod": (A, 0, 0)}
comp = {}
for k, (x, y, z) in place.items():
    comp[k] = doc.AddComponent5(P[k], 0, "", False, "", x * MM, y * MM, z * MM)
for k in ("outer tube", "inner rod"):
    comp[k].ReferencedConfiguration = f"S{S0}"
# AddComponent places a part by its bounding-box centre; put the housing origin on the assembly origin
# and the cable exactly on the exit boss (3.17 behind the rear hole... see build_parts.py), then fix both.
mu = sw.GetMathUtility
mu._FlagAsMethod("CreateTransform")
for k, (x, y, z) in (("housing", (0, 0, 0)), ("cable", (3.17, 7.4, 0))):
    comp[k].Transform2 = mu.CreateTransform(doubles([1, 0, 0, 0, 1, 0, 0, 0, 1, x * MM, y * MM, z * MM, 1, 0, 0, 0]))
save(doc, ASM)
asm = os.path.splitext(os.path.basename(ASM))[0]
n = {k: c.Name2 for k, c in comp.items()}
for k in ("housing", "cable"):                         # the housing and cable never move
    doc.ClearSelection2(True)
    select(doc, f"{n[k]}@{asm}", "COMPONENT")
    doc.FixComponent()
doc.ClearSelection2(True)

for plane in ("Front Plane", "Top Plane"):
    mate(doc, asm, f"{plane}@{n['housing']}", f"{plane}@{n['outer tube']}", 0)
    mate(doc, asm, f"{plane}@{n['outer tube']}", f"{plane}@{n['end cap']}", 0)
    mate(doc, asm, f"{plane}@{n['housing']}", f"{plane}@{n['rod end']}", 0)
    mate(doc, asm, f"{plane}@{n['rod end']}", f"{plane}@{n['inner rod']}", 0)
mate(doc, asm, f"Right Plane@{n['outer tube']}", f"Right Plane@{n['end cap']}", 0)
mate(doc, asm, f"Right Plane@{n['rod end']}", f"Right Plane@{n['inner rod']}", 0)
mate(doc, asm, f"Right Plane@{n['housing']}", f"Right Plane@{n['outer tube']}", 5, tube_front(S0))
# one limit mate per stroke (end cap to rod-end hole, 8.8 retracted to 8.8 + stroke), each live only in its configuration
for s in STROKES:
    mate(doc, asm, f"Right Plane@{n['end cap']}", f"Right Plane@{n['rod end']}", 5, 8.8, 8.8 + s, 8.8)
doc.ForceRebuild3(False)


def mates():
    out = []
    f = doc.FirstFeature
    while f:
        if f.GetTypeName2 == "MateGroup":
            sub = f.GetFirstSubFeature
            while sub:
                out.append(sub)
                sub = sub.GetNextSubFeature
        f = f.GetNextFeature
    return out


limits = [m for m in mates() if m.GetTypeName2 == "MateLimitDistanceDim"]
assert len(limits) == len(STROKES), [m.Name for m in limits]
for m, s in zip(limits, STROKES):
    m.Name = f"Stroke S{s}"
dist_name = next(m.Name for m in mates() if m.GetTypeName2 == "MateDistanceDim")
EMPTY = w.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, [])

for s in STROKES:
    add_config(doc, f"S{s}", f"{s} mm stroke")
    doc.ShowConfiguration2(f"S{s}")
    cs = {c.Name2: c for c in doc.GetComponents(True)}          # this configuration's components
    for k in ("outer tube", "inner rod"):
        cs[n[k]].ReferencedConfiguration = f"S{s}"
    set_dim(doc, f"D1@{dist_name}", tube_front(s), f"S{s}")
    for m in mates():
        if m.Name.startswith("Stroke S"):
            m.SetSuppression2(1 if m.Name == f"Stroke S{s}" else 0, 1, EMPTY)   # 1 = unsuppress, 0 = suppress; this configuration
    doc.ForceRebuild3(False)
doc.ShowConfiguration2(f"S{S0}")
doc.DeleteConfiguration2("Default")

# check every configuration, retracted
for s in STROKES:
    doc.ShowConfiguration2(f"S{s}"); doc.ForceRebuild3(False)
    cs = {c.Name2: c for c in doc.GetComponents(True)}
    x = lambda key: cs[n[key]].Transform2.ArrayData[9] / MM
    live = [m.Name for m in mates() if m.Name.startswith("Stroke S") and not m.IsSuppressed]
    tb = cs[n["outer tube"]].GetBox(False, False)
    print(f"S{s}: hole to hole {x('rod end') - x('housing'):.2f} (want {s + 57.5}), tube {cs[n['outer tube']].ReferencedConfiguration} "
          f"length {(tb[3] - tb[0]) / MM:.2f}, rod {cs[n['inner rod']].ReferencedConfiguration}, live limit {live}")
doc.ShowConfiguration2(f"S{S0}")
doc.ShowNamedView2("*Isometric", 7); doc.ViewZoomtofit2()
save(doc, ASM)
print("saved", ASM)
