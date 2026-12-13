"""Fail closed for new candidates. Geometric screening is not physical admission."""

from pathlib import Path
import json
from itertools import product
from selection import ARCHIVED, DEVELOPMENT, SYNTHETIC, INSPECTION, STAND_XY

ROOT = Path(__file__).resolve().parent
LEGACY = set(
    "compound_microscope cryo_box dry_block_heater gel_electrophoresis hotplate_stirrer microcentrifuge ph_meter snapcap_tubes_rack tip_box ultrasonic_bath".split()
)
# Each new ID requires a geometry verifier. Do not add new names to LEGACY.
SCREENED = {
    "T7": "lab_uv_vis_fixture",
    "T8": "lab_polarimeter_fixture",
    "T9": "lab_optical_comparator_fixture",
    "T10": "lab_fluorometer_fixture",
    "T11": "lab_monochromator_fixture",
}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def check_manifest():
    catalog = read("catalog.json")
    audit = read("audit.json")
    tasks = read("tasks.json")
    added = set(INSPECTION.values())
    require(set(STAND_XY) == added and len(added) == 6, "inspection layout mismatch")
    require(
        {e["source_id"]: e["id"] for e in catalog if e["src"] == "ChemLab"} == INSPECTION,
        "unreviewed ChemLab asset",
    )
    require(not added.intersection(v[0] for v in tasks.values()), "inspection scenes cannot score")
    expected = {"lab_" + name for name in LEGACY} | set(SCREENED.values()) | added
    require(
        len(catalog) == len(expected) and {e["id"] for e in catalog} == set(audit) == expected,
        "unscreened or missing asset",
    )
    require(
        {p.stem for p in (ROOT / "packages").glob("*.zip")} == LEGACY | {k[4:] for k in added},
        "unexpected bundle",
    )
    require({p.stem for p in ROOT.glob("lab_*.usda")} == expected, "unexpected scene")
    require(
        {p.stem for p in (ROOT / "fixtures").glob("*.usda")} == set(SCREENED.values()),
        "unexpected fixture",
    )
    for e in catalog:
        require(audit[e["id"]]["root"] == e["path"], "audit mismatch")
    require(
        set(tasks) == {"D0", *(f"T{i}" for i in range(1, 7)), *SCREENED},
        "unreviewed task",
    )
    for i, name in enumerate(
        (
            "dry_block_heater",
            "compound_microscope",
            "hotplate_stirrer",
            "microcentrifuge",
            "ph_meter",
            "ultrasonic_bath",
        ),
        1,
    ):
        require(tasks[f"T{i}"][0] == "lab_" + name, "unreviewed substitution")
    for t, name in SCREENED.items():
        require(tasks[t][0] == name, "task mismatch")
    require(set(SYNTHETIC) == set(SCREENED), "unclassified synthetic task")
    require(DEVELOPMENT == ("D0",) and set(ARCHIVED) == set(tasks) - set(SYNTHETIC) - {"D0"}, "incorrect development split")
    plan = read("dev.json")
    expected_runs = {
        (t, i, m)
        for t in DEVELOPMENT
        for i in range(30)
        for m in ("bare", "library", "expert", "design")
    }
    require(
        len(plan) == len(expected_runs)
        and {(r["task"], r["seed"], r["mode"]) for r in plan} == expected_runs,
        "regenerate dev.json",
    )


def measure_hand(s):
    import numpy as np
    from pxr import UsdGeom as G, UsdPhysics as P

    sizes = []
    radius = 0
    for side in ("left", "right"):
        link = s.GetPrimAtPath("/World/FR3/fr3_" + side + "finger")
        boxes = [p for p in link.GetChildren() if p.HasAPI(P.CollisionAPI)]
        require(
            len(boxes) == 4
            and all(
                p.IsA(G.Cube) and P.CollisionAPI(p).GetCollisionEnabledAttr().Get() for p in boxes
            ),
            "unexpected hand geometry",
        )
        pad = link.GetChild("collision_3")
        transform = G.Xformable(pad).GetLocalTransformation()
        center = np.array(transform.ExtractTranslation())
        sizes.append(
            min(np.linalg.svd(np.array(transform)[:3, :3], compute_uv=False))
            * G.Cube(pad).GetSizeAttr().Get()
            * 1000
        )
        for p in boxes:
            xf = G.Xformable(p).GetLocalTransformation()
            half = G.Cube(p).GetSizeAttr().Get() / 2
            for vertex in product((-half, half), repeat=3):
                radius = max(
                    radius,
                    np.linalg.norm(np.array(xf.Transform(vertex)) - center) * 1000,
                )
    return min(sizes), radius


def screen(s, t):
    import numpy as np
    from pxr import UsdGeom as G, UsdPhysics as P, Usd

    require(
        G.GetStageMetersPerUnit(s) == 1 and G.GetStageUpAxis(s) == "Z",
        "unexpected stage units or axis",
    )
    diameter, radius = measure_hand(s)
    device = s.GetPrimAtPath("/World/Stand/Device")
    base = device.GetChild("base")
    require(P.RigidBodyAPI(base).GetKinematicEnabledAttr().Get(), "unsecured housing")
    cache = G.BBoxCache(Usd.TimeCode.Default(), ["default", "proxy"])

    def bounds(p):
        b = cache.ComputeRelativeBound(p, device).ComputeAlignedBox()
        return np.array([b.GetMin(), b.GetMax()]) * 1000

    def wall(name):
        p = base.GetChild(name)
        require(p and p.IsActive(), "inactive wall")
        require(
            p
            and p.IsA(G.Cube)
            and p.HasAPI(P.CollisionAPI)
            and P.CollisionAPI(p).GetCollisionEnabledAttr().Get(),
            f"invalid wall {name}",
        )
        xf = G.Xformable(p).GetLocalTransformation()
        require(
            np.allclose(np.array(xf)[:3, :3], np.diag(np.diag(np.array(xf)[:3, :3]))),
            "rotated wall",
        )
        return bounds(p)

    bottom, front, rear = map(wall, ["Bottom", "Front", "Rear"])
    z0 = bottom[1, 2]
    top = front[1, 2]

    def same(x, y):
        return np.allclose(x, y, rtol=0, atol=0.001)

    targets = read("tasks.json")[t][1].split(" + ")
    webs = [wall("Web" + str(i)) for i in range(len(targets) + 1)]
    for w in (front, rear, *webs):
        require(
            same(w[:, 2], [z0, top]) and np.all(w[1] - w[0] > 1),
            "wall height or thickness",
        )
    for w in (front, rear):
        require(same(w[:, 0], bottom[:, 0]), "side access")
    for w in webs:
        require(same(w[:, 1], [front[1, 1], rear[0, 1]]), "gap in enclosure")
    require(
        same([webs[0][0, 0], webs[-1][1, 0]], bottom[:, 0])
        and same([front[0, 1], rear[1, 1]], bottom[:, 1]),
        "open perimeter",
    )
    results = []
    ports = []
    for i, name in enumerate(targets):
        aperture = np.array([[webs[i][1, 0], front[1, 1]], [webs[i + 1][0, 0], rear[0, 1]]])
        width = aperture[1] - aperture[0]
        require(min(width) > 0 and min(width) + 1 < diameter, "finger may fit")
        target = device.GetChild(name)
        require(
            target.HasAPI(P.RigidBodyAPI)
            and not P.RigidBodyAPI(target).GetKinematicEnabledAttr().Get(),
            "target not dynamic",
        )
        parts = list(target.GetChildren())
        require(
            parts
            and all(
                p.HasAPI(P.CollisionAPI) and P.CollisionAPI(p).GetCollisionEnabledAttr().Get()
                for p in parts
            ),
            "missing target collider",
        )
        b = bounds(target)
        ports.append((aperture, b.copy()))
        depth = top - b[1, 2]
        require(depth > radius + 1, "target too shallow")
        j = device.GetChild(name + "_joint")
        require(
            P.Joint(j).GetBody0Rel().GetTargets() == [base.GetPath()]
            and P.Joint(j).GetBody1Rel().GetTargets() == [target.GetPath()],
            "joint binding",
        )
        joint = P.RevoluteJoint(j) if t == "T8" else P.PrismaticJoint(j)
        require(
            joint and joint.GetAxisAttr().Get() == ("X" if t in ("T7", "T11") else "Z"),
            "incorrect axis",
        )
        limits = [joint.GetLowerLimitAttr().Get(), joint.GetUpperLimitAttr().Get()]
        require(
            same(
                limits,
                {
                    "T7": [0, 0.032],
                    "T8": [0, 60],
                    "T9": [-0.008, 0],
                    "T10": [-0.008, 0],
                    "T11": [0, 0.014],
                }[t],
            ),
            "stroke mismatch",
        )
        # Swept envelope over the entire joint range, including intermediate angles.
        if t == "T7":
            b[1, 0] += 32
            require(b[0, 0] - aperture[0, 0] > 6, "no room behind lug for a 5 mm probe")
        if t == "T8":
            center = np.array(joint.GetLocalPos0Attr().Get())[:2] * 1000
            disk = target.GetChild("Disk")
            require(same(bounds(disk)[:, :2].mean(axis=0), center), "eccentric disk")
            r = G.Cylinder(disk).GetRadiusAttr().Get() * 1000
            a, c = [bounds(target.GetChild("Jaw" + str(i))) for i in range(2)]
            require(c[0, 1] - a[1, 1] > 3, "no blade clearance")
            for jaw in (a, c):
                r = max(r, np.linalg.norm(np.max(abs(jaw[:, :2] - center), axis=0)))
            b[:, :2] = [center - r, center + r]
        if t in ("T9", "T10", "T11"):
            if t == "T11":
                b[1, 0] += 14
            else:
                b[0, 2] -= 8
            drive = P.DriveAPI(j, "linear")
            require(
                drive
                and drive.GetStiffnessAttr().Get() > 0
                and drive.GetTargetPositionAttr().Get() == 0,
                "no spring return",
            )
        require(
            b[0, 2] > z0 + 0.5
            and np.all(b[0, :2] > aperture[0] + 0.5)
            and np.all(b[1, :2] < aperture[1] - 0.5),
            "obstructed stroke",
        )
        results.append((round(float(min(width)), 2), round(float(depth), 2)))
    if t in ("T10", "T11"):
        # A single rigid tool must touch the two extreme targets at the same time.
        # Lower bound accounts for their full permitted stroke, independent of orientation.
        span = ports[-1][1][0, 0] - ports[0][1][1, 0] - (14 if t == "T11" else 0)
        require(span > 130, "insufficient contact separation")
        expected = [(-82, 56), (-14, 64), (76, 58)] if t == "T10" else [(-86, 64), (74, 64)]
        require(len(ports) == len(expected), "missing independent target")
        for (ap, b), (x, depth) in zip(ports, expected):
            require(
                same(b[:, :2].mean(axis=0), [x, -18]) and same(top - b[1, 2], depth),
                "changed interface",
            )
            # Geometric witness: 5 mm square tips, lowered from above. For the
            # slider the pushing tip touches the negative-X face, then translates.
            tip = np.array([x, -18.0]) if t == "T10" else np.array([x - 6.5, -18.0])
            travel = np.array([14, 0]) if t == "T11" else np.zeros(2)
            require(
                np.all(tip - 2.5 > ap[0] + 1) and np.all(tip + travel + 2.5 < ap[1] - 1),
                "reference shaft blocked",
            )
            if t == "T11":
                require(same(tip[0] + 2.5, b[0, 0]), "pusher mismatch")
        print(t, "minimum simultaneous contact separation (mm)", round(float(span), 2))
    return round(float(diameter), 2), round(float(radius), 2), results


if __name__ == "__main__":
    from pxr import Usd

    check_manifest()
    for t, name in SCREENED.items():
        stage = Usd.Stage.Open(str(ROOT / (name + ".usda")))
        print(
            t,
            "pad diameter, finger reach, ports (width, depth) in mm",
            screen(stage, t),
        )
    # Negative controls, confined to anonymous session layers.
    stage = Usd.Stage.Open(str(ROOT / (SCREENED["T9"] + ".usda")))
    for change in ("remove wall", "wider port", "raise pad"):
        with Usd.EditContext(stage, stage.GetSessionLayer()):
            d = stage.GetPrimAtPath("/World/Stand/Device")
            if change == "remove wall":
                d.GetChild("base").GetChild("Web1").SetActive(False)
            elif change == "wider port":
                for part in ("Front", "Rear", "Web0", "Web1", "Web2"):
                    wall = d.GetChild("base").GetChild(part)
                    size = wall.GetAttribute("xformOp:scale")
                    move = wall.GetAttribute("xformOp:translate")
                    w, h, z = size.Get()
                    x, y, c = move.Get()
                    if part.startswith("Web"):
                        w -= 0.010 if part == "Web1" else 0.005
                        h += 0.010
                        x += {"Web0": -0.0025, "Web1": 0, "Web2": 0.0025}[part]
                    else:
                        h -= 0.005
                        y += 0.0025 if part == "Rear" else -0.0025
                    size.Set((w, h, z))
                    move.Set((x, y, c))
            else:
                d.GetChild("left_stop").GetAttribute("xformOp:translate").Set((-0.059, -0.018, 0.1))
            try:
                screen(stage, "T9")
            except ValueError as e:
                print("Rejected", change, str(e))
            else:
                raise RuntimeError("accepted " + change)
        stage.GetSessionLayer().Clear()
    print("Static geometry only. No instrument admitted to ranking.")
