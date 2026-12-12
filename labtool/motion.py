"""D0 calibration only. Position references in metres and radians."""

from math import acos, atan2, cos, hypot, pi, radians, sin

HZ = 240
NAMES = [f"fr3_joint{i}" for i in range(1, 8)] + ["fr3_finger_joint1", "fr3_finger_joint2"]
HOME = [radians(x) for x in (0, -45, 0, -120, 0, 75, 45)] + [0.032, 0.032]
START = (0.2724535126669855, 0.0, 0.5834574462910553, 0.032)


def downward(x, y, z, gap):
    """Elbow-out branch with joints 3 and 5 held at zero and world-aligned fingers."""
    a, b = hypot(0.316, 0.0825), hypot(0.384, 0.0825)
    r, h = hypot(x, y) - 0.088, z + 0.2104 - 0.333
    delta = acos((r * r + h * h - a * a - b * b) / (2 * a * b))
    q1 = atan2(y, x)
    q2 = atan2(r, h) - atan2(b * sin(delta), a + b * cos(delta)) - atan2(0.0825, 0.316)
    q4 = -delta - atan2(0.0825, 0.316) - atan2(0.0825, 0.384)
    return [q1, q2, 0.0, q4, 0.0, q2 - q4, q1 + pi / 4, gap, gap]


def plan(kind, seed=0):
    """Return (phase, joint target, TCP reference) samples. No state teleportation."""
    if kind == "smoke":
        move = HOME.copy()
        move[0] = radians(4)
        move[-2:] = [0.024, 0.024]
        stages = [
            ("home", 0.5, HOME),
            ("probe", 1.0, move),
            ("return", 1.0, HOME),
            ("settle", 0.5, HOME),
        ]
        start = HOME
    elif kind == "demo":
        x, y = pickup(seed)
        stages = [
            ("home", 0.5, START),
            ("approach", 2.0, (x, y, 0.19, 0.032)),
            ("descend", 1.2, (x, y, 0.070, 0.032)),
            ("grasp", 0.6, (x, y, 0.070, 0.008)),
            ("lift", 1.1, (x, y, 0.20, 0.008)),
            ("carry", 1.9, (0.48, 0.0, 0.20, 0.008)),
            ("align", 0.8, (0.48, 0.0, 0.15, 0.008)),
            ("press", 1.0, (0.48, 0.0, 0.106, 0.008)),
            ("hold", 0.8, (0.48, 0.0, 0.106, 0.008)),
        ]
        start = START
    else:
        raise ValueError(kind)
    for phase, seconds, end in stages:
        n = round(HZ * seconds)
        for i in range(1, n + 1):
            t = i / n
            w = t * t * (3 - 2 * t)
            point = [a + w * (b - a) for a, b in zip(start, end)]
            if kind == "demo":
                yield phase, downward(*point), point[:3]
            else:
                yield phase, point, None
        start = end


def pickup(seed):
    import random

    if seed == 0:
        return 0.34, -0.23
    rng = random.Random(seed)
    return 0.34 + rng.uniform(-0.015, 0.015), -0.23 + rng.uniform(-0.015, 0.015)
