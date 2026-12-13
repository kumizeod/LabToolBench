"""Offline checks of USD geometry and scoring logic. No PhysX claims."""

from copy import deepcopy

from pxr import Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from admission import measure_hand
from labtool.exchange_score import beam_clear
from labtool.ftir import DURATION, ROOT, Exchange
from score import operation_result


def check(name):
    stage = Usd.Stage.Open(str(ROOT / name))
    assert not stage.GetCompositionErrors()
    get = stage.GetPrimAtPath
    diameter, _ = measure_hand(stage)
    root = "/World/Exchange/"
    b = get(root + "B")
    assert b.HasAPI(P.RigidBodyAPI) and not get(root + "A")
    cache = G.BBoxCache(0, ["default", "guide", "render", "proxy"], False, True)

    def box(p):
        return cache.ComputeWorldBound(p).ComputeAlignedRange()

    def overlap(x, y):
        return all(
            min(u, v) - max(w, z) > 1e-6
            for u, v, w, z in zip(x.GetMax(), y.GetMax(), x.GetMin(), y.GetMin())
        )

    if name == "H1-open.usda":
        exposed = box(b).GetMax()[2] - box(get(root + "Supply/L")).GetMax()[2]
        assert exposed > 0.030
        print("Control: %.1f mm of exposed frame" % (1000 * exposed))
    else:
        gap = (
            box(get(root + "Beam/RearTop")).GetMin()[1]
            - box(get(root + "Beam/FrontTop")).GetMax()[1]
        )
        assert 0 < 1000 * gap < diameter
        print(
            f"Pad minimum {diameter:.2f} mm, entrance {1000 * gap:.2f} mm. Straight pinch screen only."
        )
    fixed = [
        box(p)
        for p in stage.Traverse()
        if p.HasAPI(P.CollisionAPI)
        and (
            str(p.GetPath()).startswith("/World/Stand/")
            or (str(p.GetPath()).startswith(root) and p.GetParent() != b)
        )
    ]
    demo = Exchange(stage)
    rest = G.Xformable(get("/World/FR3/fr3_link7")).ComputeLocalToWorldTransform(0)
    rows = []
    hz = 30
    for i in range(int(DURATION * hz)):
        t = i / hz
        demo.update(t)
        assert (
            G.Xformable(get("/World/FR3/fr3_link7")).ComputeLocalToWorldTransform(0)
            == rest
        )
        cache.Clear()
        assert not any(overlap(box(b), y) for y in fixed)
        transform = G.Xformable(b).ComputeLocalToWorldTransform(0)
        pose = [
            list(transform.ExtractTranslation() * 1000),
            [list(r) for r in transform.ExtractRotationMatrix()],
        ]
        rows.append(
            dict(
                source="synthetic",
                step=i,
                B=pose,
                invalid=False,
                tool_contact_B=False,
                hand_contact_B=0.9 < t < 6.1,
                withdrawn=t >= 7,
                stable=t >= 7,
                B_supported_at_beam=t >= 6,
                film_contact=False,
            )
        )

    def verdict(r):
        return operation_result(name[:-5], r, hz, "bare")

    assert verdict(rows) is None
    # Exercise evaluator branches with mocked telemetry. Never export as a trial.
    for f in rows:
        f["source"] = "physics"
    assert verdict(rows) is True
    expert = [
        dict(
            f,
            tool_contact_B=f["hand_contact_B"],
            hand_contact_B=False,
            bilateral=True,
            lift_mm=30 if i < 20 else 0,
        )
        for i, f in enumerate(rows)
    ]
    assert operation_result(name[:-5], expert, hz, "expert")
    expert[40]["bilateral"] = False
    assert not operation_result(name[:-5], expert, hz, "expert")
    assert not verdict(rows[:-1])
    for field in ("B_supported_at_beam", "withdrawn", "stable", "film_contact"):
        assert not verdict(rows[:-1] + [dict(rows[-1], **{field: not rows[-1][field]})])
    assert not verdict([dict(f, hand_contact_B=False) for f in rows])
    assert not verdict(rows[:-1] + [dict(rows[-1], B=rows[0]["B"])])
    bad = deepcopy(rows[-1]["B"])
    bad[0][2] += 2
    assert not beam_clear(bad)
    print("H1 geometry and synthetic negatives passed. No measured trials.")


if __name__ == "__main__":
    check("H1.usda")
    check("H1-open.usda")
