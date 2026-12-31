"""Finger joint angles from the knuckle angle: two four-bars plus the actuator. Same pivots as the SolidWorks parts."""
import numpy as np, math
R2 = lambda a: np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
K = np.zeros(2); A = np.array([-2.45, -7.3]); T = np.array([-77.5, 1.25])
P0 = np.array([37.583, 0]); C0 = np.array([35.792, -6.248]); Rr0 = np.array([-5.06, 10.37]); B0 = np.array([-5.766, 2.777]); Q0 = np.array([22.138, -.398]); D0 = np.array([-6.726, 2.569])
LP, LD, CLOSED = 35.5, 19.2, 72.5
an = lambda v: math.atan2(v[1], v[0])

def meet(c0, r0, c1, r1, near):
    d = c1 - c0; L = np.hypot(*d); a = (r0*r0 - r1*r1 + L*L)/(2*L); h = math.sqrt(max(0, r0*r0 - a*a)); m = c0 + d/L*a; n = np.array([-d[1], d[0]])/L*h
    return min((m + n, m - n), key=lambda q: np.hypot(*(q - near)))

def solve(deg_list):
    out = []; b = q = None
    for t in deg_list:
        a1 = -math.radians(t); P = R2(a1) @ P0; C = R2(a1) @ C0; Rr = R2(a1) @ Rr0
        b = meet(A, LP, P, np.hypot(*B0), P + B0 if b is None else b); a2 = an(b - P) - an(B0); Q = P + R2(a2) @ Q0
        q = meet(C, LD, Q, np.hypot(*D0), Q + D0 if q is None else q); a3 = an(q - Q) - an(D0)
        out.append(dict(curl=t, a1=a1, a2=a2, a3=a3, P=P, Q=Q, C=C, R=Rr, B=b, D=q, lp=an(b - A), ld=an(q - C), act=an(Rr - T), stroke=float(np.hypot(*(Rr - T)) - CLOSED)))
    return out

if __name__ == "__main__":
    import json
    S = json.load(open("sw/poses.json")); L = {s["curl"]: s for s in solve([i*.5 for i in range(155)])}; worst = 0
    for k, c in S.items():
        s = L[float(k)]; g = lambda n: c[n]
        for n, a, p in (("First Bone Plate Left-1", "a1", K), ("Middle Bone Plate Left-1", "a2", s["P"]), ("Fingertip-1", "a3", s["Q"]), ("LinkPIP-1", "lp", A), ("LinkDIP-1", "ld", s["C"])):
            t = g(n); da = (math.degrees(math.atan2(t[1], t[0]) - s[a]) + 180) % 360 - 180; dp = math.dist((t[9]*1e3, t[10]*1e3), p); worst = max(worst, abs(da), dp)
    print("largest difference from SolidWorks, degrees or mm:", round(worst, 4)); s = L[64.0]; print("at 64: stroke %.2f, total bend %.0f" % (s["stroke"], -math.degrees(s["a3"]) % 360))
