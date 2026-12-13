from score import score, score_motion, TASKS
import json
from pathlib import Path

A = json.loads(Path(__file__).with_name("audit.json").read_text())
for k, (asset, target, *_) in TASKS.items():
    if k != "D0":
        for name in target.split(" + "):
            assert "/Root/" + name in A[asset]["bodies"]


def frames():
    return [
        dict(
            step=i,
            invalid=False,
            new_valid_design=True,
            bilateral=True,
            lift_mm=25,
            tool_target_contact=i >= 30,
            left_mm=7,
            right_mm=7,
            both_contacts=True,
        )
        for i in range(100)
    ]


assert score("D0", frames())
for key, val in [
    ("invalid", True),
    ("new_valid_design", False),
    ("bilateral", False),
    ("left_mm", 0),
    ("both_contacts", False),
    ("tool_target_contact", False),
]:
    r = frames()
    for a in r:
        a[key] = val
    assert not score("D0", r)
r = [
    dict(
        step=i,
        invalid=False,
        hand_target_contact=i < 5,
        target_progress=True,
        passed_milestone=True,
        stable=True,
        withdrawn=i >= 5,
        angle_error_deg=2,
        inside_tray=True,
        supported=True,
        travel_ratio=0.9,
    )
    for i in range(250)
]
for t in ("T7", "T1", "T2", "T8"):
    assert score_motion(t, r, mode="bare")
    if t in ("T1", "T2"):
        assert not score(t, r, mode="bare")
    assert not score(t, r[:130], mode="bare")
assert score("T9", frames())
for key, value in [("left_mm", 5), ("right_mm", 5), ("both_contacts", False)]:
    assert not score("T9", [dict(f, **{key: value}) for f in frames()])
assert not score("T7", [dict(f, travel_ratio=0.79) for f in r], mode="bare")
assert not score("T8", [dict(f, angle_error_deg=4) for f in r], mode="bare")
# Simultaneous contact and stroke must both hold over the final half second.
for task, travel in [("T10", 7), ("T11", 13)]:
    rows = []
    for f in frames():
        moving = f["step"] >= 30
        for side in ("left", "center", "right"):
            f[side + "_mm"] = travel if moving else 0
            f[side + "_contact"] = moving
        rows.append(f)
    assert score(task, rows)
    assert not score(task, rows[:89])
    for key, val in [("left_contact", False), ("right_mm", travel - 2), ("right_mm", 20)] + (
        [("center_contact", False), ("center_mm", 4)] if task == "T10" else [("right_mm", 14.2)]
    ):
        assert not score(
            task, [dict(f, **{key: val}) if i >= 30 else f for i, f in enumerate(rows)]
        )
    assert not score(
        task,
        [dict(f, left_contact=i % 2 == 0, right_contact=i % 2 == 1) for i, f in enumerate(rows)],
    )
    assert not score(task, [dict(rows[0], left_mm=travel), *rows[1:]])
from admission import check_manifest

check_manifest()
print("Asset targets and synthetic scoring checks passed.")
