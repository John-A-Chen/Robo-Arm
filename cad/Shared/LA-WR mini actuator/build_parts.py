"""Build the shared parts of the LA-WR mini linear actuator in SolidWorks.

Run (SolidWorks open):  python build_parts.py [part ...]     parts: body tube cap rod rodend cable

Sources: the outline drawing and photos on AliExpress item 1005004992339791 (read 1 Dec 2026).
  Labelled: hole-to-hole retracted = stroke + 57.5; holes 4.2; housing 37.5 long, 15 thick, 20 wide (drawn
  to scale; the "30" label disagrees with the drawing and the end view); rear ear 10 wide, 7.9 thick;
  rod eye 9 wide, 6 thick.
  Measured off the drawing: housing starts 4.77 in front of the rear hole; tube about 13 x 10.5;
  front hole 5.8 beyond the tube end.
  From the photos, estimated: housing edges R1 along its thickness and R0.6 elsewhere; full round ends
  on both ears; tube corners R3 with a 1 mm wall; a 3 mm black end cap; a 2 mm plug hole 4 mm from the
  tube front; round 6 mm steel inner rod; cable exit on the rear face beside the ear; four screws on the
  face opposite the label.
Units mm. Actuator along +X; hole axes along Z. Strokes as configurations: S10, S15, S20, S25, S30.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swlib import *

HERE = os.path.dirname(os.path.abspath(__file__))
STROKES = [10, 15, 20, 25, 30]
H0, H1 = 4.77, 4.77 + 37.5           # housing, from the rear hole
TUBE_Y, TUBE_Z, TUBE_R, WALL = 6.5, 5.25, 3.0, 1.0
CAP = 3.0
BLACK, ALU, STEEL, RED = (28, 28, 30), (205, 207, 212), (190, 192, 196), (200, 30, 40)
tube_len = lambda s: s + 57.5 - 5.8 - CAP - H1          # = s + 6.43
rod_len = lambda s: s + 9.0


def configs(doc, dim, value_of):
    """Add S10..S30 configurations; `dim` takes value_of(stroke) in each."""
    for s in STROKES:
        add_config(doc, f"S{s}", f"{s} mm stroke")
        set_dim(doc, dim, value_of(s), f"S{s}")
    doc.ShowConfiguration2("S20")
    doc.DeleteConfiguration2("Default")
    for s in STROKES:                                     # check each configuration's length
        doc.ShowConfiguration2(f"S{s}"); doc.ForceRebuild3(False)
        b = doc.GetPartBox(True)
        print(f"    S{s}: length {round((b[3] - b[0]) / MM, 2)} mm (want {round(value_of(s), 2)})")
    doc.ShowConfiguration2("S20")


def body():
    d = new_part()
    sketch(d, "Front Plane", lambda sm: rrect(sm, H0, -10, H1, 10, 1.0))
    housing = extrude(d, 15, mid=True)
    f, n = fillet_feature_edges(d, housing, 0.6, keep=lambda e: not edge_is_line_along(2)(e))
    print("  housing fillet edges", n, "ok" if f else "FAILED")
    # rear ear with a full round end, 1 mm into the housing
    sketch(d, "Front Plane", lambda sm: ear(sm, 0, 5.0, H0 + 1.0, 2.1, rear=True))
    extrude(d, 7.9, mid=True)
    # cable exit boss on the rear face, beside the ear
    sketch(d, "Right Plane", lambda sm: circle(sm, 0, 7.4, 1.9))
    extrude(d, 1.6, start=H0 - 1.6)
    # four screw recesses on the -Z face
    plane_offset(d, "Front Plane", 7.5, "Screw face")
    sketch(d, "Screw face", lambda sm: [circle(sm, x, y, 1.2) for x in (H0 + 2.6, H1 - 2.6) for y in (-7.6, 7.6)])
    cut(d, 0.6)
    d.ClearSelection2(True)
    print("  material", material(d, "ABS"))
    colour(d, BLACK, spec=0.25, shine=0.2)
    return d


def tube():
    d = new_part()
    sketch(d, "Right Plane", lambda sm: (rrect(sm, -TUBE_Z, -TUBE_Y, TUBE_Z, TUBE_Y, TUBE_R),
                                          rrect(sm, -TUBE_Z + WALL, -TUBE_Y + WALL, TUBE_Z - WALL, TUBE_Y - WALL, TUBE_R - WALL)))
    extrude(d, tube_len(20), flip=True)                  # from its front end (origin) back along -X
    sketch(d, "Front Plane", lambda sm: circle(sm, -4.0, 0, 1.0))
    cut(d, 6.0)                                          # plug hole through the +Z wall only
    print("  material", material(d, "6061 Alloy"))
    colour(d, ALU, spec=0.8, shine=0.6)
    configs(d, "D1@Boss-Extrude1", tube_len)
    return d


def cap():
    d = new_part()
    sketch(d, "Right Plane", lambda sm: (rrect(sm, -TUBE_Z, -TUBE_Y, TUBE_Z, TUBE_Y, TUBE_R), circle(sm, 0, 0, 3.2)))
    extrude(d, CAP)
    print("  material", material(d, "ABS"))
    colour(d, BLACK, spec=0.25, shine=0.2)
    return d


def rod():
    d = new_part()
    plane_offset(d, "Right Plane", 4.8, "Rod front", flip=True)
    sketch(d, "Rod front", lambda sm: circle(sm, 0, 0, 3.0))
    extrude(d, rod_len(20), flip=True)
    print("  material", material(d, "AISI 304"))
    colour(d, STEEL, spec=0.9, shine=0.7)
    configs(d, "D1@Boss-Extrude1", rod_len)
    return d


def rodend():
    d = new_part()
    sketch(d, "Front Plane", lambda sm: ear(sm, 0, 4.5, -5.8, 2.1, rear=False))
    paddle = extrude(d, 6, mid=True)
    f, n = fillet_feature_edges(d, paddle, 0.5, keep=lambda e: not edge_is_line_along(2)(e) and abs(e.GetCurve.CircleParams[6] - 2.1 * MM) > 1e-5 if e.GetCurve.IsCircle else not edge_is_line_along(2)(e))
    print("  paddle fillet edges", n, "ok" if f else "FAILED")
    print("  material", material(d, "Nylon 6/10"))
    colour(d, BLACK, spec=0.2, shine=0.15)
    return d


def cable():
    d = new_part()
    feats = []
    for y in (0.7, -0.7):
        sketch(d, "Right Plane", lambda sm, y=y: circle(sm, 0, y, 0.65))
        feats.append(extrude(d, 40, flip=True))
    print("  material", material(d, "PVC Rigid"))
    for f, rgb in zip(feats, (RED, (20, 20, 22))):
        f.SetMaterialPropertyValues2(doubles([rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 1, 1, 0.3, 0.3, 0, 0]), 1, NOTHING)
    return d


PARTS = {"body": body, "tube": tube, "cap": cap, "rod": rod, "rodend": rodend, "cable": cable}
NAMES = {"body": "LAWR housing", "tube": "LAWR outer tube", "cap": "LAWR end cap", "rod": "LAWR inner rod",
         "rodend": "LAWR rod end", "cable": "LAWR cable"}

if __name__ == "__main__":
    which = sys.argv[1:] or list(PARTS)
    for k in which:
        path = os.path.join(HERE, NAMES[k] + ".SLDPRT")
        for doc in list(sw.GetDocuments or []):
            if (doc.GetPathName or "").lower() == path.lower():
                sw.CloseDoc(doc.GetTitle)
        print(k)
        d = PARTS[k]()
        d.ForceRebuild3(False)
        save(d, path)
        b = d.GetPartBox(True)
        print("  saved, box mm", [round(v / MM, 2) for v in b], "configs", list(d.GetConfigurationNames or []))
        sw.CloseDoc(d.GetTitle)
    print("open docs:", sw.GetDocumentCount)
