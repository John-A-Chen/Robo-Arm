"""Linear static FEA of one two-hole link of the finger, loaded through its pins.

Run:  python fea/fea_link.py <volume> <force_N> <out_prefix> [mesh_mm] [hole_mesh_mm]
      volume 3 = Link1A (base to middle phalanx), 5 = Link2A (proximal to distal)

Model
  Geometry   one solid taken from fea/finger-it6-export.step (the fingers assembly as exported 1 Dec 2026).
  Elements   quadratic tetrahedra, solved with scikit-fem + SciPy.
  Material   PLA, isotropic: E = 3500 MPa, nu = 0.36. Compare against about 50 MPa, less across layers.
  Fixed      the pin hole at one end.
  Load       the pin at the other end pushing the link towards the fixed end (compression), as a
             cosine-weighted pressure on the half of the hole the pin bears on.
The answer is linear, so other loads are simple multiples.
"""
import sys, json, time
import numpy as np
import gmsh
from skfem import MeshTet, Basis, FacetBasis, ElementVector, ElementTetP2, LinearForm, asm, condense, solve
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad
from PIL import Image, ImageDraw

STEP = "fea/finger-it6-export.step"
VOL, FORCE, PREFIX = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
H, H_HOLE = (float(sys.argv[4]) if len(sys.argv) > 4 else 0.6), (float(sys.argv[5]) if len(sys.argv) > 5 else 0.18)
E, NU = 3500.0, 0.36

# ---------------------------------------------------------------- geometry: keep one solid, find its two pin holes
t0 = time.time()
gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
gmsh.model.occ.importShapes(STEP); gmsh.model.occ.synchronize()
others = [(3, t) for _, t in gmsh.model.getEntities(3) if t != VOL]
gmsh.model.occ.remove(others, recursive=True); gmsh.model.occ.synchronize()
holes = {}
for _, s in gmsh.model.getBoundary([(3, VOL)], oriented=False):
    if gmsh.model.getType(2, s) != "Cylinder": continue
    (u0, v0), (u1, v1) = gmsh.model.getParametrizationBounds(2, s)
    par = [(u0 + u1) / 2, (v0 + v1) / 2]
    p = np.array(gmsh.model.getValue(2, s, par)); nrm = np.array(gmsh.model.getNormal(s, par))
    r = 1 / abs(gmsh.model.getCurvature(2, s, par)[0])
    if r > 1.0: continue                                   # pin holes only
    par2 = [u0 + 0.2 * (u1 - u0), (v0 + v1) / 2]
    p2 = np.array(gmsh.model.getValue(2, s, par2)); n2 = np.array(gmsh.model.getNormal(s, par2))
    c = min((p + sgn * r * nrm for sgn in (1, -1)), key=lambda c: min(np.linalg.norm(c - (p2 + k * r * n2)) for k in (1, -1)))
    holes[(round(c[0], 1), round(c[1], 1))] = (c[:2], r)
assert len(holes) == 2, holes
(ca, ra), (cb, rb) = holes.values()
length = float(np.linalg.norm(cb - ca)); axis = (ca - cb) / length          # loaded hole b is pushed towards a
f = gmsh.model.mesh.field
fields = []
for c in (ca, cb):
    b = f.add("Ball"); bb = gmsh.model.getBoundingBox(3, VOL)
    f.setNumber(b, "XCenter", c[0]); f.setNumber(b, "YCenter", c[1]); f.setNumber(b, "ZCenter", (bb[2] + bb[5]) / 2)
    f.setNumber(b, "Radius", 2.2); f.setNumber(b, "Thickness", 2.5); f.setNumber(b, "VIn", H_HOLE); f.setNumber(b, "VOut", H)
    fields.append(b)
mn = f.add("Min"); f.setNumbers(mn, "FieldsList", fields); f.setAsBackgroundMesh(mn)
gmsh.option.setNumber("Mesh.MeshSizeMax", H); gmsh.option.setNumber("Mesh.MeshSizeMin", H_HOLE * 0.5)
gmsh.option.setNumber("Mesh.Optimize", 1)
gmsh.model.mesh.generate(3)
tags, coords, _ = gmsh.model.mesh.getNodes(); pts = coords.reshape(-1, 3)
_, enodes = gmsh.model.mesh.getElementsByType(4)
gmsh.finalize()
index = np.full(int(tags.max()) + 1, -1, dtype=np.int64); index[tags.astype(np.int64)] = np.arange(len(tags))
tets = index[enodes.astype(np.int64)].reshape(-1, 4)
used = np.unique(tets); remap = np.full(len(pts), -1); remap[used] = np.arange(len(used))
m = MeshTet(pts[used].T.copy(), remap[tets].T.copy())
thick = float(m.p[2].max() - m.p[2].min())
print(f"link {length:.2f} mm between pins, {thick:.2f} mm thick, holes r {ra:.2f}/{rb:.2f}; {m.t.shape[1]} tets, mesh {time.time()-t0:.0f} s")

# ---------------------------------------------------------------- problem
basis = Basis(m, ElementVector(ElementTetP2()), intorder=4)
lam, mu = lame_parameters(E, NU)
K = asm(linear_elasticity(lam, mu), basis)
rad = lambda x, c: np.hypot(x[0] - c[0], x[1] - c[1])
fixed = basis.get_dofs(lambda x: rad(x, ca) < ra + 0.05).all()
facets = m.facets_satisfying(lambda x: rad(x, cb) < rb + 0.05, boundaries_only=True)
assert len(facets) > 20 and len(fixed) > 20
D3 = np.array([axis[0], axis[1], 0.0])


@LinearForm
def bearing(v, w):
    rx, ry = w.x[0] - cb[0], w.x[1] - cb[1]
    rn = np.maximum(np.hypot(rx, ry), 1e-9)
    c = np.clip((rx * axis[0] + ry * axis[1]) / rn, 0, None)      # the half of the hole on the side the pin pushes
    return c * (D3[0] * v[0] + D3[1] * v[1])


load = asm(bearing, FacetBasis(m, basis.elem, facets=facets, intorder=4))
total = lambda vec: np.array([vec[basis.nodal_dofs[j]].sum() + vec[basis.edge_dofs[j]].sum() for j in range(3)])
load *= FORCE / (total(load) @ D3)
u = solve(*condense(K, load, D=fixed))
reaction = total(K @ u - load)
print("applied", (total(load) @ D3).round(3), "N along the link; reaction", (reaction @ D3).round(3), "N")

# ---------------------------------------------------------------- stress
eps = sym_grad(basis.interpolate(u)); tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
sig = 2 * mu * eps
for i in range(3): sig[i, i] += lam * tr
vm = np.sqrt(0.5 * ((sig[0, 0] - sig[1, 1]) ** 2 + (sig[1, 1] - sig[2, 2]) ** 2 + (sig[2, 2] - sig[0, 0]) ** 2)
             + 3 * (sig[0, 1] ** 2 + sig[1, 2] ** 2 + sig[0, 2] ** 2)).mean(axis=1)
cen = m.p[:, m.t].mean(axis=1)
da, db = rad(cen, ca), rad(cen, cb)
body = (da > ra + 1.2) & (db > rb + 1.2)                     # away from both holes
at_load = db <= rb + 1.2
disp = np.stack([u[basis.nodal_dofs[j]] for j in range(3)])
res = {"volume": VOL, "force_N": FORCE, "pin_to_pin_mm": length, "thickness_mm": thick, "hole_r_mm": float(rb),
       "tets": int(m.t.shape[1]), "mesh_mm": [H, H_HOLE],
       "reaction_N": float(reaction @ D3), "max_disp_mm": float(np.linalg.norm(disp, axis=0).max()),
       "vm_body_peak_MPa": float(vm[body].max()), "vm_loaded_hole_peak_MPa": float(vm[at_load].max()),
       "vm_loaded_hole_p95_MPa": float(np.percentile(vm[at_load], 95)),
       "bearing_hand_MPa": FORCE / (2 * rb * thick)}
print(json.dumps(res, indent=1)); json.dump(res, open(PREFIX + ".json", "w"), indent=1)

# ---------------------------------------------------------------- picture: top view, coloured by stress
VMAX = 50.0
def ramp(t):
    t = min(max(t, 0.0), 1.0) * 4; stops = [(13, 38, 217), (0, 191, 230), (26, 204, 51), (250, 230, 26), (230, 20, 20)]
    i = min(int(t), 3); k = t - i
    return tuple(int(stops[i][j] + (stops[i + 1][j] - stops[i][j]) * k) for j in range(3))
ux, uy = -axis, np.array([axis[1], -axis[0]])               # link drawn horizontal, fixed end on the left
top = cen[2] > m.p[2].max() - thick * 0.34
S, W_, H_ = 34, 1400, 520
im = Image.new("RGB", (W_, H_), (23, 23, 26)); d = ImageDraw.Draw(im)
mid = (ca + cb) / 2
for e in np.flatnonzero(top):
    q = m.p[:2, m.t[:, e]].T - mid
    xy = [(W_ / 2 + S * float(p @ ux), 230 - S * float(p @ uy)) for p in q]
    hull = sorted(xy); d.polygon([xy[0], xy[1], xy[2], xy[3]], fill=ramp(vm[e] / VMAX)); d.polygon([xy[0], xy[2], xy[1], xy[3]], fill=ramp(vm[e] / VMAX))
for i in range(600): d.line((400 + i, 440, 400 + i, 458), fill=ramp(i / 599))
d.text((400, 466), "0", fill=(200, 200, 205)); d.text((960, 466), "50 MPa", fill=(200, 200, 205)); d.text((640, 466), "von Mises", fill=(200, 200, 205))
d.text((40, 30), f"{FORCE:.0f} N through the pins. Fixed pin left, loaded pin right.", fill=(230, 230, 235))
im.save(PREFIX + ".png")
print("saved", PREFIX)
