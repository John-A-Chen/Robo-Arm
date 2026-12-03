"""Linear static FEA of a two-hole finger link from an STL, loaded through its pins (same model as fea_link.py).

Run:  python fea/fea_link_stl.py <link.stl in mm, hole axes along Z> <ax> <ay> <bx> <by> <hole_r> <force_N> <out_prefix> [mesh_mm]
      a = fixed hole centre, b = loaded hole centre (mm, in the STL's XY plane)

Used for the Hand 2 links (1 Dec 2026), exported from SolidWorks as STL because the STEP export crashed it.
Material PLA, E = 3500 MPa, nu = 0.36; quadratic tets (scikit-fem). Pin at b pushes the link towards a (compression),
as a cosine-weighted pressure on the half of hole b it bears on; hole a fixed.
"""
import sys, json, time
import numpy as np
import gmsh
from skfem import MeshTet, Basis, FacetBasis, ElementVector, ElementTetP2, LinearForm, asm, condense, solve
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad
from PIL import Image, ImageDraw

STL = sys.argv[1]
ca, cb = np.array([float(sys.argv[2]), float(sys.argv[3])]), np.array([float(sys.argv[4]), float(sys.argv[5])])
R_HOLE, FORCE, PREFIX = float(sys.argv[6]), float(sys.argv[7]), sys.argv[8]
H = float(sys.argv[9]) if len(sys.argv) > 9 else 0.45
E, NU = 3500.0, 0.36
t0 = time.time()

gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
gmsh.merge(STL)
gmsh.model.mesh.classifySurfaces(np.radians(40), True, True, np.radians(180))
gmsh.model.mesh.createGeometry()
surf = [s for _, s in gmsh.model.getEntities(2)]
loop = gmsh.model.geo.addSurfaceLoop(surf)
gmsh.model.geo.addVolume([loop])
gmsh.model.geo.synchronize()
gmsh.option.setNumber("Mesh.MeshSizeMax", H)
gmsh.option.setNumber("Mesh.MeshSizeMin", H * 0.3)
gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
gmsh.model.mesh.generate(3)
tags, coords, _ = gmsh.model.mesh.getNodes(); pts = coords.reshape(-1, 3)
_, enodes = gmsh.model.mesh.getElementsByType(4)
gmsh.finalize()
index = np.full(int(tags.max()) + 1, -1, dtype=np.int64); index[tags.astype(np.int64)] = np.arange(len(tags))
tets = index[enodes.astype(np.int64)].reshape(-1, 4)
used = np.unique(tets); remap = np.full(len(pts), -1); remap[used] = np.arange(len(used))
m = MeshTet(pts[used].T.copy(), remap[tets].T.copy())
thick = float(m.p[2].max() - m.p[2].min())
length = float(np.linalg.norm(cb - ca)); axis = (ca - cb) / length
print(f"link {length:.2f} mm between pins, {thick:.2f} mm thick; {m.t.shape[1]} tets, mesh {time.time()-t0:.0f} s")

basis = Basis(m, ElementVector(ElementTetP2()), intorder=4)
lam, mu = lame_parameters(E, NU)
K = asm(linear_elasticity(lam, mu), basis)
rad = lambda x, c: np.hypot(x[0] - c[0], x[1] - c[1])
fixed = basis.get_dofs(lambda x: rad(x, ca) < R_HOLE + 0.06).all()
facets = m.facets_satisfying(lambda x: rad(x, cb) < R_HOLE + 0.06, boundaries_only=True)
assert len(facets) > 20 and len(fixed) > 20, (len(facets), len(fixed))
D3 = np.array([axis[0], axis[1], 0.0])


@LinearForm
def bearing(v, w):
    rx, ry = w.x[0] - cb[0], w.x[1] - cb[1]
    rn = np.maximum(np.hypot(rx, ry), 1e-9)
    c = np.clip((rx * axis[0] + ry * axis[1]) / rn, 0, None)
    return c * (D3[0] * v[0] + D3[1] * v[1])


load = asm(bearing, FacetBasis(m, basis.elem, facets=facets, intorder=4))
total = lambda vec: np.array([vec[basis.nodal_dofs[j]].sum() + vec[basis.edge_dofs[j]].sum() for j in range(3)])
load *= FORCE / (total(load) @ D3)
u = solve(*condense(K, load, D=fixed))
reaction = total(K @ u - load)

eps = sym_grad(basis.interpolate(u)); tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
sig = 2 * mu * eps
for i in range(3): sig[i, i] += lam * tr
vm = np.sqrt(0.5 * ((sig[0, 0] - sig[1, 1]) ** 2 + (sig[1, 1] - sig[2, 2]) ** 2 + (sig[2, 2] - sig[0, 0]) ** 2)
             + 3 * (sig[0, 1] ** 2 + sig[1, 2] ** 2 + sig[0, 2] ** 2)).mean(axis=1)
cen = m.p[:, m.t].mean(axis=1)
da, db = rad(cen, ca), rad(cen, cb)
body = (da > R_HOLE + 1.2) & (db > R_HOLE + 1.2)
at_load = db <= R_HOLE + 1.2
disp = np.stack([u[basis.nodal_dofs[j]] for j in range(3)])
res = {"stl": STL, "force_N": FORCE, "pin_to_pin_mm": length, "thickness_mm": thick, "hole_r_mm": R_HOLE,
       "tets": int(m.t.shape[1]), "mesh_mm": H, "reaction_N": float(reaction @ D3),
       "max_disp_mm": float(np.linalg.norm(disp, axis=0).max()),
       "vm_body_peak_MPa": float(vm[body].max()), "vm_body_p95_MPa": float(np.percentile(vm[body], 95)),
       "vm_loaded_hole_peak_MPa": float(vm[at_load].max()),
       "vm_loaded_hole_p95_MPa": float(np.percentile(vm[at_load], 95)),
       "bearing_hand_MPa": FORCE / (2 * R_HOLE * thick)}
print(json.dumps(res, indent=1)); json.dump(res, open(PREFIX + ".json", "w"), indent=1)

VMAX = 50.0
def ramp(t):
    t = min(max(t, 0.0), 1.0) * 4; stops = [(13, 38, 217), (0, 191, 230), (26, 204, 51), (250, 230, 26), (230, 20, 20)]
    i = min(int(t), 3); k = t - i
    return tuple(int(stops[i][j] + (stops[i + 1][j] - stops[i][j]) * k) for j in range(3))
ux, uy = -axis, np.array([axis[1], -axis[0]])
top = cen[2] > m.p[2].max() - thick * 0.34
W_, H_ = 1400, 520
span = max(float(np.abs((m.p[:2].T - (ca + cb) / 2) @ ux).max()), 1.0)
S = min(34.0, (W_ / 2 - 60) / span)
im = Image.new("RGB", (W_, H_), (23, 23, 26)); d = ImageDraw.Draw(im)
mid = (ca + cb) / 2
for e in np.flatnonzero(top):
    q = m.p[:2, m.t[:, e]].T - mid
    xy = [(W_ / 2 + S * float(p @ ux), 230 - S * float(p @ uy)) for p in q]
    d.polygon([xy[0], xy[1], xy[2], xy[3]], fill=ramp(vm[e] / VMAX)); d.polygon([xy[0], xy[2], xy[1], xy[3]], fill=ramp(vm[e] / VMAX))
for i in range(600): d.line((400 + i, 440, 400 + i, 458), fill=ramp(i / 599))
d.text((400, 466), "0", fill=(200, 200, 205)); d.text((960, 466), "50 MPa", fill=(200, 200, 205)); d.text((640, 466), "von Mises", fill=(200, 200, 205))
d.text((40, 30), f"{FORCE:.0f} N through the pins. Fixed pin left, loaded pin right.", fill=(230, 230, 235))
im.save(PREFIX + ".png")
# top-face element corners (STL XY, mm) and von Mises, for plotting the links in place
np.savez_compressed(PREFIX + ".npz", xy=m.p[:2, m.t[:, top]].transpose(2, 1, 0), vm=vm[top], force=FORCE)
print("saved", PREFIX)
