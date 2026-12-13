"""Rigid nonpenetration certificates for five synthetic fixtures. No PhysX claims."""

from itertools import product
from pathlib import Path

import numpy as np
from pxr import Gf, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from labtool.ftir import SLOT, SOURCE
from labtool.hard import HOUSING, NAMES, PARTS

ROOT = Path(__file__).resolve().parent
EPS = 0.0001  # millimetres, tolerance for serialized float seam coordinates


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def metrics(stage):
    results = []
    for side in ("left", "right"):
        link = stage.GetPrimAtPath("/World/FR3/fr3_" + side + "finger")
        boxes = [link.GetChild("collision_" + str(i)) for i in range(4)]
        require(
            set(boxes) == {p for p in Usd.PrimRange(link) if p.HasAPI(P.CollisionAPI)},
            "finger set",
        )
        points = []
        widths = []
        matrices = []
        radii = []
        for p in boxes:
            require(
                p.IsA(G.Cube) and P.CollisionAPI(p).GetCollisionEnabledAttr().Get(),
                "finger collision",
            )
            m = np.array(G.Xformable(p).GetLocalTransformation())
            m[:3, :3] *= G.Cube(p).GetSizeAttr().Get()
            m[:, :3] *= 1000
            matrices.append(m)
            corners = np.array(list(product((-0.5, 0.5), repeat=3))) @ m[:3, :3]
            widths.append(np.linalg.svd(m[:3, :3], compute_uv=False).min())
            radii.append(np.linalg.norm(corners, axis=1).max())
            points.extend(corners + m[3, :3])
        # Explicit points in pairwise intersections certify connectedness of the union.
        for i, j, y, z in ((0, 1, 11.1, 2), (0, 2, 19, 19.7), (2, 3, 8, 37)):
            for n in (i, j):
                xyz = (np.array([0, y, z, 1]) @ np.linalg.inv(matrices[n]))[:3]
                require(abs(xyz).max() < 0.5, "disconnected finger")
        diameter = max(
            np.linalg.norm(np.array(points) - v, axis=1).max() for v in points
        )
        results.append((diameter, max(widths), max(radii), min(widths)))
    return results


def bounds(p, frame):
    require(
        p
        and p.IsActive()
        and p.HasAPI(P.CollisionAPI)
        and P.CollisionAPI(p).GetCollisionEnabledAttr().Get(),
        "missing solid " + str(p),
    )
    xf = G.Xformable(p).ComputeLocalToWorldTransform(0) * frame.GetInverse()
    m = np.array(xf)[:3, :3]
    require(np.allclose(m, np.diag(np.diag(m)), atol=1e-8), "misaligned solid")
    if p.IsA(G.Cube):
        half = np.abs(np.diag(m)) * G.Cube(p).GetSizeAttr().Get() * 500
    else:
        require(
            p.IsA(G.Cylinder) and G.Cylinder(p).GetAxisAttr().Get() == "Z",
            "unsupported shape",
        )
        c = G.Cylinder(p)
        half = (
            np.abs(np.diag(m))
            * np.array([c.GetRadiusAttr().Get()] * 2 + [c.GetHeightAttr().Get() / 2])
            * 1000
        )
    center = np.array(xf.ExtractTranslation()) * 1000
    return center - half, center + half


def certificate(stage, k):
    get = stage.GetPrimAtPath
    hands = metrics(stage)
    require(
        G.GetStageMetersPerUnit(stage) == 1 and G.GetStageUpAxis(stage) == "Z", "units"
    )
    if k == "H1":
        pockets = [
            (
                "/World/Exchange/" + n + "/",
                Gf.Matrix4d(1).SetTranslate(Gf.Vec3d(*c) / 1000),
                52,
                10,
                -38.1,
                108,
                ["/World/Exchange/" + p],
            )
            for n, c, p in (("Beam", SLOT, "A"), ("Supply", SOURCE, "B"))
        ]
    else:
        w, d, h, _ = HOUSING[k]
        frame = G.Xformable(get("/World/Bench")).ComputeLocalToWorldTransform(0)
        require(
            np.allclose(np.linalg.svd(np.array(frame)[:3, :3], compute_uv=False), 1),
            "scaled fixture",
        )
        pockets = [
            (
                "/World/Bench/",
                frame,
                w,
                d,
                4,
                h,
                ["/World/Bench/" + p[0] for p in PARTS[k]],
            )
        ]
    reports = []
    for prefix, frame, w, d, z0, h, objects in pockets:

        def solid(name, lo, hi, prefix=prefix, frame=frame):
            p = get(prefix + name)
            require(p and p.IsA(G.Cube), "non-box wall")
            low, high = bounds(p, frame)
            while p and not p.IsPseudoRoot():
                require(not p.HasAPI(P.RigidBodyAPI), "movable shield")
                p = p.GetParent()
            require(
                np.all(low <= np.array(lo) + EPS)
                and np.all(high >= np.array(hi) - EPS),
                "gap " + name,
            )

        x, y = w / 2, d / 2
        solid("Floor" if k == "H1" else "Base", [-x, -y, z0 - 1], [x, y, z0])
        for sign, suffix in ((-1, "Minus"), (1, "Plus")):
            a, b = sorted((sign * x, sign * (x + 1)))
            solid(
                ("L" if sign < 0 else "R") if k == "H1" else "Sleeve/X" + suffix,
                [a, -y, z0],
                [b, y, h],
            )
            a, b = sorted((sign * y, sign * (y + 1)))
            if k == "H1":
                face = "Front" if sign < 0 else "Rear"
                for side, l, r in (("L", -26, -13), ("R", 13, 26)):
                    solid(side + face, [l, a, z0], [r, b, h])
                for section, lo, hi in (
                    ("Bottom", z0, -6),
                    ("Window", -6, 6),
                    ("Top", 6, h),
                ):
                    solid(face + section, [-13, a, lo], [13, b, hi])
            else:
                solid("Sleeve/Y" + suffix, [-x, a, z0], [x, b, h])
        top = z0
        for path in objects:
            body = get(path)
            require(
                body
                and body.HasAPI(P.RigidBodyAPI)
                and not P.RigidBodyAPI(body).GetKinematicEnabledAttr().Get(),
                "no free body",
            )
            shapes = [p for p in Usd.PrimRange(body) if p.HasAPI(P.CollisionAPI)]
            require(bool(shapes), "empty body")
            for part in shapes:
                lo, hi = bounds(part, frame)
                require(
                    np.all(lo >= [-x, -y, z0 - EPS]) and np.all(hi[:2] <= [x, y]),
                    "body outside",
                )
                top = max(top, hi[2])
        depth = h - top
        for diameter, ball, radius, smallest in hands:
            connected = depth > diameter + 0.1 and min(w, d) < ball - 0.1
            individual = depth > radius + 0.1 and min(w, d) < smallest - 0.1
            require(connected or individual, "no finger exclusion certificate")
        reports.append((round(min(w, d), 2), round(depth, 2)))
    return reports


def run():
    for key in NAMES:
        s = Usd.Stage.Open(str(ROOT / (key + ".usda")))
        require(not s.GetCompositionErrors(), "composition")
        if key == "H1":
            print(
                "finger diameter, largest ball diameter, box radius, smallest ball diameter",
                np.round(metrics(s), 3),
            )
        print(key, certificate(s, key))
        s.SetEditTarget(s.GetSessionLayer())
        missing = (
            "/World/Exchange/Beam/FrontWindow"
            if key == "H1"
            else "/World/Bench/Sleeve/YMinus"
        )
        s.GetPrimAtPath(missing).SetActive(False)
        control = Usd.Stage.Open(str(ROOT / (key + "-open.usda")))
        require(not control.GetCompositionErrors(), "control composition")
        for negative in (s, control):
            try:
                certificate(negative, key)
            except ValueError:
                pass
            else:
                raise AssertionError("accepted missing wall or open control")
    print("Rigid geometry only. No physical admission.")


if __name__ == "__main__":
    run()
