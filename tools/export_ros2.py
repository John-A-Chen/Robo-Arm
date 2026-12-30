"""Build ros2/gundam_hand_description from Hand 2.SLDASM.

Run on Windows with SolidWorks installed:  python tools/export_ros2.py
The assembly is opened read-only and never saved. Needs numpy, scipy and pywin32.

ROS axes: x towards the fingertips, y towards the index finger, z towards the back of the hand.
Each finger's joints are zero in the CAD's straight pose, except the knuckle, which is zero when
the first bone is level.
"""
import json, math, os, struct, sys
import numpy as np
from scipy.spatial import ConvexHull

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "ros2", "gundam_hand_description")
HAND = os.path.join(ROOT, "cad", "Hand 2", "Iteration 6", "Hand 2.SLDASM")
sys.path.insert(0, os.path.join(PKG, "scripts"))
import hand_kinematics as hk

FINGERS = {"Finger 2-1": "index", "Finger 2-2": "middle", "Finger 2-3": "ring", "Finger 2-4": "pinky"}
KNUCKLE_STOP = math.radians(95)
TO_ROS = np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], float)  # SolidWorks axes to ROS axes
# colour and density (kg/m3). Printed parts assume solid PA6; the actuator is an estimate.
LOOK = {"printed": ((.92, .92, .93, 1), 1140), "link": ((.45, .47, .52, 1), 1140), "steel": ((.75, .76, .78, 1), 7850),
        "actuator": ((.12, .12, .13, 1), 1500), "tube": ((.8, .81, .83, 1), 2700)}


def read_solidworks():
    """[(component name, part file, configuration, 4x4 pose)], {(file, cfg): triangles}, all in metres."""
    import pythoncom
    import win32com.client as w
    ref = lambda: w.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    sw = w.dynamic.Dispatch(w.Dispatch("SldWorks.Application")._oleobj_)
    sw.Visible = True
    doc = sw.OpenDoc6(HAND, 2, 1 | 2, "", ref(), ref())  # silent, read-only
    if doc is None:
        sys.exit("SolidWorks could not open " + HAND)
    parts, shapes = [], {}
    for c in doc.GetComponents(False):
        path = c.GetPathName
        if c.GetSuppression2 == 0 or not path.lower().endswith(".sldprt"):
            continue
        a, pose = c.Transform2.ArrayData, np.eye(4)
        pose[:3, :3], pose[:3, 3] = np.array(a[:9]).reshape(3, 3).T, a[9:12]
        key = (os.path.basename(path)[:-7], c.ReferencedConfiguration)
        if key not in shapes:
            tri = [f.GetTessTriangles(True) for b in c.GetBodies2(0) or [] for f in w.dynamic.Dispatch(b._oleobj_).GetFaces()]
            shapes[key] = np.concatenate([np.array(t, float).reshape(-1, 3, 3) for t in tri if t])
        parts.append((c.Name2, *key, pose))
    return parts, shapes


def look_of(stem):
    if stem.startswith(("socket", "hexagon", "prevailing")) or stem == "LAWR inner rod":
        return "steel"
    if stem == "LAWR outer tube":
        return "tube"
    if stem.startswith("LAWR"):
        return "actuator"
    return "link" if stem.startswith(("Link", "Phalanx Middle")) else "printed"


def mass_of(tri, density):
    """Mass, centre and inertia about the centre of a closed mesh."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    six = np.einsum("ij,ij->i", a, np.cross(b, c))
    vol = six.sum() / 6
    centre = ((a + b + c) * six[:, None]).sum(0) / 24 / vol
    s = a + b + c
    second = sum(np.einsum("i,ij,ik->jk", six, v, v) for v in (a, b, c, s)) / 120
    second -= vol * np.outer(centre, centre)
    return density * vol, centre, density * (np.trace(second) * np.eye(3) - second)


def write_stl(name, tri):
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(os.path.join(PKG, "meshes", name), "wb") as f:
        f.write(b"gundam_hand".ljust(80) + struct.pack("<I", len(tri)) + rec.tobytes())


def hull(tri):
    pts = tri.reshape(-1, 3)
    h = ConvexHull(pts)
    out, mid = pts[h.simplices], pts.mean(0)
    flip = np.einsum("ij,ij->i", np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), out[:, 0] - mid) < 0
    out[flip] = out[flip][:, ::-1]
    return out


class Robot:
    def __init__(self, name):
        self.out = [f'<?xml version="1.0"?>', "<!-- Made by tools/export_ros2.py from Hand 2.SLDASM. Edit that, not this. -->", f'<robot name="{name}">']
        for k, (rgba, _) in LOOK.items():
            self.out.append(f'  <material name="{k}"><color rgba="{" ".join(map(str, rgba))}"/></material>')

    def link(self, name, pieces, solid=True):
        """pieces: [(look, triangles in the link's frame)]"""
        if not pieces:
            self.out.append(f'  <link name="{name}"/>')
            return 0
        o = [f'  <link name="{name}">']
        ms = [mass_of(t, LOOK[k][1]) for k, t in pieces]
        m = sum(x[0] for x in ms)
        com = sum(x[0] * x[1] for x in ms) / m
        I = sum(x[2] + x[0] * (np.dot(x[1] - com, x[1] - com) * np.eye(3) - np.outer(x[1] - com, x[1] - com)) for x in ms)
        o.append(f'    <inertial><origin xyz="{vec(com)}"/><mass value="{m:.6g}"/><inertia ixx="{I[0,0]:.4g}" ixy="{I[0,1]:.4g}" ixz="{I[0,2]:.4g}" iyy="{I[1,1]:.4g}" iyz="{I[1,2]:.4g}" izz="{I[2,2]:.4g}"/></inertial>')
        mesh = lambda f: f'<geometry><mesh filename="package://gundam_hand_description/meshes/{f}"/></geometry>'
        for look in dict.fromkeys(k for k, _ in pieces):
            write_stl(f"{name}_{look}.stl", np.concatenate([t for k, t in pieces if k == look]))
            o.append(f'    <visual>{mesh(f"{name}_{look}.stl")}<material name="{look}"/></visual>')
        if solid:
            write_stl(f"{name}_collision.stl", hull(np.concatenate([t for _, t in pieces])))
            o.append(f'    <collision>{mesh(f"{name}_collision.stl")}</collision>')
        self.out += o + ["  </link>"]
        return m

    def joint(self, name, kind, parent, child, xyz=(0, 0, 0), yaw=0, axis=None, limit=None):
        o = [f'  <joint name="{name}" type="{kind}">', f'    <parent link="{parent}"/><child link="{child}"/>',
             f'    <origin xyz="{vec(xyz)}" rpy="0 0 {yaw:.8g}"/>']
        if axis:
            low, high, effort, speed = limit
            o.append(f'    <axis xyz="{axis}"/><limit lower="{low:.6g}" upper="{high:.6g}" effort="{effort}" velocity="{speed}"/>')
        self.out += o + ["  </joint>"]


vec = lambda v: " ".join(f"{0 if abs(x) < 1e-9 else x:.8g}" for x in v)


def build(parts, shapes):
    for old in os.listdir(os.path.join(PKG, "meshes")):
        if old.endswith(".stl"):
            os.remove(os.path.join(PKG, "meshes", old))
    robot, config, mass = Robot("gundam_hand"), {}, 0
    world = np.eye(4)
    world[:3, :3] = TO_ROS
    placed = [(n, stem, cfg, world @ pose) for n, stem, cfg, pose in parts]
    tri = lambda stem, cfg, pose: shapes[stem, cfg] @ pose[:3, :3].T + pose[:3, 3]
    robot.link("hand_base", [])
    mass += robot.link("palm", [("printed", tri(s, c, p)) for n, s, c, p in placed if n.startswith("palm")])
    robot.joint("palm_joint", "fixed", "hand_base", "palm")

    for prefix, name in FINGERS.items():
        mine = [(n.split("/", 1)[1], s, c, p) for n, s, c, p in placed if n.startswith(prefix + "/")]
        first = lambda stem: next(p for _, s, _, p in mine if s == stem)
        side = first("LAWR housing")[:3, 2]  # across the finger, towards the index
        side = side * np.sign(side[1])
        yaw = math.atan2(-side[0], side[1])
        turn = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
        knuckle = first("Phalanx Proximal")[:3, 3]
        centre = first("Base")[:3, 3]
        knuckle = knuckle + side * np.dot(centre - knuckle, side)  # onto the finger's middle plane
        local = lambda pts: (np.asarray(pts) - knuckle) @ turn
        pin = lambda p: local(p)[[0, 2]]

        P, Q = pin(first("Phalanx Middle")[:3, 3]), pin(first("Phalanx Distal")[:3, 3])
        def far_end(stem):  # the pin at the other end of a link
            pose, s = next((p, shapes[s, c]) for _, s, c, p in mine if s == stem)
            low, high = s.reshape(-1, 3).min(0), s.reshape(-1, 3).max(0)
            i = int(np.argmax(high - low))
            length = {"LinkPIP": {"index": .035, "middle": .035, "ring": .035, "pinky": .0275},
                      "LinkDIP": {"index": .020, "middle": .024, "ring": .020, "pinky": .016}}[stem][name]
            end = np.zeros(3)
            end[i] = length * np.sign(high[i] + low[i])
            return pin(pose[:3, 3]), pin(pose[:3, :3] @ end + pose[:3, 3]), length
        A, B, link_pip = far_end("LinkPIP")
        C, D, link_dip = far_end("LinkDIP")
        T, R = pin(first("LAWR housing")[:3, 3]), pin(first("LAWR rod end")[:3, 3])
        stroke = int(next(c for _, s, c, _ in mine if s == "LAWR outer tube")[1:]) / 1000
        closed = .0575 + stroke

        level = math.atan2(-P[1], P[0])  # knuckle angle in the CAD pose
        back = lambda v: [float(x) for x in hk._rot(v, -level)]
        side_of = lambda a, b, o: float(np.sign(np.cross(o - a, b - a)))
        f = {"closed_length": closed, "travel": stroke, "T": T.tolist(), "R": back(R), "A": A.tolist(), "P": back(P),
             "B": back(B - P), "C": back(C - P), "Q": back(Q - P), "D": back(D - Q), "link_pip": link_pip, "link_dip": link_dip,
             "side_pip": side_of(A, B, P), "side_dip": side_of(C, D, Q), "cad_travel": float(np.hypot(*(R - T)) - closed), "cad_mcp": level}
        for i in range(2501):  # stop where the knuckle does
            if hk.solve(f, stroke * i / 2500)["mcp"] > KNUCKLE_STOP:
                f["travel"] = round(stroke * (i - 1) / 2500, 6)
                break
        config[name] = f

        def group(names, origin, angle):
            """Shapes in a frame at pin `origin`, curled by `angle` in the CAD pose."""
            c, s = math.cos(angle), math.sin(angle)
            un = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])  # R_y(angle), applied on the right to undo it
            return [(look_of(s_), (local(tri(s_, c_, p_)) - np.array([origin[0], 0, origin[1]])) @ un) for n_, s_, c_, p_ in mine if names(n_, s_, p_)]
        steel = lambda s: look_of(s) == "steel" and not s.startswith("LAWR")
        near = lambda p, at: min((np.hypot(*(pin(p[:3, 3]) - o)), i) for i, o in enumerate((np.zeros(2), P, Q)))[1] == at
        body = {"LAWR housing", "LAWR end cap", "LAWR outer tube", "LAWR cable"}
        rod_angle = math.atan2(-(R - T)[1], (R - T)[0])
        pip_angle, dip_angle = (math.atan2(-(e - s)[1], (e - s)[0]) for s, e in ((A, B), (C, D)))
        n = lambda s: f"{name}_{s}"
        xz = lambda v: (v[0], 0, v[1])
        robot.link(n("mount"), group(lambda _, s, p: s == "Base" or steel(s) and near(p, 0), (0, 0), 0))
        robot.link(n("proximal"), group(lambda _, s, p: s == "Phalanx Proximal" or steel(s) and near(p, 1), (0, 0), level))
        robot.link(n("middle"), group(lambda _, s, p: s == "Phalanx Middle" or steel(s) and near(p, 2), P, level))
        robot.link(n("distal"), group(lambda _, s, p: s == "Phalanx Distal", Q, level))
        robot.link(n("link_pip"), group(lambda _, s, p: s == "LinkPIP", A, pip_angle), solid=False)
        robot.link(n("link_dip"), group(lambda _, s, p: s == "LinkDIP", C, dip_angle), solid=False)
        robot.link(n("actuator_body"), group(lambda _, s, p: s in body, T, rod_angle))
        robot.link(n("actuator_rod"), group(lambda _, s, p: s in ("LAWR rod end", "LAWR inner rod"), R, rod_angle), solid=False)
        all_ = [hk.solve(f, f["travel"] * i / 200) for i in range(201)]
        def limit(key, effort, speed):
            v = [a[key] for a in all_]
            return min(v) - .01, max(v) + .01, effort, speed
        turnj = lambda j, parent, child, at: robot.joint(n(j + "_joint"), "revolute", parent, child, at, 0, "0 1 0", limit(j, 2, 6))
        robot.joint(n("mount_joint"), "fixed", "palm", n("mount"), knuckle, yaw)
        turnj("mcp", n("mount"), n("proximal"), (0, 0, 0))
        turnj("pip", n("proximal"), n("middle"), xz(f["P"]))
        turnj("dip", n("middle"), n("distal"), xz(f["Q"]))
        turnj("link_pip", n("mount"), n("link_pip"), xz(A))
        turnj("link_dip", n("proximal"), n("link_dip"), xz(hk._add(f["P"], f["C"])))
        turnj("actuator_pivot", n("mount"), n("actuator_body"), xz(T))
        robot.joint(n("actuator_joint"), "prismatic", n("actuator_body"), n("actuator_rod"), (closed, 0, 0), 0, "1 0 0", (0, f["travel"], 60, .02))
    robot.out.append("</robot>")
    with open(os.path.join(PKG, "urdf", "gundam_hand.urdf"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(robot.out) + "\n")
    with open(os.path.join(PKG, "config", "fingers.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(config, fh, indent=1)
    # the four actuators on their own, for the slider window
    s = ['<?xml version="1.0"?>', '<robot name="hand_actuators">', '  <link name="hand_base"/>']
    for name, f in config.items():
        s += [f'  <link name="{name}"/>', f'  <joint name="{name}_actuator_joint" type="prismatic"><parent link="hand_base"/><child link="{name}"/><axis xyz="1 0 0"/><limit lower="0" upper="{f["travel"]:.6g}" effort="60" velocity="0.02"/></joint>']
    with open(os.path.join(PKG, "urdf", "actuators.urdf"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(s + ["</robot>"]) + "\n")
    return config


if __name__ == "__main__":
    for name, f in build(*read_solidworks()).items():
        end = hk.solve(f, f["travel"])
        print(f'{name:7s} travel {f["travel"]*1000:.1f} mm, knuckle {math.degrees(end["mcp"]):.1f}, middle {math.degrees(end["pip"]):.1f}, end {math.degrees(end["dip"]):.1f} deg')
