"""Linear static FEA of the printed parts of the N20 actuator.

Run:  python fea/n20-actuator-2/fea_n20_2.py <case> [mesh_mm] [fine_mesh_mm]
Cases are listed in CASES at the bottom. Each reads its part from cad/N20 actuator 2/step.

Model
  Elements    quadratic (10 node) tetrahedra, solved with conjugate gradients.
  Loads       every case is a balanced set of forces, so nothing is clamped (drift and rotation of the whole part are projected out).
              Flat contacts carry pressure that can only push, shaped so its resultant sits on the screw axis.
              Pins press on half their hole with a cosine pressure.
  Material    one stiffness throughout, so stress does not depend on which plastic is printed.
  Layers      printed with layers stacked along z (housing, lid, rod) or x (gears).
Factor of safety, the lower of
  along       strength in the layer / von Mises stress
  across      strength across layers / sqrt(tension across layers^2 + 3 * shear between layers^2)
  Stress is averaged over a 0.4 mm ball (one printed line), because at a sharp inside corner the
  raw peak keeps climbing as the mesh gets finer. The raw peak is also written out.
Linear, so 240 N is 1.5 times the 160 N result.
"""
import sys, os, json, time
import numpy as np, gmsh
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix, bsr_matrix, kron, identity
from scipy.sparse.linalg import cg, LinearOperator, splu
from skfem import MeshTet
HERE = os.path.dirname(os.path.abspath(__file__)); STEP = os.path.join(HERE, "..", "..", "cad", "N20 actuator 2", "step")
E, NU = 2200.0, 0.37
SCREWS = [(8.5, -6.5), (19.4, -6.5), (45.7, -6.5), (8.5, 18.1), (19.4, 18.1), (39.8, 18.1)]
MAT = {"PLA": (39.0, 35.0), "ABS": (41.0, 32.0)}


def mesh(part, h, hf, fine):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    o = gmsh.model.occ; V = [o.importShapes(os.path.join(STEP, p + ".STEP")) for p in part.split("+")]
    if len(V) > 1:                                             # lid held only by its six screws and, in the pull case, the peg: 0.1 mm gap, joined by a 3.8 mm disc at each screw
        o.translate(V[1], 0, 0, .1); D = [(3, o.addCylinder(x, y, 6.15, 0, 0, .2, 1.9)) for x, y in SCREWS]
        if os.environ.get("N20_PEG"): D.append((3, o.addBox(20.89, 3.05, 6.35, .12, 2.1, 1.5)))      # peg on the bush post presses the front of its lid pocket
        o.fuse(V[0], V[1] + D)
    o.synchronize()
    f = gmsh.model.mesh.field; L = []
    for (x0, x1, y0, y1, z0, z1) in fine:
        b = f.add("Box")
        for k, v in zip(("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax", "VIn", "VOut", "Thickness"), (x0, x1, y0, y1, z0, z1, hf, h, 2.0)): f.setNumber(b, k, v)
        L.append(b)
    if L: m_ = f.add("Min"); f.setNumbers(m_, "FieldsList", L); f.setAsBackgroundMesh(m_)
    for k, v in (("Mesh.MeshSizeMax", h), ("Mesh.MeshSizeMin", hf * .5), ("Mesh.MeshSizeExtendFromBoundary", 0), ("Mesh.MeshSizeFromCurvature", 12), ("Mesh.Algorithm3D", 10), ("General.NumThreads", 4)): gmsh.option.setNumber(k, v)
    gmsh.model.mesh.generate(3)
    tags, X, _ = gmsh.model.mesh.getNodes(); _, en = gmsh.model.mesh.getElementsByType(4); gmsh.finalize()
    idx = np.full(int(tags.max()) + 1, -1, dtype=np.int64); idx[tags.astype(np.int64)] = np.arange(len(tags))
    T = idx[en.astype(np.int64)].reshape(-1, 4); used, inv = np.unique(T, return_inverse=True)
    return MeshTet(X.reshape(-1, 3)[used].T.copy(), inv.reshape(T.shape).T.copy())


ED = [(0, 1), (1, 2), (0, 2), (0, 3), (1, 3), (2, 3)]
Q3 = np.array([[2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]])         # triangle points, weight 1/3 each


class Model:
    def __init__(s, part, h, hf, fine=(), layer=2, m=None):
        t0 = time.time(); s.part, s.layer = part, layer; s.m = m = m or mesh(part, h, hf, fine); T = m.t; P = m.p; nv, ne = P.shape[1], T.shape[1]
        pr = np.sort(np.concatenate([T[list(e)].T for e in ED]), 1); s.key = pr[:, 0] * nv + pr[:, 1]; s.uk, inv = np.unique(s.key, return_inverse=True)
        s.nv = nv; s.C = np.vstack([T, nv + inv.reshape(6, ne)]); s.n = nv + len(s.uk); s.N = 3 * s.n                      # 10 nodes per tet
        s.lam, s.mu = E * NU / (1 + NU) / (1 - 2 * NU), E / 2 / (1 + NU)
        J = np.stack([P[:, T[i]] - P[:, T[0]] for i in (1, 2, 3)]).transpose(2, 0, 1); s.vol = abs(np.linalg.det(J)) / 6; Ji = np.linalg.inv(J)       # rows of J are edge vectors
        G = np.empty((ne, 4, 3)); G[:, 1:] = Ji.transpose(0, 2, 1); G[:, 0] = -G[:, 1:].sum(1); s.G = G
        rows, cols, dat = [], [], []; a, b_ = .58541020, .13819660
        Ke = np.zeros((ne, 10, 10, 3, 3)); I = np.eye(3)
        for q in range(4):
            L = np.full(4, b_); L[q] = a; g_ = s.grads(L)
            for k0 in range(0, ne, 8000):                                                                               # in slices, to save memory
                e = slice(k0, k0 + 8000); g = g_[e]; GG = np.einsum("eai,ebj->eabij", g, g); w = s.vol[e] / 4
                Ke[e] += w[:, None, None, None, None] * (s.lam * GG + s.mu * GG.transpose(0, 1, 2, 4, 3) + s.mu * np.einsum("eabkk->eab", GG)[..., None, None] * I)
        i = np.repeat(s.C.T[:, :, None], 10, 2).ravel(); j = np.repeat(s.C.T[:, None, :], 10, 1).ravel(); k = i * s.n + j; uq, iv = np.unique(k, return_inverse=True); Ke = Ke.reshape(-1, 9)
        D = np.stack([np.bincount(iv, Ke[:, c], len(uq)) for c in range(9)], 1).reshape(-1, 3, 3); r, c = uq // s.n, uq % s.n
        dg = r == c
        s.K = bsr_matrix((D, c, np.concatenate([[0], np.cumsum(np.bincount(r, minlength=s.n))])), shape=(s.N, s.N)); s.Di = np.linalg.inv(D[dg]); s.f = np.zeros((s.n, 3)); mid = [(P[:, T[a]] + P[:, T[b]]) / 2 for a, b in ED]; XN = np.empty((s.n, 3)); XN[T] = P[:, T].transpose(1, 2, 0)
        for k_ in range(6): XN[s.C[4 + k_]] = mid[k_].T
        XN -= XN.mean(0); z = np.zeros(s.n); o = np.ones(s.n); x, y, w = XN.T
        s.rb = np.linalg.qr(np.stack([np.stack(q, 1).ravel() for q in ((o, z, z), (z, o, z), (z, z, o), (z, -w, y), (w, z, -x), (-y, x, z))], 1))[0]; s.res = np.zeros(6)
        print(f"{part}: {ne} tets, {s.N} unknowns, {time.time()-t0:.0f} s", flush=True)

    def grads(s, L):
        g = np.empty((s.G.shape[0], 10, 3))
        for a in range(4): g[:, a] = (4 * L[a] - 1) * s.G[:, a]
        for k, (a, b) in enumerate(ED): g[:, 4 + k] = 4 * (L[a] * s.G[:, b] + L[b] * s.G[:, a])
        return g

    def quad(s, fc):
        """3 points per boundary facet: coordinates (3, nf, 3) and weights"""
        V = s.m.p[:, s.m.facets[:, fc]]; X = np.einsum("dvf,qv->dfq", V, Q3); A = np.linalg.norm(np.cross((V[:, 1] - V[:, 0]).T, (V[:, 2] - V[:, 0]).T), axis=1) / 2
        return X, np.repeat(A[:, None] / 3, 3, 1)

    def region(s, n, fn):
        """boundary facets with outward normal n (approx) and centre satisfying fn"""
        m = s.m; fc = m.boundary_facets(); P = m.p[:, m.facets[:, fc]]; c = P.mean(1)
        nr = np.cross((P[:, 1] - P[:, 0]).T, (P[:, 2] - P[:, 0]).T).T; nr /= np.linalg.norm(nr, axis=0)
        inside = m.p[:, m.t[:, m.f2t[0, fc]]].mean(1); nr *= np.sign(((c - inside) * nr).sum(0))
        ok = fn(c) if n is None else (np.asarray(n) @ nr > .98) & fn(c)
        r = fc[ok]; assert len(r) > 8, ("too few facets", len(r)); return r

    def _apply(s, facets, p, d):
        X, dx = s.quad(facets); d = np.asarray(d, float); P = p(X); V = s.m.facets[:, facets]; pr = [(0, 1), (1, 2), (0, 2)]
        nod = [V[i] for i in range(3)] + [s.nv + np.searchsorted(s.uk, np.sort(V[list(e)], 0)[0] * s.nv + np.sort(V[list(e)], 0)[1]) for e in pr]
        phi = [Q3[:, i] * (2 * Q3[:, i] - 1) for i in range(3)] + [4 * Q3[:, a] * Q3[:, b] for a, b in pr]
        for n_, ph in zip(nod, phi): np.add.at(s.f, n_, (P * dx * ph).sum(1)[:, None] * d)
        F = d * (P * dx).sum(); s.res[:3] += F; s.res[3:] += np.cross(np.stack([(P * dx * X[i]).sum() for i in range(3)]), d); return F

    def flat(s, n, fn, F, at=(0, 0, 0)):
        """push of F newtons into a flat face with outward normal n; resultant through point at, pressure never negative"""
        fc = s.region(n, fn); X, w = s.quad(fc)
        ax = [i for i in range(3) if abs(n[i]) < .5]; q = np.stack([np.ones_like(X[0]), X[ax[0]] - at[ax[0]], X[ax[1]] - at[ax[1]]]); c = np.array([F / w.sum(), 0, 0]); on = np.ones_like(w)
        for _ in range(60):
            A = np.einsum("iab,jab,ab->ij", q, q, w * on); c = np.linalg.solve(A, [F, 0, 0]); new = (np.tensordot(c, q, 1) > 0) * 1.0
            if (new == on).all(): break
            on = new
        fn2 = lambda X_: np.clip(c[0] + c[1] * (X_[ax[0]] - at[ax[0]]) + c[2] * (X_[ax[1]] - at[ax[1]]), 0, None)
        got = s._apply(fc, fn2, -np.asarray(n, float)); print(f"   flat {F:.0f} N on {w.sum():.1f} mm2, pressed {(w*on).sum():.1f}, peak {fn2(X).max():.1f} MPa, applied {got.round(1)}")

    def pin(s, c, r, d, F, zr=(-99, 99)):
        """pin of radius r along z at c pushing in direction d"""
        fc = s.region(None, lambda x: (abs(np.hypot(x[0] - c[0], x[1] - c[1]) - r) < .06) & (x[2] > zr[0]) & (x[2] < zr[1])); d = np.asarray(d, float)
        g = lambda X: np.clip(((X[0] - c[0]) * d[0] + (X[1] - c[1]) * d[1]) / np.hypot(X[0] - c[0], X[1] - c[1]), 0, None)
        X, w = s.quad(fc); tot = (g(X) * w).sum(); s._apply(fc, lambda X: g(X) * F / tot, d)

    def _apply_bore(s, cy, r, d, F, xmin=0):
        fc = s.region(None, lambda x: (abs(np.hypot(x[1] - cy, x[2]) - r) < .05) & (x[0] > xmin)); d = np.asarray(d, float)
        g = lambda X: np.clip(((X[1] - cy) * d[1] + X[2] * d[2]) / np.hypot(X[1] - cy, X[2]), 0, None); X, w = s.quad(fc); tot = (g(X) * w).sum(); s._apply(fc, lambda X: g(X) * F / tot, d)

    def solve(s, name, out=True):
        name += os.environ.get("N20_SUFFIX", "")
        t = time.time(); it = [0]; ne2 = len(s.uk); a_, b_ = s.uk // s.nv, s.uk % s.nv
        # preconditioner: block Jacobi smoothing round a direct solve on the corner nodes only
        Pn = csr_matrix((np.r_[np.ones(s.nv), np.full(2 * ne2, .5)], (np.r_[np.arange(s.nv), s.nv + np.arange(ne2), s.nv + np.arange(ne2)], np.r_[np.arange(s.nv), a_, b_])), shape=(s.n, s.nv))
        P = kron(Pn, identity(3), format="csr"); Kc = (P.T @ (s.K.tocsr() @ P)).tocsc(); Kc = Kc + identity(Kc.shape[0], format="csc") * (Kc.diagonal().mean() * 1e-7)
        lu = splu(Kc, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0., options=dict(SymmetricMode=True)); PT = P.T.tocsr(); print(f"   coarse solve ready, {Kc.shape[0]} unknowns, {time.time()-t:.0f} s", flush=True)
        J = lambda r: .5 * np.einsum("nij,nj->ni", s.Di, r.reshape(-1, 3)).ravel()
        def pre(r):
            z = J(r); z = z + P @ lu.solve(PT @ (r - s.K @ z)); return z + J(r - s.K @ z)
        pj = lambda r: r - s.rb @ (s.rb.T @ r); b0 = pj(s.f.ravel())
        u, info = cg(s.K, b0, rtol=1e-5, maxiter=8000, M=LinearOperator((s.N, s.N), pre), callback=lambda _: it.__setitem__(0, it[0] + 1)); u = pj(u).reshape(-1, 3)
        print(f"   balance N {s.res[:3].round(2)} N.mm {s.res[3:].round(1)}; {it[0]} iterations, code {info}, {time.time()-t:.0f} s", flush=True)
        H = np.einsum("eai,eaj->eij", u[s.C.T], s.grads(np.full(4, .25))); e = (H + H.transpose(0, 2, 1)) / 2            # strain is linear, so centre value = element mean
        S = 2 * s.mu * e; S[:, [0, 1, 2], [0, 1, 2]] += s.lam * np.trace(e, axis1=1, axis2=2)[:, None]; S = S.transpose(1, 2, 0); vol = s.vol; cen = s.m.p[:, s.m.t].mean(1); s.u = u
        T = cKDTree(cen.T); Av = np.empty_like(S); nb = T.query_ball_point(cen.T, .2 + 1e-9)
        ln = np.array([len(q) for q in nb]); flat = np.concatenate([np.asarray(q) for q in nb]); own = np.repeat(np.arange(len(nb)), ln); W = np.bincount(own, vol[flat])
        for i in range(3):
            for j in range(3): Av[i, j] = np.bincount(own, vol[flat] * S[i, j][flat]) / W
        def eq(S):
            vm = np.sqrt(.5 * ((S[0, 0] - S[1, 1]) ** 2 + (S[1, 1] - S[2, 2]) ** 2 + (S[2, 2] - S[0, 0]) ** 2) + 3 * (S[0, 1] ** 2 + S[1, 2] ** 2 + S[0, 2] ** 2))
            l = s.layer; a, b = [i for i in range(3) if i != l]; return vm, np.sqrt(np.clip(S[l, l], 0, None) ** 2 + 3 * (S[l, a] ** 2 + S[l, b] ** 2))
        if "Lid" in s.part:                                    # force carried by each lid screw, and leave the glued discs out of the plastic check
            keep = np.ones(len(vol), bool)
            for x, y in SCREWS:
                q = np.hypot(cen[0] - x, cen[1] - y); k = (q < 2) & (cen[2] > 6.21) & (cen[2] < 6.29); F = (S[2][:, k] * vol[k]).sum(1) / vol[k].sum() * np.pi * 1.9 ** 2
                print(f"     screw at {x},{y}: sideways {np.hypot(F[0], F[1]):.0f} N, pull {F[2]:.0f} N"); keep &= ~((q < 2.6) & (cen[2] > 5.4) & (cen[2] < 7.1))
            Av[:, :, ~keep] = 0; S = S * keep
        vm, il = eq(Av); rv, ri = eq(S); R = {"case": name, "part": s.part, "tets": int(s.m.t.shape[1])}
        iv, ii = int(vm.argmax()), int(il.argmax()); R["along_MPa"], R["along_at"] = float(vm[iv]), cen[:, iv].round(1).tolist(); R["across_MPa"], R["across_at"] = float(il[ii]), cen[:, ii].round(1).tolist()
        R["raw_peak_MPa"] = [float(rv.max()), float(ri.max())]; R["stretch_mm"] = float(np.ptp(u[:, 0]))
        for k, (a, c) in MAT.items(): R["FoS_" + k] = round(min(a / vm.max(), c / il.max()), 2)
        print(json.dumps(R), flush=True)
        util = np.maximum(vm / MAT["ABS"][0], il / MAT["ABS"][1])                                # worst hot spots, 2 mm apart
        o = np.argsort(-util); seen = []
        for i in o:
            if all(np.linalg.norm(cen[:, i] - q) > 2 for q in seen):
                seen.append(cen[:, i]); print(f"     hot {cen[:, i].round(1)} FoS ABS {1/util[i]:.2f} vm {vm[i]:.1f} layer {il[i]:.1f}")
            if len(seen) > 5: break
        if out:
            json.dump(R, open(os.path.join(HERE, name + ".json"), "w"), indent=1); np.savez_compressed(os.path.join(os.environ.get("N20_TMP", HERE), name + ".npz"), p=s.m.p, t=s.m.t, util=util, vm=vm, il=il)
        return R


EYE, CH0, CH1, N0, N1, AF = 52.8, 21.0, 31.0, 23.25, 28.35, 5.6          # rod sizes
XB, XF, XC, XW = 6.5, 17.7, 21.0, 44.6                                     # bearing seat, bush flange face, closed stop, open stop
YL, YH, ZH = -5.5, 4.8, 5.95                                               # nut block outline


def rod(h, hf, name, push=0, pull=0, stop=0, tw=0):
    s = Model("Rod", h, hf, [(CH0 - .5, CH1 + 1.1, -6, 5, -6, 6), (43, 57, -4.2, 4.2, -3, 3)]); X = lambda a: (lambda x: abs(x[0] - a) < .02); hw = AF / 2 - .05
    hx = lambda x: (abs(x[1]) < hw) & (abs(x[2]) * .866 + abs(x[1]) * .5 < hw)
    if push: s.flat((-1, 0, 0), lambda x: X(N1)(x) & hx(x), push); s.pin((EYE, 0), 1.55, (-1, 0, 0), push)
    if pull: s.flat((1, 0, 0), lambda x: X(N0)(x) & hx(x), pull); s.pin((EYE, 0), 1.55, (1, 0, 0), pull)
    if stop: s.flat((-1, 0, 0), lambda x: X(N1)(x) & hx(x), stop); s.flat((1, 0, 0), lambda x: X(CH1)(x) & ((abs(x[2]) > 3.65) | (x[1] < -3.65)), stop)
    if tw:                                        # nut corners push the two pocket walls; the block corners react on floor and lid
        a = 1.1; q = tw / (2 * a); y = AF / 2; xm = (N0 + N1) / 2
        s.flat((0, -1, 0), lambda x: (abs(x[1] - y) < .02) & (x[2] > .6) & (x[2] < 1.6), q, (xm, y, a)); s.flat((0, 1, 0), lambda x: (abs(x[1] + y) < .02) & (x[2] < -.6) & (x[2] > -1.6), q, (xm, -y, -a))
        k = tw / 8.45; s.flat((0, 0, 1), lambda x: (abs(x[2] - ZH) < .02) & (x[1] < -3.6), k, (xm, -4.5, ZH)); s.flat((0, 0, -1), lambda x: (abs(x[2] + ZH) < .02) & (x[1] > 3.2), k, (xm, 3.95, -ZH))
    return s.solve(name)


def housing(h, hf, name, k, lid=False):
    fine = {"push": [(-5, 10.5, -8, 9, -8.8, 6.2)], "pull": [(-5, 21, -8, 9, -8.8, 6.2)], "open": [(3, 11, -7, 8, -8.8, 6.2), (41, 48.1, -8.8, 6, -8.8, 6.2)], "closed": [(17, 23, -8.8, 7, -8.8, 6.2)]}[k]
    if k == "pull" and lid: os.environ["N20_PEG"] = "1"
    s = Model("Housing+Lid" if lid else "Housing", h, hf, fine); r = lambda x: np.hypot(x[1], x[2]); X = lambda a: (lambda x: abs(x[0] - a) < .02)
    block = lambda x: (x[1] > YL) & (x[1] < YH) & (abs(x[2]) < ZH)
    seat = lambda x: X(XB)(x) & (r(x) > 2) & (r(x) < 4.5); bush = lambda x: X(XF)(x) & (r(x) < 4.75)
    if k == "push": s.flat((1, 0, 0), seat, 160); s.pin((0, 0), 2.05, (1, 0, 0), 160)
    if k == "pull": s.flat((-1, 0, 0), bush, 100); s.pin((0, 0), 2.05, (-1, 0, 0), 100)
    if k == "open": s.flat((1, 0, 0), seat, 160); s.flat((-1, 0, 0), lambda x: X(XW)(x) & block(x), 160)
    if k == "closed": s.flat((-1, 0, 0), bush, 160); s.flat((1, 0, 0), lambda x: X(XC)(x) & block(x), 160)
    return s.solve(name)


def screw_gear(h, hf, name, T):
    """printed gear: one tooth carries everything at the pitch line, the screw head holds the hex, the hole takes the side force. T is motor torque"""
    z = 22; rp = .25 * z; T_ = T * z / 20; a = np.radians(20); g0, g1 = 10.8, 16.8
    s = Model("Screw gear 22T printed", h, hf, [(g0, g1, 2, 6.2, -2, 2), (g0, g1, -4.4, 4.4, -4.4, 4.4)], layer=0)
    ang = lambda x: np.arctan2(x[2], x[1]); rad = lambda x: np.hypot(x[1], x[2]); F = T_ / rp / np.cos(a); d = np.array([0, -np.sin(a), -np.cos(a)])
    fc = s.region(None, lambda x: (rad(x) > rp - .2) & (rad(x) < rp + .3) & (ang(x) > 0) & (ang(x) < np.pi / z) & (x[0] > 12.0) & (x[0] < 16.75))          # steel gear is 5 mm wide
    X, w = s.quad(fc); s._apply(fc, lambda X: np.full_like(X[0], F / w.sum()), d); M = -s.res[3]; af = 3.55; sg = -np.sign(M)
    for t in np.pi / 3 * np.arange(6):                         # head corners push one half of each flat
        n, tt = np.array([0, np.cos(t), np.sin(t)]), np.array([0, -np.sin(t), np.cos(t)]) * sg
        f6 = s.region(-n, lambda x: (abs(n @ x - af) < .02) & (tt @ x > .02)); X, w = s.quad(f6); g = lambda X: np.tensordot(tt, X, 1); s._apply(f6, lambda X: g(X) * abs(M) / 6 / (g(X) ** 2 * w).sum(), n)
    s._apply_bore(0., 2.05, -d, F, 13.45)
    return s.solve(name)


CASES = {"screw-gear": lambda h, f: screw_gear(h, f, "screw-gear", 53.), "rod-push-twist": lambda h, f: rod(h, f, "rod-push-twist", push=160, tw=58.), "rod-pull": lambda h, f: rod(h, f, "rod-pull", pull=100), "rod-open-stop": lambda h, f: rod(h, f, "rod-open-stop", stop=160),
         **{"housing-" + k: (lambda h, f, k=k: housing(h, f, "housing-" + k, k)) for k in ("push", "pull", "open", "closed")}, **{f"housing-{k}-lid": (lambda h, f, k=k: housing(h, f, f"housing-{k}-lid", k, True)) for k in ("pull", "open", "closed")}}
if __name__ == "__main__":
    CASES[sys.argv[1]](float(sys.argv[2]) if len(sys.argv) > 2 else .8, float(sys.argv[3]) if len(sys.argv) > 3 else .35)
