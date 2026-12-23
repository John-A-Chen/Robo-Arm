"""How far every joint of a finger turns for a given actuator travel.

Each finger has one actuator and two crossed four-bar linkages. URDF can't hold closed loops, so this
solves them and gives the angle of every joint. Pin positions come from config/fingers.json, in metres,
in each finger's own frame: x forwards, z towards the back of the hand, knuckle at (0, 0).
"""
import json
import math


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _rot(p, a):
    """Curl by angle a: a positive turn about y takes x towards -z."""
    c, s = math.cos(a), math.sin(a)
    return (c * p[0] + s * p[1], -s * p[0] + c * p[1])


def _add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def _sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def _curl(p):
    """Direction of p as a curl angle (0 is forwards, positive is down)."""
    return math.atan2(-p[1], p[0])


def _wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def _meet(a, b, o, c, side):
    """Pin at distance b from a and c from o, or None if the link can't reach."""
    d = _sub(o, a)
    e = math.hypot(*d)
    if e > b + c or e < abs(b - c):
        return None
    k = (b * b - c * c + e * e) / (2 * e)
    h = side * math.sqrt(max(0.0, b * b - k * k))
    u = (d[0] / e, d[1] / e)
    return (a[0] + k * u[0] - h * u[1], a[1] + k * u[1] + h * u[0])


def solve(f, travel):
    """Joint positions for one finger. travel is in metres and is held inside the finger's range."""
    travel = min(max(travel, 0.0), f["travel"])
    T, R = f["T"], f["R"]
    length = f["closed_length"] + travel
    r, t = math.hypot(*R), math.hypot(*T)
    between = math.acos(max(-1.0, min(1.0, (r * r + t * t - length * length) / (2 * r * t))))
    # the lever pin sits above the line from the knuckle to the rear pivot
    mcp = _wrap(_curl(T) + between - _curl(R))
    P = _rot(f["P"], mcp)
    B = _meet(f["A"], f["link_pip"], P, math.hypot(*f["B"]), f["side_pip"])
    if B is None:
        raise ValueError("LinkPIP can't reach")
    middle = _wrap(_curl(_sub(B, P)) - _curl(f["B"]))
    C = _add(P, _rot(f["C"], mcp))
    Q = _add(P, _rot(f["Q"], middle))
    D = _meet(C, f["link_dip"], Q, math.hypot(*f["D"]), f["side_dip"])
    if D is None:
        raise ValueError("LinkDIP can't reach")
    distal = _wrap(_curl(_sub(D, Q)) - _curl(f["D"]))
    rod = _curl(_sub(_rot(R, mcp), T))
    return {
        "mcp": mcp,
        "pip": _wrap(middle - mcp),
        "dip": _wrap(distal - middle),
        "link_pip": _wrap(_curl(_sub(B, f["A"]))),
        "link_dip": _wrap(_curl(_sub(D, C)) - mcp),
        "actuator_pivot": rod,
        "actuator": travel,
    }
