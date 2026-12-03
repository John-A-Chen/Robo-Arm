"""Put the label decal (LAWR label.png) on the flat face of the housing opposite the screws, and save.

Run (SolidWorks open):  python apply_decal.py
Uses comtypes, because the decal's texture settings live on IRenderMaterial, which pywin32 cannot reach.
"""
import os
import comtypes.client as cc

HERE = os.path.dirname(os.path.abspath(__file__))
PART = os.path.join(HERE, "LAWR housing.SLDPRT")
IMG = os.path.join(HERE, "LAWR label.png")
LABEL_W, LABEL_H = 33.0, 16.5            # mm on the 37.5 x 20 face
FACE_Z = -7.5                            # the -Z face; the screws are on +Z
MM = 0.001

SW = cc.GetModule(r"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS (2)\sldworks.tlb")
app = cc.GetActiveObject("SldWorks.Application", interface=SW.ISldWorks)

old = app.GetOpenDocumentByName(PART)
if old:
    app.CloseDoc(old.QueryInterface(SW.IModelDoc2).GetTitle())
model = app.OpenDoc6(PART, 1, 0, "", 0, 0)
print('OpenDoc6 returned', model)
if isinstance(model, (tuple, list)):
    model = next(x for x in model if hasattr(x, 'QueryInterface'))
model = model.QueryInterface(SW.IModelDoc2)
part = model.QueryInterface(SW.IPartDoc)
ext = model.Extension

# pick the label face by a point on it (array-returning calls are not supported by comtypes here)
model.ClearSelection2(True)
face = None
if ext.SelectByID2("", "FACE", 23.52 * MM, 0.0, FACE_Z * MM, False, 0, None, 0):
    face = model.SelectionManager.GetSelectedObject6(1, -1).QueryInterface(SW.IFace2)
    n = face.Normal
    print("face normal", [round(v, 3) for v in n], "area mm2", round(face.GetArea() / MM / MM, 1))
model.ClearSelection2(True)
assert face is not None, "label face not found"

n_old = ext.GetDecalsCount()
if n_old:
    for i in range(n_old, 0, -1):
        print("removing old decal", ext.DeleteDecal(i, True))
model.ShowNamedView2("*Back", 2)           # projection decals follow the view direction: look straight at the -Z face
dec = ext.CreateDecal().QueryInterface(SW.IDecal)
rm = dec.QueryInterface(SW.IRenderMaterial)
rm.TextureFilename = IMG
rm.MappingType = 0                        # projection
print("entity added", rm.AddEntity(face))
rm.FixedAspectRatio = False
rm.FitWidth = False
rm.FitHeight = False
rm.Width = LABEL_W * MM
rm.Height = LABEL_H * MM
rm.ProjectionReference = 0                # project along Z, onto the XY (Front) plane, not along the current view
rm.XPosition = 0.0                        # offsets from the face centre: label centred
rm.YPosition = 0.0
rm.Diffuse = 1.0
rm.Ambient = 1.0
rm.Emission = 0.35                        # keep the white label white under the default lights
dec.MaskType = 3                          # use the image's transparency for the rounded corners
res = ext.AddDecal(dec)
print("decal added", res)
print("size mm", round(rm.Width / MM, 2), round(rm.Height / MM, 2))
for nm in ("MappingType", "ProjectionReference", "XPosition", "YPosition", "RotationAngle", "WidthMirror", "HeightMirror"):
    try: print(" ", nm, getattr(rm, nm))
    except Exception as ex: print(" ", nm, "?", ex)
for nm in ("GetCenterPoint2", "GetUDirection2", "GetVDirection2"):
    try: print(" ", nm, [round(v, 4) for v in getattr(rm, nm)()])
    except Exception as ex: print(" ", nm, "?", ex)
model.ForceRebuild3(False)
model.ShowNamedView2("*Back", 2)
model.ViewZoomtofit2()
model.SaveBMP(os.path.join(HERE, "decal-check.bmp"), 1400, 900)
print("saved", model.Save3(1, 0, 0))
app.CloseDoc(model.GetTitle())
