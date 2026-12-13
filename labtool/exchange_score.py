"""H1 offline observer. Geometry is computed from recorded poses, never guide phases."""

import math

from labtool.ftir import SLOT, SOURCE


def pose_ok(pose, goal):
    xyz, rotation = pose
    return math.dist(xyz, goal) <= 0.75 and sum(
        rotation[i][i] for i in range(3)
    ) >= 1 + 2 * math.cos(math.radians(1.5))


def beam_clear(pose):
    # Orthographically propagate the four corners of a 22 x 8 mm beam
    # through both faces of the film aperture. Local axes in world coordinates.
    center, (u, n, v) = pose
    if abs(n[1]) < 0.99:
        return False
    for x in (-11, 11):
        for z in (-4, 4):
            dx, dz = SLOT[0] + x - center[0], SLOT[2] + z - center[2]
            for depth in (-1, 1):
                dy = (depth - dx * n[0] - dz * n[2]) / n[1]
                if (
                    abs(dx * u[0] + dy * u[1] + dz * u[2]) > 12.5
                    or abs(dx * v[0] + dy * v[1] + dz * v[2]) > 5
                ):
                    return False
    return True


def valid(pose):
    xyz, axes = pose
    if len(xyz) != 3 or len(axes) != 3 or any(len(row) != 3 for row in axes):
        return False
    if not all(
        type(x) in (int, float) and math.isfinite(x)
        for row in [xyz, *axes]
        for x in row
    ):
        return False
    for i, row in enumerate(axes):
        for j, other in enumerate(axes):
            if abs(sum(x * y for x, y in zip(row, other)) - int(i == j)) > 1e-5:
                return False
    a, b, c = axes
    return (
        sum((a[i - 2] * b[i - 1] - a[i - 1] * b[i - 2]) * c[i] for i in range(3))
        > 0.999
    )


def evaluate(frames, hz, mode, rim=108):
    if (
        mode not in ("bare", "library", "expert", "design")
        or type(hz) is not int
        or hz < 1
    ):
        return None
    if not frames or len(frames) > 60 * hz:
        return False
    moved = touched = False
    settled = held = 0
    for i, f in enumerate(frames):
        if f.get("source") != "physics" or f.get("step") != i:
            return None
        flags = [
            "invalid",
            "film_contact",
            "withdrawn",
            "B_supported_at_beam",
            "stable",
            "tool_contact_B",
            "hand_contact_B",
        ]
        if any(type(f.get(k)) is not bool for k in flags):
            return None
        if f["invalid"] or f["film_contact"]:
            return False
        if mode != "bare":
            if mode == "design" and f.get("new_valid_design") is not True:
                return False
            lift = f.get("lift_mm")
            if (
                type(lift) not in (float, int)
                or not math.isfinite(lift)
                or type(f.get("bilateral")) is not bool
            ):
                return None
            # Validate pickup once per continuous grasp. The work surface
            # can be lower than the pickup rack.
            if not f["bilateral"]:
                held = 0
            elif held < math.ceil(0.2 * hz):
                held = held + 1 if lift >= 20 else 0
        key, origin = "B", SOURCE
        pose = f.get(key)
        try:
            if not valid(pose):
                return None
        except (TypeError, ValueError, OverflowError):
            return None
        hand, tool = f["hand_contact_" + key], f["tool_contact_" + key]
        contact = hand or tool
        if (mode == "bare" and tool) or (mode != "bare" and hand):
            return False
        if tool and held < math.ceil(0.2 * hz):
            return False
        if hand or tool:
            touched = True
        if not pose_ok(pose, origin) and (i == 0 or not touched):
            return False
        # Lower edge must clear the source rim (including any tilt).
        axes = pose[1]
        extent = sum(abs(row[2]) * size for row, size in zip(axes, (25.4, 1, 38.1)))
        if touched and pose[0][2] - extent >= origin[2] + rim:
            moved = True
        done = (
            moved
            and not contact
            and f["withdrawn"]
            and f["stable"]
            and f["B_supported_at_beam"]
            and pose_ok(f["B"], SLOT)
            and beam_clear(f["B"])
        )
        settled = settled + 1 if done else 0
    return settled >= 2 * hz
