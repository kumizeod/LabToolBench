"""Offline regression checks, no Kit required. Synthetic traces are never task results."""

from pathlib import Path
import json
import numpy as np
from pxr import Gf, Usd, UsdGeom
from labtool.motion import HZ, NAMES, HOME, plan
from labtool.records import evaluate, ARM, PADS, FINGERS, TOOL

ROOT = Path(__file__).resolve().parent


def transform(prim, index):
    r = prim.GetAttribute("physics:localRot" + index).Get()
    p = prim.GetAttribute("physics:localPos" + index).Get()
    xf = Gf.Matrix4d(1).SetRotate(Gf.Quatd(r))
    xf.SetTranslateOnly(Gf.Vec3d(p))
    return np.array(xf).T


def geometry():
    s = Usd.Stage.Open(str(ROOT / "D0.usda"))
    joints = [s.GetPrimAtPath(ARM + "Joints/" + name) for name in NAMES]
    low, high = [
        np.array([j.GetAttribute("physics:" + k + "Limit").Get() for j in joints])
        for k in ["lower", "upper"]
    ]
    low[:7] = np.deg2rad(low[:7])
    high[:7] = np.deg2rad(high[:7])
    commands = [c for i in range(30) for c in plan("demo", i)]
    q = np.array([c[1] for c in commands])
    assert (q >= low).all() and (q <= high).all()
    assert np.allclose(q[0], HOME)
    # Compute all TCP transforms from the independently authored USD frames.
    world = np.eye(4)
    for i, j in enumerate(joints[:7]):
        assert j.GetAttribute("physics:axis").Get() == "Z"
        m = np.tile(np.eye(4), (len(q), 1, 1))
        m[:, 0, 0] = m[:, 1, 1] = np.cos(q[:, i])
        m[:, 1, 0] = np.sin(q[:, i])
        m[:, 0, 1] = -m[:, 1, 0]
        world = world @ transform(j, "0") @ m @ np.linalg.inv(transform(j, "1"))
    fixed = s.GetPrimAtPath(ARM + "Joints/fr3_hand_joint")
    tcp = UsdGeom.Xformable(s.GetPrimAtPath(ARM + "fr3_hand/fr3_hand_tcp"))
    tip = (
        world
        @ transform(fixed, "0")
        @ np.linalg.inv(transform(fixed, "1"))
        @ np.array(tcp.GetLocalTransformation()).T
    )
    err = np.linalg.norm(tip[:, :3, 3] - np.array([c[2] for c in commands]), axis=1)
    assert err.max() < 1e-5, err.max()
    assert np.allclose(tip[:, :3, :3], np.diag([1, -1, -1]), atol=1e-5)
    print(f"{len(q)} planned poses, max FK error: {err.max()*1000:.6f} mm (no dynamics)")


def traces():
    rows = [
        dict(step=i, phase=p, requested=q, actual=q.copy()) for i, (p, q, _) in enumerate(plan("smoke"))
    ]
    assert evaluate("smoke", rows)["runtime_ok"]
    assert evaluate("smoke", rows)["task_success"] is None
    for r in rows:
        r["actual"] = HOME
    assert not evaluate("smoke", rows)["runtime_ok"]
    samples = []
    for i, (phase, q, _) in enumerate(plan("demo")):
        contacts = (
            [(TOOL, f) for f in FINGERS] if phase in ("lift", "carry", "align", "press", "hold") else []
        )
        if phase == "hold":
            contacts.extend((TOOL, b) for b in PADS)
        samples.append(
            dict(
                step=i,
                phase=phase,
                requested=q,
                actual=q,
                contacts=contacts,
                button_mm=[7, 7] if phase == "hold" else [0, 0],
                tool_xyz=[0.48, 0, 0.042],
            )
        )
    assert evaluate("demo", samples)["task_success"]
    samples[1]["contacts"].append((FINGERS[0], PADS[0]))
    assert not evaluate("demo", samples)["task_success"]
    samples[1]["contacts"].clear()
    samples[-1]["contacts"].pop()
    assert not evaluate("demo", samples)["task_success"]
    try:
        evaluate("demo", samples[:-1])
    except ValueError:
        pass
    else:
        raise AssertionError("truncated episode accepted")
    print("Synthetic smoke, contact, violation and incomplete-log checks passed.")


if __name__ == "__main__":
    traces()
    geometry()
