"""Build fit-check models of the 12 V "LA-WR" mini linear actuator (AliExpress item 1005004992339791,
seller Electrical Kingdom) in SolidWorks.

Run (SolidWorks open):  python "cad/Shared/LA-WR mini actuator/build_lawr.py" [stroke ...]
Makes, per stroke: LAWR-S<stroke>-body.SLDPRT, LAWR-S<stroke>-rod.SLDPRT and LAWR-S<stroke>.SLDASM,
with the rod on a limit-distance mate so it slides between retracted and extended.

Source: the "Outline Dimension Drawing" on the listing (read 1 Dec 2026). Units mm.
  Labelled: retracted hole-to-hole = stroke + 57.5; two holes 4.2; housing 37.5 long and 15 thick;
  end view 20 wide; rear tab 10 wide and 7.9 thick; rod eye 9 wide and 6 thick.
  The drawing also labels the housing "30" tall, but the drawing is to scale and measures 20 there,
  matching the 20 mm end view, so 20 is used.
  Measured off the drawing at its scale (about 5.87 px per mm): rear tab starts 4.3 behind the rear hole,
  housing starts 4.77 in front of it; tube about 13 x 10.5; front hole 5.8 beyond the tube end.
  Estimated: rod 6 x 6, 7 mm of rod left in the tube at full extension, square ends instead of round,
  everything centred on the axis. No cable.
  Listing strokes: 10, 15, 20, 25 mm; the seller's table lists 30 to 150 mm for the same family.
Axes: actuator along +X. Origin of the body = rear hole centre; origin of the rod = front hole centre.
Hole axes along Z.
"""
import os, sys
import pythoncom
import win32com.client as w

OUT = os.path.dirname(os.path.abspath(__file__))
STROKES = [int(s) for s in sys.argv[1:]] or [10, 15, 20, 25, 30]
MM = 0.001
NOTHING = w.VARIANT(pythoncom.VT_DISPATCH, None)

sw = w.GetActiveObject("SldWorks.Application")
PART_T = sw.GetUserPreferenceStringValue(8)
ASM_T = sw.GetUserPreferenceStringValue(9)


def select(doc, name, kind, append=False, mark=0):
    ok = doc.Extension.SelectByID2(name, kind, 0, 0, 0, append, mark, NOTHING, 0)
    if not ok:
        raise RuntimeError(f"could not select {name}")


def sketch(doc, plane, draw):
    doc.ClearSelection2(True)
    select(doc, plane, "PLANE")
    sm = doc.SketchManager
    sm.InsertSketch(True)
    sm.AddToDB = True
    draw(sm)
    sm.AddToDB = False
    sm.InsertSketch(True)              # close the sketch; it stays selected for the feature


def rect(sm, x0, y0, x1, y1):
    sm.CreateCornerRectangle(x0 * MM, y0 * MM, 0, x1 * MM, y1 * MM, 0)


def circle(sm, x, y, r):
    sm.CreateCircleByRadius(x * MM, y * MM, 0, r * MM)


def extrude(doc, depth, mid=False, start=0.0):
    """Blind or mid-plane boss; `start` offsets the start from the sketch plane along its normal."""
    f = doc.FeatureManager.FeatureExtrusion2(
        True, False, False, 6 if mid else 0, 0, depth * MM, 0, False, False, False, False, 0, 0,
        False, False, False, False, True, True, True, 3 if start else 0, start * MM, False)
    if f is None:
        raise RuntimeError("extrusion failed")
    return f


def new_part():
    doc = sw.NewDocument(PART_T, 0, 0, 0)
    if doc is None:
        raise RuntimeError("could not create a part")
    return doc


def save(doc, path):
    errs = w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    warns = w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    ok = doc.Extension.SaveAs3(path, 0, 1, NOTHING, NOTHING, errs, warns)   # 1 = silent
    if not ok:
        raise RuntimeError(f"save failed {path}: {errs.value}")


def box(doc):
    b = doc.GetPartBox(True)
    return [round(v / MM, 2) for v in b]


def body(stroke):
    A = stroke + 57.5
    h0, h1 = 4.77, 4.77 + 37.5                   # housing
    t1 = A - 5.8                                 # tube end
    doc = new_part()
    # rear tab with the rear hole: 10 wide (Y), 7.9 thick (Z)
    sketch(doc, "Front Plane", lambda sm: (rect(sm, -4.3, -5.0, h0, 5.0), circle(sm, 0, 0, 2.1)))
    extrude(doc, 7.9, mid=True)
    # housing: 20 tall (Y) x 15 thick (Z)
    sketch(doc, "Front Plane", lambda sm: rect(sm, h0, -10.0, h1, 10.0))
    extrude(doc, 15, mid=True)
    # aluminium tube along X, about 13 x 10.5, with a 6.4 mm square bore for the rod
    sketch(doc, "Right Plane", lambda sm: (rect(sm, -5.25, -6.5, 5.25, 6.5), rect(sm, -3.2, -3.2, 3.2, 3.2)))
    extrude(doc, t1 - h1, start=h1)
    doc.ForceRebuild3(False)
    return doc


def rod(stroke):
    L = stroke + 7.0                             # 7 mm stays in the tube at full extension
    doc = new_part()
    # rod eye: 9 wide (Y), 6 thick (Z), hole 4.2, from the tube end to 4.5 past the hole
    sketch(doc, "Front Plane", lambda sm: (rect(sm, -5.8, -4.5, 4.5, 4.5), circle(sm, 0, 0, 2.1)))
    extrude(doc, 6, mid=True)
    sketch(doc, "Front Plane", lambda sm: rect(sm, -5.8 - L, -3.0, -5.8, 3.0))
    extrude(doc, 6, mid=True)
    doc.ForceRebuild3(False)
    return doc


def assembly(stroke, body_path, rod_path, asm_path):
    A = stroke + 57.5
    doc = sw.NewDocument(ASM_T, 0, 0, 0)
    for p in (body_path, rod_path):
        sw.OpenDoc6(p, 1, 1, "", w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0), w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0))
    sw.ActivateDoc3(doc.GetTitle, False, 0, w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0))
    b = doc.AddComponent5(body_path, 0, "", False, "", 0, 0, 0)
    r = doc.AddComponent5(rod_path, 0, "", False, "", A * MM, 0, 0)
    save(doc, asm_path)                                          # selection names need the saved title
    asm_name = os.path.splitext(os.path.basename(asm_path))[0]
    bn, rn = b.Name2, r.Name2
    doc.ClearSelection2(True)                                    # the body is the fixed part
    select(doc, f"{bn}@{asm_name}", "COMPONENT")
    doc.FixComponent()
    err = w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    for plane in ("Front Plane", "Top Plane"):                  # keep the rod on the axis, holes parallel
        doc.ClearSelection2(True)
        select(doc, f"{plane}@{bn}@{asm_name}", "PLANE", False, 1)
        select(doc, f"{plane}@{rn}@{asm_name}", "PLANE", True, 1)
        doc.AddMate5(0, 0, False, 0, 0, 0, 1, 1, 0, 0, 0, False, False, 0, err)
    doc.ClearSelection2(True)                                    # hole-to-hole distance, retracted to extended
    select(doc, f"Right Plane@{bn}@{asm_name}", "PLANE", False, 1)
    select(doc, f"Right Plane@{rn}@{asm_name}", "PLANE", True, 1)
    doc.AddMate5(5, 0, False, A * MM, (A + stroke) * MM, A * MM, 1, 1, 0, 0, 0, False, False, 0, err)
    doc.ForceRebuild3(False)
    save(doc, asm_path)
    return doc


for d in list(sw.GetDocuments):                                 # earlier copies of these files must be closed to overwrite
    if OUT.lower() in (d.GetPathName or "").lower():
        sw.CloseDoc(d.GetTitle)
opened = []
try:
    for s in STROKES:
        bp, rp, ap = (os.path.join(OUT, f"LAWR-S{s}-{n}") for n in ("body.SLDPRT", "rod.SLDPRT", "")
                      )
        ap = os.path.join(OUT, f"LAWR-S{s}.SLDASM")
        d = body(s); save(d, bp); print(f"S{s} body box (mm)", box(d)); opened.append(d.GetTitle)
        d = rod(s); save(d, rp); print(f"S{s} rod box (mm)", box(d)); opened.append(d.GetTitle)
        for t in opened: sw.CloseDoc(t)
        opened = []
        d = assembly(s, bp, rp, ap); opened.append(d.GetTitle)
        print(f"S{s} assembly saved, mates:", d.GetFeatureCount)
        for t in opened: sw.CloseDoc(t)
        opened = []
        for p in (bp, rp):
            sw.CloseDoc(os.path.basename(p))
finally:
    for t in opened:
        sw.CloseDoc(t)
print("documents open now:", sw.GetDocumentCount)
