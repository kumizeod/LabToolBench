"""Pure-Python diagnostics. Inputs are recorded by the simulator process."""

import json
from pathlib import Path
from math import isfinite
from score import score
from .motion import HZ, HOME, plan

ARM = "/World/FR3/"
TOOL = "/World/Tool"
PADS = [f"/World/Button{i}" for i in range(2)]
FINGERS = [ARM + "fr3_leftfinger", ARM + "fr3_rightfinger"]


def frame(i, row):
    pairs = {tuple(sorted(p)) for p in row["contacts"]}

    def touches(a, b):
        return tuple(sorted((a, b))) in pairs

    fingers = all(touches(TOOL, x) for x in FINGERS)
    buttons = [touches(TOOL, x) for x in PADS]
    left, right = row["button_mm"]
    lift = row["tool_xyz"][2] * 1000 - 0.5
    bad = any((a.startswith(ARM) and b in PADS) or (b.startswith(ARM) and a in PADS) for a, b in pairs)
    bad |= any(
        (a == TOOL and b.startswith(("/World/Wall", "/World/Side")))
        or (b == TOOL and a.startswith(("/World/Wall", "/World/Side")))
        for a, b in pairs
    )
    return dict(
        step=i,
        invalid=bad or lift < -3 or max(left, right) > 9,
        bilateral=fingers,
        lift_mm=lift,
        left_mm=left,
        right_mm=right,
        both_contacts=all(buttons),
        tool_target_contact=any(buttons),
    )


def evaluate(kind, rows, seed=0):
    expected = list(plan(kind, seed))
    if len(rows) != len(expected):
        raise ValueError(f"incomplete trace: {len(rows)}/{len(expected)}")
    for i, (r, (phase, target, _)) in enumerate(zip(rows, expected)):
        if (
            r["step"] != i
            or r["phase"] != phase
            or len(r["requested"]) != len(target)
            or not all(isfinite(a) and abs(a - b) < 1e-10 for a, b in zip(r["requested"], target))
        ):
            raise ValueError(f"step or command mismatch at {i}")
        nums = r["actual"][:]
        if kind == "demo":
            if len(r["button_mm"]) != 2 or len(r["tool_xyz"]) != 3:
                raise ValueError("missing physics state")
            nums += r["button_mm"] + r["tool_xyz"]
        if len(r["actual"]) != 9 or not all(isfinite(v) for v in nums):
            raise ValueError("bad state")
    final = rows[-1]["actual"]
    checks = {
        "motion_observed": max(abs(r["actual"][0] - rows[0]["actual"][0]) for r in rows) > 0.035,
        "both_fingers_moved": all(
            max(abs(r["actual"][k] - rows[0]["actual"][k]) for r in rows) > 0.004 for k in (7, 8)
        ),
    }
    if kind == "smoke":
        checks["returned_home"] = all(
            abs(a - b) < (0.05 if k < 7 else 0.003) for k, (a, b) in enumerate(zip(final, HOME))
        )
        checks["tracked_probe"] = abs(rows[round(1.5 * HZ) - 1]["actual"][0] - 0.069813) < 0.025
        return dict(runtime_ok=all(checks.values()), checks=checks, task_success=None)
    frames = [frame(i, r) for i, r in enumerate(rows)]
    checks.update(
        bilateral=any(f["bilateral"] for f in frames),
        lifted=any(f["bilateral"] and f["lift_mm"] >= 20 for f in frames),
        simultaneous=any(f["both_contacts"] for f in frames),
        no_violation=not any(f["invalid"] for f in frames),
    )
    return dict(
        runtime_ok=checks["motion_observed"] and checks["both_fingers_moved"],
        checks=checks,
        task_success=all(checks.values()) and score("D0", frames, HZ, "expert"),
    )


def replay(folder):
    folder = Path(folder)
    meta = json.loads((folder / "run.json").read_text())
    if meta["hz"] != HZ or meta["format"] != 1:
        raise ValueError("unsupported timing or trace format")
    rows = [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines()]
    return evaluate(meta["kind"], rows, meta["seed"])
