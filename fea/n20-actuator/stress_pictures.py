"""Draw each solved case as a shaded picture coloured by factor of safety (ABS). Run after fea_n20.py: python stress_pictures.py <folder with the .npz files>"""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
PICK = [("rod-pull-fine", (-.5, .45, .75), 99, "Rod, 100 N pull"), ("rod-open-stop-fine", (.6, .45, .7), 99, "Rod, 160 N on the open stop"), ("tray-open-lid-fine", (-.35, -.55, .8), 6.2, "Tray, 160 N on the open stop (lid hidden)"),
        ("tray-pull-lid-fine", (-.35, -.55, .8), 6.2, "Tray, 100 N pull (lid hidden)"), ("motor-gear-fine", (-.8, .45, .5), 99, "Motor gear, full motor torque at the current limit"), ("screw-gear-fine", (-.8, .3, .55), 99, "Screw gear, same load")]
STOP = [(0, (32, 80, 160)), (.2, (70, 170, 200)), (.45, (120, 200, 120)), (.7, (245, 215, 80)), (1, (205, 45, 35))]        # 1 = FoS 2.5
def ramp(t):
    t = np.clip(t, 0, 1); return np.stack([np.interp(t, [a for a, _ in STOP], [c[i] for _, c in STOP]) for i in range(3)], -1)
font = lambda n: ImageFont.truetype("segoeui.ttf", n)
for f, view, zmax, title in PICK:
    p = os.path.join(SRC, f + ".npz")
    if not os.path.exists(p): p = p.replace("-fine", "-coarse")
    d = np.load(p); P, T, U = d["p"].T, d["t"].T, d["util"]; k = P[T].mean(1)[:, 2] < zmax; T, U = T[k], U[k]
    F = np.concatenate([T[:, [1, 2, 3]], T[:, [0, 2, 3]], T[:, [0, 1, 3]], T[:, [0, 1, 2]]]); own = np.tile(np.arange(len(T)), 4); opp = np.concatenate([T[:, i] for i in range(4)])
    _, i, c = np.unique(np.sort(F, 1), axis=0, return_index=True, return_counts=True); i = i[c == 1]; F, own, opp = F[i], own[i], opp[i]
    A, B, C = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; n = np.cross(B - A, C - A); n /= np.linalg.norm(n, axis=1)[:, None]; n *= np.sign(((A - P[opp]) * n).sum(1))[:, None]
    v = np.array(view, float); v /= np.linalg.norm(v); up = np.array([0, 1., 0]) if abs(v[1]) < .8 else np.array([0, 0, 1.]); r = np.cross(up, v); r /= np.linalg.norm(r); u = np.cross(v, r)
    acc = np.zeros(len(P)); w = np.zeros(len(P)); np.add.at(acc, F.ravel(), np.repeat(U[own], 3)); np.add.at(w, F.ravel(), 1); val = np.maximum(U[own], (acc / np.maximum(w, 1))[F].mean(1))
    s = n @ v > 0; F, n, val = F[s], n[s], val[s]; W, H = 1500, 900; x, y, z = P @ r, P @ u, P @ v; q = np.unique(F); m = min((W - 160) / np.ptp(x[q]), (H - 230) / np.ptp(y[q]))
    X = (x - (x[q].min() + x[q].max()) / 2) * m + W / 2; Y = -(y - (y[q].min() + y[q].max()) / 2) * m + H / 2 - 70; col = ramp(val * 2.5) * (.62 + .38 * np.clip(n @ (v * .8 + u * .5 - r * .2), 0, 1))[:, None]
    buf = np.full((H, W), -1e9); img = np.full((H, W, 3), 255.)
    for a, cc in zip(F, col):                                  # small z-buffer
        ax, ay = X[a], Y[a]; x0, x1 = int(max(ax.min(), 0)), int(min(ax.max() + 1, W - 1)); y0, y1 = int(max(ay.min(), 0)), int(min(ay.max() + 1, H - 1)); D = (ay[1] - ay[2]) * (ax[0] - ax[2]) + (ax[2] - ax[1]) * (ay[0] - ay[2])
        if abs(D) < 1e-9: continue
        gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]; l0 = ((ay[1] - ay[2]) * (gx - ax[2]) + (ax[2] - ax[1]) * (gy - ay[2])) / D; l1 = ((ay[2] - ay[0]) * (gx - ax[2]) + (ax[0] - ax[2]) * (gy - ay[2])) / D; l2 = 1 - l0 - l1
        zz = l0 * z[a[0]] + l1 * z[a[1]] + l2 * z[a[2]]; k = (l0 > -.02) & (l1 > -.02) & (l2 > -.02) & (zz > buf[y0:y1 + 1, x0:x1 + 1]); buf[y0:y1 + 1, x0:x1 + 1][k] = zz[k]; img[y0:y1 + 1, x0:x1 + 1][k] = cc
    im = Image.fromarray(img.astype(np.uint8)); g = ImageDraw.Draw(im)
    for j in range(900): g.line((420 + j, H - 112, 420 + j, H - 78), fill=tuple(ramp(np.array([j / 899]))[0].astype(int)))
    for t, lab in ((0, "unloaded"), (.25, "10"), (.5, "5"), (1, "2.5")): g.text((420 + 900 * t, H - 68), lab, fill=(75, 84, 97), font=font(42), anchor="ma")
    g.text((390, H - 96), "Factor of safety", fill=(75, 84, 97), font=font(42), anchor="rm"); out = os.path.join(HERE, f.replace("-fine", "") + ".png"); im.resize((1200, 720), Image.LANCZOS).save(out); print(os.path.basename(p), len(F), "facets, lowest", round(1 / U.max(), 2), flush=True)
