"""Geometry, guide regression, and synthetic score contracts. No measured trials."""

from copy import deepcopy

import numpy as np
from pxr import Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from build_probes import geometry
from labtool.accessory import Motion
from labtool.framing import PATH, corners
from labtool.ftir import DURATION, ROOT, Exchange
from labtool.hard import HOUSING, IDS, PARTS, outcome
from score import operation_result


def probe(k):
    stage = Usd.Stage.Open(str(ROOT / "probes" / (k + ".usda")))
    assert not stage.GetCompositionErrors()
    tool = stage.GetPrimAtPath("/World/Reference")
    assert tool.HasAPI(P.RigidBodyAPI)
    bounds = G.BBoxCache(0, ["default", "guide", "render", "proxy"], False, True)

    def box(path):
        region = bounds.ComputeWorldBound(
            stage.GetPrimAtPath("/World/" + path)
        ).ComputeAlignedRange()
        return np.array(region.GetMin()), np.array(region.GetMax())

    for item in ["Reference", "Rest"] if k == "H1" else ["Reference", "Rest", "Bench"]:
        lo, hi = box(item)
        if item == "Reference":
            assert lo[2] > 0
            assert abs(box("Reference/Grip")[0][2] - box("Rest")[1][2]) < 1e-6
        else:
            assert abs(lo[2]) < 1e-6
        for other in ("Stand", "FR3"):
            low, high = box(other)
            assert (np.minimum(hi, high) - np.maximum(lo, low)).min() < 0

    solids = {}
    for name, center, size in geometry(k):
        p = tool.GetChild(name)
        assert p.HasAPI(P.CollisionAPI)
        assert np.allclose(
            np.array(p.GetAttribute("xformOp:translate").Get()) * 1000, center
        )
        assert np.allclose(np.array(p.GetAttribute("xformOp:scale").Get()) * 1000, size)
        solids[name] = (
            np.array(center) - np.array(size) / 2,
            np.array(center) + np.array(size) / 2,
        )
    # Connected rigid solids with a common handle, no overlaps by volume.
    reached = {"Grip"}
    for _ in solids:
        for a, (lo, hi) in solids.items():
            for b, (l, h) in solids.items():
                if a == b:
                    continue
                dist = np.minimum(hi, h) - np.maximum(lo, l)
                assert dist.min() < 1e-6
                if a in reached and dist.min() >= -1e-6 and (dist > 1e-6).sum() >= 2:
                    reached.add(b)
    assert reached == set(solids)
    # Conservative envelope test along the straight insertion and working stroke.
    # This checks fixture clearance only, not arm, force closure or tool pickup.
    width, span, top = (52, 10, 108) if k == "H1" else HOUSING[k][:3]
    low = {"H1": 27, "H2": 18.4, "H3": 11, "H4": 10, "H5": 22}[k]
    envelope = {
        "H1": [(0, 3.9), (0, 2)],
        "H2": [(-14, 0), (14, 0)],
        "H3": [(0, 0)],
        "H4": [(-1.8, 1.5), (0.2, -0.2)],
        "H5": [(0, 0)],
    }[k]
    for name, (lo, hi) in solids.items():
        if name == "Grip":
            assert lo[2] + low > top
            continue
        for xy in envelope:
            dims = np.maximum(abs(lo[:2] + xy), abs(hi[:2] + xy))
            if k == "H3":
                assert np.linalg.norm(dims) < min(width, span) / 2
            else:
                assert np.all(dims < np.array([width, span]) / 2)
        if k == "H5" and name.startswith("Pad"):
            assert np.linalg.norm(np.maximum(abs(lo[:2]), abs(hi[:2]))) < 2.5
            assert np.linalg.norm(np.maximum(0, np.maximum(lo[:2], -hi[:2]))) > 1.7
    if k == "H1":
        assert solids["Lip"][0][1] + 3.9 > 1 and solids["Lip"][0][1] + 2 < 1
        assert solids["Stem"][0][1] + 2 > 1
    print(k, "reference entry envelope OK")


def guide(task):
    key = task.split("-")[0]
    stage = Usd.Stage.Open(str(ROOT / (task + ".usda")))
    get = stage.GetPrimAtPath
    wrist = G.Xformable(get("/World/FR3/fr3_link7"))
    rest = wrist.ComputeLocalToWorldTransform(0)
    demo = Exchange(stage) if key == "H1" else Motion(stage, key)
    camera = G.Camera(get(PATH)).GetCamera(0).frustum
    camera.SetPerspective(camera.GetFOV(False), False, 16 / 9, 0.001, 20)
    proj = camera.ComputeViewMatrix() * camera.ComputeProjectionMatrix()
    for path in ("/World/Stand", "/World/Exchange" if key == "H1" else "/World/Bench"):
        for corner in corners(stage, path):
            x, y, z = proj.Transform(corner)
            assert max(abs(x), abs(y)) < 0.9 and abs(z) < 1, (task, path, x, y)
    cursor = G.Mesh(get("/World/Guide/Pointer/Arrow"))
    vertices = cursor.GetPointsAttr().Get()
    for i in range(int((DURATION if key == "H1" else 8) * 30)):
        demo.update(i / 30)
        assert wrist.ComputeLocalToWorldTransform(0) == rest
        world = cursor.ComputeLocalToWorldTransform(0)
        assert min(world.Transform(v)[2] for v in vertices) > 0, (
            task,
            i,
            "cursor through table",
        )
        matrix = world * proj
        for v in vertices:
            x, y, z = matrix.Transform(v)
            assert max(abs(x), abs(y)) < 1 and abs(z) < 1, (task, i, x, y, z)
    assert not stage.GetRootLayer().dirty
    if key == "H1":
        return
    q = []
    for name, origin, axis, lo, hi, _ in PARTS[key]:
        body = get("/World/Bench/" + name)
        joint = get("/World/Bench/Joint" + name)
        assert joint.GetRelationship("physics:body1").GetTargets() == [body.GetPath()]
        assert joint.GetAttribute("physics:axis").Get() == axis
        value = (
            body.GetAttribute("xformOp:rotateZ").Get()
            if key == "H3"
            else (
                body.GetAttribute("xformOp:translate").Get()["XYZ".index(axis)] * 1000
                - origin["XYZ".index(axis)]
            )
        )
        assert lo <= value <= hi
        q.append(value)
    assert outcome(key, q)
    print(task, "camera and outcome OK")


def score_tests(task):
    key = task.split("-")[0]
    parts = PARTS[key]

    def result(rows):
        return operation_result(task, rows, 30, "expert")

    rows = []
    for i in range(151):
        contacts = (
            ([1] if key == "H4" else list(range(len(parts)))) if 15 <= i <= 75 else []
        )
        rows.append(
            {
                "source": "physics",
                "step": i,
                "invalid": False,
                "base_fixed": True,
                "hand": [],
                "tool": contacts,
                "lift_mm": 45 if i < 10 else 0,
                "bilateral": True,
                "protected_contact": False,
                "withdrawn": i >= 90,
                "q": [p[-1] * min(1, max(0, (i - 16) / 58)) for p in parts],
                "contact_radii_mm": [2.1],
                "receiver_engaged": i >= 76,
            }
        )
    assert result(rows) is True
    assert result(rows[:149]) is False
    assert result([dict(f, lift_mm=0) for f in rows]) is False
    assert result([dict(f, bilateral=f["step"] != 12) for f in rows]) is False
    for field, value in (
        ("protected_contact", True),
        ("base_fixed", False),
        ("hand", [0]),
    ):
        bad = deepcopy(rows)
        bad[20][field] = value
        assert result(bad) is False
    assert result([dict(f, tool=[]) for f in rows]) is False
    assert result([dict(f, source="guide") for f in rows]) is None
    assert result(rows[:-1] + [dict(rows[-1], q=[0.0] * len(parts))]) is False
    if key == "H5":
        assert result([dict(f, contact_radii_mm=[0.1]) for f in rows]) is False
        assert result([dict(f, receiver_engaged=False) for f in rows]) is False


if __name__ == "__main__":
    for task in IDS:
        if "-" not in task:
            probe(task)
        guide(task)
        if not task.startswith("H1"):
            score_tests(task)
    print("Offline guide and synthetic scoring checks passed")
