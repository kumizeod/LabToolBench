"""Local contact replay on the guide's USD boxes, not FR3 or a scored episode.
Run with requirements-probe.txt. SI units inside MuJoCo, millimetres for reporting.
"""

import argparse
import math
import numpy as np
import mujoco as mj
from pxr import Usd, UsdGeom as G, UsdPhysics as P
from labtool.instruments import CORE, GUIDES, scene_path
from labtool.onsite import Instrument, DEVICE
from labtool.assist import release
from labtool.framing import corners
from labtool.exchange_score import beam_clear
from labtool.pointer import smooth

DT = 0.00025
# seated origins, support names, nominal masses kg, allowable position error mm
SETUP = {
    "I1": ([505, 0, 157.1], "Floor", 0.012, 0.75),
    "I5": ([322.74, 105, 73.2], "Block0", 0.042, 1.5),
    "I8": ([460, 212, 136], "Sill", 0.004, 1.25),
    "I9": ([520, 0, 209], "Bed", 0.016, 2),
}


def vec(v):
    return " ".join(map(str, v))


def model(key, offset):
    stage = Usd.Stage.Open(str(scene_path(GUIDES[key][0])))
    g = Instrument(stage, key)
    g.position(5.4)
    goal, _, mass, _ = SETUP[key]
    travel = np.array(g.delta)
    center = np.array(goal) * 0.001
    perturb = np.zeros(3)
    perturb[1 if key == "I5" else 0] = offset * 0.001
    target_start = center + travel + (0 if key == "I9" else perturb)
    fixed = {"I1": "/World/Exchange/Beam", "I5": "/World/CarrierSupport"}.get(
        key, DEVICE + "Interaction"
    )

    def geom(p, origin, prefix):
        lo, *_, hi = np.array(corners(stage, p.GetPath()))
        assert p.IsA(G.Cube) and P.CollisionAPI(p).GetCollisionEnabledAttr().Get()
        return f'<geom name="{prefix}{p.GetName()}" type="box" size="{vec((hi - lo) / 2)}" pos="{vec((hi + lo) / 2 - origin)}"/>'

    xml = f"""<mujoco><option timestep="{DT}" cone="elliptic" integrator="implicitfast" iterations="80" impratio="10"/>
    <default><geom friction=".55 .002 .0001" solref=".0008 1" solimp=".98 .99 .0001" condim="3"/></default><worldbody>"""
    for p in stage.GetPrimAtPath(fixed).GetChildren():
        if p.IsA(G.Cube) and p.HasAPI(P.CollisionAPI):
            xml += geom(p, 0, "seat_")
    if key == "I9":
        # Tangent boxes inscribe the same 72-sided bore. Outer casing is omitted.
        for i in range(72):
            a = (i + 0.5) * 2 * math.pi / 72
            r = 0.016 * math.cos(math.pi / 72) + 0.001
            pos = (0.52 + r * math.sin(a), 0, 0.214 + r * math.cos(a))
            xml += f'<geom name="wall_{i}" type="box" pos="{vec(pos)}" size=".0008 .258 .001" quat="{vec([math.cos(a / 2), 0, math.sin(a / 2), 0])}"/>'
    xml += f'<body name="target" pos="{vec(target_start)}"><freejoint/>'
    for part in g.parts:
        for p in Usd.PrimRange(part):
            if p.HasAPI(P.CollisionAPI):
                xml += geom(p, center, "item_")
    xml += "</body>"
    for side, attr in g.tools.items():
        axis = (side, 0, 0) if key == "I5" else (0, side, 0)
        xml += f'<body name="tool{side}" gravcomp="1"><joint type="slide" armature="12" axis="{("0 1 0" if key == "I9" else "0 0 1")}"/>'
        if side:
            xml += (
                f'<joint type="slide" axis="{vec(axis)}" damping="4" armature=".04"/>'
            )
        elif key == "I1":
            xml += '<joint type="slide" axis="0 1 0"/>'
        for p in attr.GetAttr().GetPrim().GetChildren():
            xml += geom(p, -perturb, "tool" + str(side) + "_")
        xml += "</body>"
    m = mj.MjModel.from_xml_string(xml + "</worldbody></mujoco>")
    b = m.body("target")
    ratio = mass / b.mass[0]
    b.mass[:] *= ratio
    b.inertia[:] *= ratio
    mj.mj_setConst(m, mj.MjData(m))
    return m, travel, center, list(g.tools)


def replay(key, offset=0, disabled=False):
    m, travel, center, sides = model(key, offset)
    _, support, _, tol = SETUP[key]
    names = [m.geom(i).name for i in range(m.ngeom)]
    if disabled:
        for i, n in enumerate(names):
            if n.startswith("tool"):
                m.geom_contype[i] = m.geom_conaffinity[i] = 0
    d = mj.MjData(m)
    contacts = set()
    unsafe = set()
    window = []
    depth = 0
    arrival = None
    ax = 1 if key == "I9" else 2

    def drive(t):
        x = travel[ax] * (1 - smooth(t, 1, 5.4))
        if key in ("I5", "I8"):
            # Stop just above the support before release, so slip cannot drive the part into it.
            x += 0.0004 * smooth(t, 1, 5.4)
        r = release(key, 1, t) * 0.001
        return x + r[ax], r[1]

    previous = drive(0)
    supported = True
    carried = True
    for step in range(int(8 / DT)):
        t = step * DT
        nxt = drive(t + DT)
        for j, side in enumerate(sides):
            idx = 2 * j
            for k in range(1 if key != "I1" else 2):
                d.qpos[7 + idx + k] = previous[k]
                d.qvel[6 + idx + k] = (nxt[k] - previous[k]) / DT
            if side:
                # One force-limited closing drive per adapter, no target attachment.
                f = 2.5 if key == "I5" else 0.4
                d.qfrc_applied[7 + idx] = (
                    -f
                    if t < 5.4
                    else 1800 * (0.004 * smooth(t, 5.4, 6) - d.qpos[8 + idx])
                    - 16 * d.qvel[7 + idx]
                )
        previous = nxt
        speed = np.linalg.norm(d.qvel[:3])
        mj.mj_step(m, d)
        active = set()
        for c in d.contact:
            a, b = sorted((names[c.geom1], names[c.geom2]))
            depth = max(depth, -1000 * c.dist)
            if a.startswith("item_") and b.startswith("tool"):
                active.add(b.split("_")[0])
                contacts.add(b)
            elif "tool" in a + b or b.startswith("wall"):
                unsafe.add((a, b))
            if b == "seat_" + support and a.startswith("item_"):
                active.add("support")
                if arrival is None:
                    arrival = speed
        if 1.1 < t < 5.3 and key != "I9":
            carried &= all("tool" + str(s) in active for s in sides)
        if t > 7.6:
            supported &= active == {"support"}
            window.append(d.qpos[:7].copy())
    xyz = d.qpos[:3] * 1000
    error = np.linalg.norm(xyz - center * 1000)
    angle = math.degrees(2 * math.acos(min(1, abs(d.qpos[3]))))
    stable = np.max(np.ptp(window, axis=0)) < 0.00005
    beam = key != "I1" or beam_clear((xyz, d.body("target").xmat.reshape(3, 3).T))
    seated = error < tol and angle < 1.5 and stable and supported and beam
    goal = seated and not unsafe and depth < 0.1
    passed = bool(goal and contacts and carried)
    print(
        key,
        offset,
        "disabled" if disabled else "assisted",
        "error mm",
        round(error, 4),
        "deg",
        round(angle, 3),
        "penetration mm",
        round(depth, 4),
        "carried",
        carried,
        "supported",
        supported,
        "stable",
        stable,
        "blocked",
        list(unsafe)[:2],
        "touch",
        sorted(contacts),
        "seated",
        bool(seated),
        "support approach m/s",
        None if arrival is None else round(arrival, 4),
        "pass",
        passed,
        flush=True,
    )
    return passed, bool(seated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="*", metavar="ID")
    parser.add_argument(
        "--sweep",
        action="store_true",
        help="Also offset the approach and disable tool contacts in a control run.",
    )
    args = parser.parse_args()
    for key in args.keys or CORE:
        if key not in CORE:
            parser.error("Unknown tool, expected one of " + ", ".join(CORE))
        delta = 0.4 if key == "I1" else 1
        for offset in [0, -delta, delta] if args.sweep else [0]:
            if not replay(key, offset)[0]:
                raise SystemExit(1)
        if args.sweep:
            # A pre-aligned free fall can reach the same pose. Report that evidence.
            replay(key, disabled=True)
