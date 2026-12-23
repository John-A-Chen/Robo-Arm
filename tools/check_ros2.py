"""Check the exported hand without needing ROS: python tools/check_ros2.py  (needs numpy)

Reads the finished URDF, moves every joint with hand_kinematics.py and makes sure the parts still meet.
"""
import json, math, os, struct, sys
import xml.etree.ElementTree as ET
import numpy as np

PKG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ros2", "gundam_hand_description")
sys.path.insert(0, os.path.join(PKG, "scripts"))
import hand_kinematics as hk

nums = lambda s: np.array(s.split(), float)


def turn(axis, a):
    x, y, z = axis
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def poses(root, q):
    """Pose of every link for joint positions q."""
    out, joints = {root.get("base"): np.eye(4)}, list(root.iter("joint"))
    while joints:
        rest = []
        for j in joints:
            parent = j.find("parent").get("link")
            if parent not in out:
                rest.append(j)
                continue
            o, T = j.find("origin"), np.eye(4)
            r, p, y = nums(o.get("rpy"))
            T[:3, :3] = turn((0, 0, 1), y) @ turn((0, 1, 0), p) @ turn((1, 0, 0), r)
            T[:3, 3] = nums(o.get("xyz"))
            M, v = np.eye(4), q.get(j.get("name"), 0)
            if j.get("type") == "revolute":
                M[:3, :3] = turn(nums(j.find("axis").get("xyz")), v)
            elif j.get("type") == "prismatic":
                M[:3, 3] = nums(j.find("axis").get("xyz")) * v
            out[j.find("child").get("link")] = out[parent] @ T @ M
        if len(rest) == len(joints):
            sys.exit("joints that connect to nothing: " + ", ".join(j.get("name") for j in rest))
        joints = rest
    return out


def main():
    root = ET.parse(os.path.join(PKG, "urdf", "gundam_hand.urdf")).getroot()
    links = {l.get("name"): l for l in root.iter("link")}
    children = [j.find("child").get("link") for j in root.iter("joint")]
    assert len(set(children)) == len(children), "a link has two parents"
    base, = set(links) - set(children)
    root.set("base", base)
    total = 0
    for name, l in links.items():
        for m in l.iter("mesh"):
            f = os.path.join(PKG, "meshes", os.path.basename(m.get("filename")))
            n, = struct.unpack("<I", open(f, "rb").read(84)[80:])
            assert os.path.getsize(f) == 84 + 50 * n and n, f
        if l.find("inertial") is not None:
            a = {k: float(v) for k, v in l.find("inertial/inertia").attrib.items()}
            e = np.linalg.eigvalsh([[a["ixx"], a["ixy"], a["ixz"]], [a["ixy"], a["iyy"], a["iyz"]], [a["ixz"], a["iyz"], a["izz"]]])
            m = float(l.find("inertial/mass").get("value"))
            assert m > 0 and e[0] > 0 and e[0] + e[1] >= e[2] * .999, f"{name}: impossible mass or inertia"
            total += m
    limits = {j.get("name"): (float(j.find("limit").get("lower")), float(j.find("limit").get("upper"))) for j in root.iter("joint") if j.find("limit") is not None}
    worst = 0
    fingers = hk.load(os.path.join(PKG, "config", "fingers.json"))
    for step in range(101):
        q = {f"{n}_{k}_joint": v for n, f in fingers.items() for k, v in hk.solve(f, f["travel"] * step / 100).items()}
        for k, v in q.items():
            assert limits[k][0] <= v <= limits[k][1], f"{k} leaves its limits"
        T = poses(root, q)
        for n, f in fingers.items():
            at = lambda link, p: (T[f"{n}_{link}"] @ [p[0], 0, p[1], 1])[:3]
            gaps = [at("link_pip", (f["link_pip"], 0)) - at("middle", f["B"]),   # front end of LinkPIP on the middle bone
                    at("link_dip", (f["link_dip"], 0)) - at("distal", f["D"]),   # front end of LinkDIP on the fingertip
                    at("actuator_rod", (0, 0)) - at("proximal", f["R"])]         # actuator rod on the knuckle lever
            worst = max(worst, *(np.linalg.norm(g) for g in gaps))
    print(f"{len(links)} links, {len(children)} joints, {total*1000:.0f} g. Largest gap at any pin over the full stroke: {worst*1000:.4f} mm")
    assert worst < 1e-4, "the linkages come apart"


if __name__ == "__main__":
    main()
