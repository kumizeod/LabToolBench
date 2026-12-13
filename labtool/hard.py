"""Five unranked, dry-mechanics research fixtures. UI and scorer use mm / degrees."""

import math

NAMES = {
    "H1": ("lab_jasco_ftir4700", "FTIR reference exchange", "透射样片换装"),
    "H2": ("lab_hach_dr6000", "UV-Vis | Slit alignment", "光谱狭缝宽度与中心调节"),
    "H3": ("lab_jasco_fp8350", "Fluorescence | Polarizer", "检偏器定向"),
    "H4": ("lab_compound_microscope", "Microscope | Field stop", "显微照明光阑对中"),
    "H5": ("lab_gamry_ref620", "Electrochemistry | Disk", "可换电极圆片退装"),
}
IDS = tuple(k + s for k in NAMES for s in ("", "-open"))
# Housing interior width, depth across, ceiling, world origin. The H5 work axis
# points towards the user (-Y), all other fixtures are open along +Z.
HOUSING = {
    "H2": (40, 3.2, 45, (450, -340, 0)),
    "H3": (13, 13, 84, (200, -305, 0)),
    "H4": (14, 14, 84, (435, -240, 0)),
    "H5": (6, 6, 101, (435, -125, 48)),
}
# Body name, rest origin, axis, min, max, illustrated setpoint.
PARTS = {
    "H2": (
        ("Left", (-10, 0, 12), "X", 0, 6, 5),
        ("Right", (10, 0, 12), "X", -6, 0, -3),
    ),
    "H3": (("Analyzer", (0, 0, 9), "Z", 0, 90, 60),),
    "H4": (
        ("Carriage", (-1.8, 0, 7), "X", 0, 3.6, 1.8),
        ("Stop", (-1.8, 1.5, 11), "Y", -3, 0, -1.5),
    ),
    "H5": (("Disk", (0, 0, 30), "Z", -12, 0, -10),),
}
INFO = {
    "H2": (
        "Center and resize the two-blade slit.",
        "2.0 mm gap centered at +1.0 mm",
        "No contact with the optical edges",
    ),
    "H3": (
        "Orient the analyzer against a fixed polarizer.",
        "Ideal transmitted fraction 0.25",
        "No contact with the optical face",
    ),
    "H4": (
        "Center the aperture on the calibration field.",
        "Four field corners inside the stop",
        "Keep the reference field fixed",
    ),
    "H5": (
        "Transfer the disk into its captive receiver.",
        "Face flush with the receiver datum",
        "Contact the outer rim only",
    ),
}


def outcome(task, q):
    if task == "H2":
        l, r = -5 + q[0], 5 + q[1]
        return abs((l + r) / 2 - 1) <= 0.15 and abs(r - l - 2) <= 0.15
    if task == "H3":
        return abs(math.cos(math.radians(q[0])) ** 2 - 0.25) <= 0.015
    if task == "H4":
        # A 3.6 mm square reference field through a 4 mm square field diaphragm.
        x, y = q[0] - 1.8, q[1] + 1.5
        return all(
            abs(u - x) <= 2 and abs(v - y) <= 2
            for u in (-1.8, 1.8)
            for v in (-1.8, 1.8)
        )
    if task == "H5":
        return abs(30 + q[0] + 2 - 22) <= 0.15
    raise ValueError(task)


def evaluate(task, frames, hz, mode):
    """Consume a trusted recorder's joint states and contact observations only."""
    parts = PARTS[task]
    if type(hz) != int or hz < 1 or mode not in ("bare", "library", "expert", "design"):
        return None
    if not frames or len(frames) > 60 * hz:
        return False
    touched = set()
    held = quiet = 0
    previous = None
    failed = False
    for i, f in enumerate(frames):
        if f.get("source") != "physics" or f.get("step") != i:
            return None
        if any(
            type(f.get(k)) != bool
            for k in ("invalid", "withdrawn", "protected_contact", "base_fixed")
        ):
            return None
        q = f.get("q")
        if (
            not isinstance(q, list)
            or len(q) != len(parts)
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in q)
        ):
            return None
        if i == 0 and any(abs(v) > 0.05 for v in q):
            return None
        failed |= f["invalid"] or f["protected_contact"] or not f["base_fixed"]
        if mode != "bare":
            if mode == "design" and f.get("new_valid_design") is not True:
                failed = True
            lift = f.get("lift_mm")
            if (
                type(lift) not in (float, int)
                or not math.isfinite(lift)
                or type(f.get("bilateral")) != bool
            ):
                return None
            # Validate pickup once per continuous grasp. The work surface
            # can be lower than the pickup rack.
            if not f["bilateral"]:
                held = 0
            elif held < math.ceil(0.2 * hz):
                held = held + 1 if lift >= 20 else 0
        for k in ("hand", "tool"):
            if not isinstance(f.get(k), list) or any(
                type(j) != int or not 0 <= j < len(parts) for j in f[k]
            ):
                return None
        if mode == "bare":
            failed |= bool(f["tool"])
            touched.update(f["hand"])
        else:
            failed |= bool(f["hand"]) or (
                bool(f["tool"]) and held < math.ceil(0.2 * hz)
            )
            if held >= math.ceil(0.2 * hz):
                touched.update(f["tool"])
        if task == "H4" and 1 in touched:
            # The Y stage transmits lateral force to its parent carriage.
            touched.add(0)
        if task == "H5":
            if f["hand"] or f["tool"]:
                radii = f.get("contact_radii_mm")
                if (
                    not isinstance(radii, list)
                    or not radii
                    or any(
                        type(r) not in (int, float) or not math.isfinite(r)
                        for r in radii
                    )
                ):
                    return None
                failed |= not all(1.7 <= r <= 2.5 for r in radii)
            if type(f.get("receiver_engaged")) != bool:
                return None
        for j, (_, _, _, lo, hi, _) in enumerate(parts):
            failed |= not (lo - 0.05 <= q[j] <= hi + 0.05)
            failed |= abs(q[j]) > 0.1 and j not in touched
        stationary = previous is not None and max(
            abs(a - b) * hz for a, b in zip(q, previous)
        ) < (0.5 if task == "H3" else 0.2)
        previous = q
        good = (
            len(touched) == len(parts)
            and not f["hand"]
            and not f["tool"]
            and stationary
            and f["withdrawn"]
            and outcome(task, q)
            and (task != "H5" or f["receiver_engaged"])
        )
        quiet = quiet + 1 if good else 0
    return not failed and quiet >= 2 * hz
