"""Build fit-check models of the Glideforce GF01 micro linear actuator in SolidWorks.

Run (SolidWorks open):  python "cad/Shared/Glideforce GF01/build_gf01.py" [stroke ...]
Makes, per stroke: GF01-S<stroke>-body.SLDPRT, GF01-S<stroke>-rod.SLDPRT and GF01-S<stroke>.SLDASM,
with the rod on a limit-distance mate so it slides between retracted and extended.

Source: Pololu / Concentric GF01 datasheet rev 20240417, page 3. Units mm.
  From the drawing: retracted hole-to-hole A = stroke + 57 (10 mm: 67, 30 mm: 87); holes 4.25 mm;
  housing 41.85 long, 21 x 16; rear tab 7.75 past the housing, hole 4.25 from its end, 9.1 wide, 10 thick;
  front tab 8.9 long and wide, 6 thick, hole 4 from where it meets the collar; collar 14.2 tall.
  Estimated (not dimensioned on the drawing): collar 12 thick and 9 long, tube 10 x 9, rod 6 x 6,
  everything centred on the actuator axis, square ends instead of rounded ones. No cable.
  Glideforce makes 10, 30, 50 and 100 mm strokes. 20 mm is built from the same rule and is not a real part.
Axes: actuator along +X. Origin of the body = rear hole centre; origin of the rod = front hole centre.
Hole axes along Z.
"""
import os, sys
import pythoncom
import win32com.client as w

OUT = os.path.dirname(os.path.abspath(__file__))
STROKES = [int(s) for s in sys.argv[1:]] or [10, 20, 30]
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
    A = stroke + 57.0
    junction = A - 4.0                           # where the front tab meets the collar, retracted
    h0, h1 = 3.5, 3.5 + 41.85                    # housing
    c0, c1 = junction - 9.0, junction            # collar
    doc = new_part()
    # rear tab with the rear hole, 10 thick
    sketch(doc, "Front Plane", lambda sm: (rect(sm, -4.25, -4.55, h0, 4.55), circle(sm, 0, 0, 2.125)))
    extrude(doc, 10, mid=True)
    # housing, 21 tall (Y) x 16 thick (Z)
    sketch(doc, "Front Plane", lambda sm: rect(sm, h0, -10.5, h1, 10.5))
    extrude(doc, 16, mid=True)
    # tube and collar along X, with a 6.4 mm square bore for the rod
    sketch(doc, "Right Plane", lambda sm: (rect(sm, -4.5, -5, 4.5, 5), rect(sm, -3.2, -3.2, 3.2, 3.2)))
    extrude(doc, c0 - h1, start=h1)
    sketch(doc, "Right Plane", lambda sm: (rect(sm, -6, -7.1, 6, 7.1), rect(sm, -3.2, -3.2, 3.2, 3.2)))
    extrude(doc, c1 - c0, start=c0)
    doc.ForceRebuild3(False)
    return doc


def rod(stroke):
    L = stroke + 7.0                             # 7 mm stays engaged at full extension
    doc = new_part()
    sketch(doc, "Front Plane", lambda sm: (rect(sm, -4.0, -4.45, 4.9, 4.45), circle(sm, 0, 0, 2.125)))
    extrude(doc, 6, mid=True)
    sketch(doc, "Front Plane", lambda sm: rect(sm, -4.0 - L, -3.0, -4.0, 3.0))
    extrude(doc, 6, mid=True)
    doc.ForceRebuild3(False)
    return doc


def assembly(stroke, body_path, rod_path, asm_path):
    A = stroke + 57.0
    doc = sw.NewDocument(ASM_T, 0, 0, 0)
    for p in (body_path, rod_path):
        sw.OpenDoc6(p, 1, 1, "", w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0), w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0))
    sw.ActivateDoc3(doc.GetTitle, False, 0, w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0))
    b = doc.AddComponent5(body_path, 0, "", False, "", 0, 0, 0)
    r = doc.AddComponent5(rod_path, 0, "", False, "", A * MM, 0, 0)
    save(doc, asm_path)                                          # selection names need the saved title
    asm_name = os.path.splitext(os.path.basename(asm_path))[0]
    bn, rn = b.Name2, r.Name2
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
        bp, rp, ap = (os.path.join(OUT, f"GF01-S{s}-{n}") for n in ("body.SLDPRT", "rod.SLDPRT", "")
                      )
        ap = os.path.join(OUT, f"GF01-S{s}.SLDASM")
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
