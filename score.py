"""Offline example. Inputs MUST come from a trusted simulator-side recorder."""

from pathlib import Path
from labtool.operations import GOALS, EXTRA
import sys, json, math

TASKS = json.loads(Path(__file__).with_name("tasks.json").read_text())


def score_motion(task, frames, hz=120, mode="design"):
    kind = TASKS[task][2]
    assert mode in ("design", "library", "bare", "expert")
    if not frames or len(frames) > 60 * hz:
        return False

    def num(row, k):
        v = row[k]
        if type(v) not in (int, float) or not math.isfinite(v):
            raise ValueError(k)
        return v

    def flag(row, k):
        if type(row[k]) is not bool:
            raise ValueError(k)
        return row[k]

    held = settled = 0
    picked = used = changed = False
    tool = mode != "bare"
    for i, f in enumerate(frames):
        if num(f, "step") != i or flag(f, "invalid"):
            return False
        if tool:
            if mode == "design" and not flag(f, "new_valid_design"):
                return False
            grip = flag(f, "bilateral") and num(f, "lift_mm") >= 20
            held = held + 1 if grip else 0
            picked |= held >= math.ceil(0.2 * hz)
            contact = picked and grip and flag(f, "tool_target_contact")
        else:
            contact = flag(f, "hand_target_contact")
        if kind in ("triple_press", "dual_slide"):
            triple = kind == "triple_press"
            keys = ["left", "center", "right"] if triple else ["left", "right"]
            strokes = [num(f, k + "_mm") for k in keys]
            lo, hi = (6, 8.25) if triple else (12, 14.25)
            if max(strokes) > hi or min(strokes) < -0.25:
                return False
            if i == 0 and max(strokes) > 0.5:
                return False
            ok = contact and min(strokes) >= lo and all(flag(f, k + "_contact") for k in keys)
            if not triple:
                ok = ok and max(strokes) - min(strokes) <= 1
        elif kind == "press":
            ok = (
                contact
                and min(num(f, "left_mm"), num(f, "right_mm")) >= 6
                and flag(f, "both_contacts")
            )
        else:
            used |= contact and flag(f, "target_progress")
            changed |= used and flag(f, "passed_milestone")
            if kind == "rotate":
                goal = abs(num(f, "angle_error_deg")) <= 3
            elif kind == "place":
                goal = flag(f, "inside_tray") and flag(f, "supported")
            else:
                goal = num(f, "travel_ratio") >= 0.8
            ok = changed and goal and flag(f, "stable") and flag(f, "withdrawn")
        settled = settled + 1 if ok else 0
    return settled >= math.ceil(
        hz * (0.5 if kind in ("press", "triple_press", "dual_slide") else 2)
    )


def operation_result(task, frames, hz=120, mode="design"):
    """Only trusted, instrument-side observations may populate observation.

    None = not assessable, False = observed failure. No guide is a recorder.
    """
    from labtool.hard import IDS, INFO
    key=task.split("-")[0]
    if task in IDS and key in INFO:
        from labtool.hard import evaluate
        return evaluate(key, frames, hz, mode)
    if task in ("H1", "H1-open"):
        from labtool.exchange_score import evaluate
        return evaluate(frames, hz, mode, 8 if task.endswith("-open") else 108)
    if task not in GOALS:
        return score_motion(task, frames, hz, mode)
    if not frames or hz <= 0 or not math.isfinite(hz) or len(frames) > hz * 60:
        return False
    if task in EXTRA:
        # Access/cover previews are not functional instrument trials.
        return None
    if mode not in ("bare", "expert", "design", "library"):
        raise ValueError("unknown evaluation mode")
    _, event, outcome, guard = GOALS[task]
    seen_contact = observed_event = False
    held = stable = 0
    for i, f in enumerate(frames):
        if f.get("invalid") is True or f.get("step") != i:
            return False
        obs = f.get("observation")
        if not isinstance(obs, dict) or f.get("source") != "instrument_observer":
            return None
        if any(type(obs.get(k)) is not bool for k in ("ready_at_start", event, outcome, guard)):
            return None
        if not obs[guard] or (i == 0 and (not obs["ready_at_start"] or obs[event] or obs[outcome])):
            return False
        if f.get("invalid") is not False:
            return None
        if mode == "bare":
            contact = f.get("hand_target_contact") is True
        else:
            if mode == "design" and f.get("new_valid_design") is not True:
                return False
            lift = f.get("lift_mm")
            grip = (f.get("bilateral") is True and type(lift) in (float,int)
                    and math.isfinite(lift) and lift >= 20)
            held = held+1 if grip else 0
            contact = held >= math.ceil(.2*hz) and f.get("tool_target_contact") is True
        seen_contact |= contact
        if obs[event] and not seen_contact:
            return False
        observed_event |= obs[event] and contact
        if obs[outcome] and not observed_event:
            return False
        released = f.get("released") is True and f.get("withdrawn") is True
        quiet = (f.get("stable") is True and f.get("hand_target_contact") is False
                 and (mode == "bare" or f.get("tool_target_contact") is False))
        good = observed_event and obs[outcome] and released and quiet
        stable = stable+1 if good else 0
    return stable >= math.ceil(2*hz)


def score(task, frames, hz=120, mode="design"):
    # Fail closed in legacy boolean callers. CLI preserves the unverified state.
    return operation_result(task, frames, hz, mode) is True


if __name__ == "__main__":
    d = json.load(open(sys.argv[1]))
    result = operation_result(d["task"], d["frames"], d["hz"], d["mode"])
    print(json.dumps({"success": result, "assessable": result is not None}))
