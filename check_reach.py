"""FR3 TCP pose feasibility at nominal probe sweeps. Not a motion planner."""

import numpy as np
from pxr import Usd
from pxr import UsdGeom as G

from labtool.ftir import ROOT
from labtool.hard import NAMES as TASKS
from labtool.motion import NAMES, downward
from labtool.probe_path import path
from test_runtime import transform


def solve(k, stage, targets, gap):
    get = stage.GetPrimAtPath
    arm = "/World/FR3/"
    joints = [get(arm + "Joints/" + name) for name in NAMES]
    fixed = get(arm + "Joints/fr3_hand_joint")
    tcp = G.Xformable(get(arm + "fr3_hand/fr3_hand_tcp"))

    def limits(key):
        vals = np.array(
            [j.GetAttribute("physics:" + key + "Limit").Get() for j in joints]
        )
        vals[:7] = np.radians(vals[:7])
        return vals

    targets = np.array(targets)
    gaps = np.broadcast_to(gap, len(targets))
    q = np.array([downward(*(row[:3] * 0.001), g) for row, g in zip(targets, gaps)])
    q[:, 6] -= np.radians(targets[:, 3])
    assert (q >= limits("lower")).all() and (q <= limits("upper")).all(), k
    fk = np.eye(4)

    def rot(theta):
        r = np.tile(np.eye(4), (len(theta), 1, 1))
        r[:, 0, 0] = r[:, 1, 1] = np.cos(theta)
        r[:, 1, 0] = np.sin(theta)
        r[:, 0, 1] = -np.sin(theta)
        return r

    for i, j in enumerate(joints[:7]):
        fk = fk @ transform(j, "0") @ rot(q[:, i]) @ np.linalg.inv(transform(j, "1"))
    hand = fk @ transform(fixed, "0") @ np.linalg.inv(transform(fixed, "1"))
    actual = hand @ np.array(tcp.GetLocalTransformation()).T
    err = np.linalg.norm(actual[:, :3, 3] * 1000 - targets[:, :3], axis=1)
    assert err.max() < 0.001
    expected = rot(np.radians(targets[:, 3]))[:, :3, :3] @ np.diag([1, -1, -1])
    assert np.allclose(actual[:, :3, :3], expected, atol=1e-5)
    return q, hand, err


def check(k):
    stage = Usd.Stage.Open(str(ROOT / "probes" / (k + ".usda")))
    get = stage.GetPrimAtPath
    arm = "/World/FR3/"

    def world(p):
        return np.array(
            G.Xformable(get("/World/" + p)).ComputeLocalToWorldTransform(0)
        ).T

    base = np.eye(4) if k == "H1" else world("Bench")
    across_x = k in ("H1", "H2", "H5")
    gap = 0.01202 if across_x else 0.01002
    yaw = -90 if across_x else 0
    pick = world("Reference/Grip")[:3, 3] * 1000
    # Sample pickup, lift, and the component sweeps. No transfer path is implied.
    targets = [[*pick, yaw], [*(pick + [0, 0, 160]), yaw]]
    prev = None
    for _, pt in path(k):
        center = base @ np.array(
            [pt[0] * 0.001, pt[1] * 0.001, (pt[2] + 129) * 0.001, 1]
        )
        end = np.array([*(center[:3] * 1000), yaw + (pt[3] if len(pt) > 3 else 0)])
        if prev is not None:
            targets.extend(np.linspace(prev, end, 41)[1:])
        else:
            targets.append(end)
        prev = end
    q, hand, err = solve(k, stage, targets, gap)
    # Conservative palm-to-device bounds at the sampled poses.
    c = G.BBoxCache(0, ["default", "guide", "render", "proxy"], False, True)
    stand = c.ComputeWorldBound(get("/World/Stand")).ComputeAlignedRange()
    palm = c.ComputeRelativeBound(
        get(arm + "fr3_hand/collision_0"), get(arm + "fr3_hand")
    ).ComputeAlignedRange()
    pts = np.array([list(palm.GetCorner(i)) + [1] for i in range(8)])
    xyz = (hand @ pts.T)[:, :3, :]
    gap = np.maximum(
        xyz.min(axis=2) - np.array(stand.GetMax()),
        np.array(stand.GetMin()) - xyz.max(axis=2),
    ).max(axis=1)
    print(
        k,
        len(q),
        "samples, max FK error (mm)",
        round(float(err.max()), 6),
        "min palm/device AABB separation (mm)",
        round(float(gap.min() * 1000), 2),
    )
    assert gap.min() > 0


if __name__ == "__main__":
    for k in TASKS:
        check(k)
