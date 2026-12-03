"""Small helpers for building SolidWorks parts from Python (pywin32), in millimetres."""
import os, math
import pythoncom
import win32com.client as w

MM = 0.001
NOTHING = w.VARIANT(pythoncom.VT_DISPATCH, None)
sw = w.dynamic.Dispatch(w.GetActiveObject("SldWorks.Application")._oleobj_)   # late-bound, so properties read without ()
PART_T = sw.GetUserPreferenceStringValue(8)
ASM_T = sw.GetUserPreferenceStringValue(9)


def byref_int():
    return w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)


def doubles(seq):
    return w.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, list(seq))


def select(doc, name, kind, append=False, mark=0):
    if not doc.Extension.SelectByID2(name, kind, 0, 0, 0, append, mark, NOTHING, 0):
        raise RuntimeError(f"could not select {name} ({kind})")


def sketch(doc, plane, draw):
    doc.ClearSelection2(True)
    select(doc, plane, "PLANE")
    sm = doc.SketchManager
    sm.InsertSketch(True)
    sm.AddToDB = True
    draw(sm)
    sm.AddToDB = False
    sm.InsertSketch(True)


def line(sm, a, b):
    sm.CreateLine(a[0] * MM, a[1] * MM, 0, b[0] * MM, b[1] * MM, 0)


def arc(sm, c, a, b, ccw=True):
    sm.CreateArc(c[0] * MM, c[1] * MM, 0, a[0] * MM, a[1] * MM, 0, b[0] * MM, b[1] * MM, 0, 1 if ccw else -1)


def circle(sm, x, y, r):
    sm.CreateCircleByRadius(x * MM, y * MM, 0, r * MM)


def rrect(sm, x0, y0, x1, y1, r):
    """Rectangle with rounded corners, drawn counter-clockwise."""
    if r <= 0:
        sm.CreateCornerRectangle(x0 * MM, y0 * MM, 0, x1 * MM, y1 * MM, 0)
        return
    line(sm, (x0 + r, y0), (x1 - r, y0)); arc(sm, (x1 - r, y0 + r), (x1 - r, y0), (x1, y0 + r))
    line(sm, (x1, y0 + r), (x1, y1 - r)); arc(sm, (x1 - r, y1 - r), (x1, y1 - r), (x1 - r, y1))
    line(sm, (x1 - r, y1), (x0 + r, y1)); arc(sm, (x0 + r, y1 - r), (x0 + r, y1), (x0, y1 - r))
    line(sm, (x0, y1 - r), (x0, y0 + r)); arc(sm, (x0 + r, y0 + r), (x0, y0 + r), (x0 + r, y0))


def ear(sm, xh, half_w, x_root, hole_r, rear=True):
    """Flat ear: full round end centred on the hole at xh, straight sides out to x_root, with the hole."""
    s = -1 if rear else 1
    line(sm, (xh, half_w), (x_root, half_w))
    line(sm, (x_root, half_w), (x_root, -half_w))
    line(sm, (x_root, -half_w), (xh, -half_w))
    if rear:
        arc(sm, (xh, 0), (xh, -half_w), (xh, half_w), ccw=False)
    else:
        arc(sm, (xh, 0), (xh, -half_w), (xh, half_w), ccw=True)
    circle(sm, xh, 0, hole_r)


def extrude(doc, depth, mid=False, start=0.0, flip=False):
    f = doc.FeatureManager.FeatureExtrusion2(
        True, False, flip, 6 if mid else 0, 0, depth * MM, 0, False, False, False, False, 0, 0,
        False, False, False, False, True, True, True, 3 if start else 0, start * MM, False)
    if f is None:
        raise RuntimeError("extrusion failed")
    return f


def cut(doc, depth, through=False, flip=False, mid=False):
    f = doc.FeatureManager.FeatureCut4(
        True, False, flip, 1 if through else (6 if mid else 0), 0, depth * MM, 0, False, False, False, False, 0, 0,
        False, False, False, False, False, True, True, True, True, False, 0, 0, False, False)
    if f is None:
        raise RuntimeError("cut failed")
    return f


def plane_offset(doc, base, dist, name, flip=False):
    doc.ClearSelection2(True)
    select(doc, base, "PLANE", False, 0)
    p = doc.FeatureManager.InsertRefPlane(8 + (256 if flip else 0), dist * MM, 0, 0, 0, 0)   # 8 = distance, 256 = flip side
    if p is None:
        raise RuntimeError("plane failed")
    p.Name = name
    return p


def fillet_feature_edges(doc, feat, r, keep=lambda e: True):
    """Fillet the edges of the faces a feature created (filtered by `keep`)."""
    doc.ClearSelection2(True)
    edges = []
    for f in feat.GetFaces or []:
        for e in f.GetEdges or []:
            if keep(e) and all(e is not x for x in edges):
                edges.append(e)
    sel = doc.SelectionManager.CreateSelectData
    n = 0
    for e in edges:
        if e.Select4(True, sel):
            n += 1
    f = doc.FeatureManager.FeatureFillet3(195, r * MM, 0, 0, 0, 0, 0)
    doc.ClearSelection2(True)
    return f, n


def edge_is_line_along(axis):
    def keep(e):
        c = e.GetCurve
        if not c.IsLine:
            return False
        p = c.LineParams   # point(3), direction(3)
        d = [abs(v) for v in p[3:6]]
        return d[axis] > 0.99
    return keep


def colour(doc_or_feat, rgb, spec=0.3, shine=0.3):
    vals = doubles([rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 1.0, 1.0, spec, shine, 0.0, 0.0])
    doc_or_feat.MaterialPropertyValues = vals


def material(doc, name):
    doc.SetMaterialPropertyName2("", "solidworks materials.sldmat", name)
    db = w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BSTR, "")
    return doc.GetMaterialPropertyName2("", db)


def new_part():
    d = sw.NewDocument(PART_T, 0, 0, 0)
    if d is None:
        raise RuntimeError("could not create a part")
    return d


def save(doc, path):
    e, wn = byref_int(), byref_int()
    if not doc.Extension.SaveAs3(path, 0, 1, NOTHING, NOTHING, e, wn):
        raise RuntimeError(f"save failed {path}: {e.value}")


def close_folder_docs(folder):
    for d in list(sw.GetDocuments or []):
        if folder.lower() in (d.GetPathName or "").lower():
            sw.CloseDoc(d.GetTitle)


def add_config(doc, name, desc=""):
    c = doc.ConfigurationManager.AddConfiguration2(name, desc, "", 0, "", "", True)
    if c is None:
        raise RuntimeError(f"config {name} failed")
    return c


def set_dim(doc, dim_name, value_mm, config):
    d = doc.Parameter(dim_name)
    if d is None:
        raise RuntimeError(f"no dimension {dim_name}")
    doc.ShowConfiguration2(config)
    return d.SetSystemValue3(value_mm * MM, 1, w.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, [config]))   # 1 = this configuration only
