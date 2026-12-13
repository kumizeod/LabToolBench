"""Optional independent MuJoCo component test, not an FR3 trial.

Read the restricted USD geometry; drive only the free probe's pose & velocity.
No target position writes, no welds. Units in path definitions: mm and degrees.
"""

import math
import sys
from pathlib import Path

import mujoco as mj
import numpy as np
from pxr import Gf, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from labtool.exchange_score import beam_clear, pose_ok
from labtool.ftir import PARK, SLOT
from labtool.hard import NAMES, PARTS, outcome
from labtool.probe_path import path

ROOT = Path(__file__).resolve().parent
DT = 0.00025


def vec(x):
    return " ".join(map(str, x))


def model(k):
    s = Usd.Stage.Open(str(ROOT / "probes" / (k + ".usda")))
    base = s.GetPrimAtPath("/World/Exchange" if k == "H1" else "/World/Bench")
    frame = (
        G.Xformable(base).ComputeLocalToWorldTransform(0)
        if k != "H1"
        else Gf.Matrix4d(1)
    )
    gravity = "0 -9.81 0" if k == "H5" else "0 0 -9.81"
    bodies = ["A", "B"] if k == "H1" else [p[0] for p in PARTS[k]]

    def geom(p, xf):
        m = G.Xformable(p).ComputeLocalToWorldTransform(0) * xf.GetInverse()
        center = m.ExtractTranslation()
        dims = np.linalg.norm(np.array(m)[:3, :3], axis=1)
        if p.IsA(G.Cube):
            size = dims * G.Cube(p).GetSizeAttr().Get() / 2
            shape = "box"
        else:
            cyl = G.Cylinder(p)
            size = [cyl.GetRadiusAttr().Get(), cyl.GetHeightAttr().Get() / 2]
            shape = "cylinder"
        return f'<geom name="{p.GetPath()}" type="{shape}" pos="{vec(center)}" size="{vec(size)}"/>'

    def descendants(p, xf):
        return "".join(
            geom(c, xf) for c in Usd.PrimRange(p) if c.HasAPI(P.CollisionAPI)
        )

    xml = f'''<mujoco><compiler angle="degree"/><option timestep="{DT}" gravity="{gravity}" integrator="implicitfast" cone="elliptic" iterations="80"/>
    <default><geom solref=".001 1" solimp=".97 .99 .0001" friction=".55 .002 .0001" condim="3"/></default><worldbody>'''
    for part in base.GetChildren():
        if part.GetName() not in bodies and not part.IsA(P.Joint):
            xml += descendants(part, frame)
    for j, name in enumerate(bodies):
        p = base.GetChild(name)
        world = G.Xformable(p).ComputeLocalToWorldTransform(0)
        pos = (world * frame.GetInverse()).ExtractTranslation()
        if name == "Stop":
            pos = Gf.Vec3d(0, 0.0015, 0.004)
        xml += f'<body name="{name}" pos="{vec(pos)}">'
        if k == "H1":
            xml += "<freejoint/>"
        else:
            _, _, axis, lo, hi, _ = PARTS[k][j]
            unit = 1 if k == "H3" else 0.001
            damping = 0.00002 if k == "H3" else 0.16
            xml += f'<joint type="{"hinge" if k == "H3" else "slide"}" axis="{vec(Gf.Vec3d.Axis("XYZ".index(axis)))}" range="{lo * unit} {hi * unit}" damping="{damping}"/>'
        xml += descendants(p, world)
        if name != "Carriage":
            xml += "</body>"
    if k == "H4":
        xml += "</body>"
    tool = s.GetPrimAtPath("/World/Reference")
    xml += '<body name="Tool"><freejoint/><inertial pos="0 0 0" mass="2" diaginertia=".01 .01 .01"/>'
    xml += descendants(tool, G.Xformable(tool).ComputeLocalToWorldTransform(0))
    m = mj.MjModel.from_xml_string(xml + "</body></worldbody></mujoco>")
    for name in bodies:
        body = m.body(name)
        ratio = P.MassAPI(base.GetChild(name)).GetMassAttr().Get() / body.mass[0]
        body.mass[:] *= ratio
        body.inertia[:] *= ratio
    mj.mj_setConst(m, mj.MjData(m))
    return m


def run(k):
    m = model(k)
    d = mj.MjData(m)
    names = [m.geom(i).name for i in range(m.ngeom)]
    contacts = set()
    max_depth = 0.0
    protected = False
    start = None
    from collections import deque

    window = deque()
    surfaces = {
        "H1": {"Bridge"},
        "H2": {"Lug"},
        "H3": {"Post0", "Post1"},
        "H4": {"Side0", "Side1", "Bar0", "Bar1"},
        "H5": {"Insert"},
    }[k]
    points = list(path(k))
    for seconds, p in points + [(2.1, points[-1][1])]:
        end = np.array([*p[:3], p[3] if len(p) > 3 else 0], float)
        if start is None:
            start = end
        n = round(seconds / DT)
        for step in range(n):
            u = step / n
            xyz = start + (end - start) * (u * u * (3 - 2 * u))
            vel = (end - start) * 6 * u * (1 - u) / seconds
            a = math.radians(xyz[3]) / 2
            d.qpos[-7:-4] = xyz[:3] / 1000
            d.qpos[-4:] = [math.cos(a), 0, 0, math.sin(a)]
            d.qvel[-6:-3] = vel[:3] / 1000
            d.qvel[-3:] = [0, 0, math.radians(vel[3])]
            mj.mj_step(m, d)
            if len(window) >= int(2 / DT) + 1:
                window.popleft()
            window.append(d.qpos[:-7].copy())
            for c in d.contact:
                g0, g1 = names[c.geom1], names[c.geom2]
                if "Reference" in g1:
                    g0, g1 = g1, g0
                if "Reference" in g0:
                    contacts.add(g1.rsplit("/", 1)[-1])
                    if g1.endswith(("/Film", "/Optic", "/Blade")):
                        protected = True
                    if (
                        k == "H5"
                        and g1.endswith("/Insert")
                        and math.hypot(*c.pos[:2]) < 0.0017
                    ):
                        protected = True
                max_depth = max(max_depth, -c.dist * 1000)
        start = end
    if k == "H1":

        def pose(name):
            obj = d.body(name)
            return (obj.xpos * 1000, obj.xmat.reshape(3, 3).T)

        a, b = pose("A"), pose("B")
        success = pose_ok(a, PARK) and pose_ok(b, SLOT) and beam_clear(b)
        values = [*a[0], *b[0]]
    else:
        values = d.qpos[:-7] * (180 / math.pi if k == "H3" else 1000)
        success = outcome(k, values)
    span = np.ptp(np.array(window), axis=0)
    # Tighter than goal tolerances. H1 bounds both translation and quaternion components.
    steady = np.max(span) < (0.0001 if k == "H3" else 0.00002)
    print(
        k,
        np.round(values, 4),
        "geometry goal",
        bool(success),
        "tool touched",
        sorted(contacts),
        "steady",
        bool(steady),
        "protected",
        protected,
        "max overlap mm",
        round(max_depth, 4),
        flush=True,
    )
    return (
        success
        and steady
        and not protected
        and bool(contacts)
        and contacts <= surfaces
        and max_depth < 0.1
    )


if __name__ == "__main__":
    results = [run(k) for k in (sys.argv[1:] or NAMES)]
    if not all(results):
        sys.exit(1)
