"""Fixed, whole-instrument framing. Units are metres."""

from pxr import Gf, Usd
from pxr import UsdGeom as G

V = Gf.Vec3d
PATH = "/World/Guide/Instrument"
EYES = {
    "I6": (-1, -0.95, 0.56),
    "I7": (-1, 0.38, 0.32),
    "I8": (-0.68, 1, 1.78),
    "I9": (-1, -0.65, 0.86),
    "I10": (-1, -0.6, 1.5),
    "I11": (-1, -0.25, 2.5),
    "I1": (-0.82, -0.6, 1.5),
    "I3": (-0.75, -1, 1.25),
    "I4": (-0.75, 1, 0.32),
    "I5": (-1, -0.7, 0.95),
    "H1": (-0.65, -1, 1.35),
    "H2": (-0.9, -1, 0.97),
    "H3": (-1, -0.58, 0.84),
    "H4": (-0.88, -1, 0.68),
    "H5": (-1, -0.68, 0.65),
    "T5": (-0.65, 1, 0.62),
    "CHEM-160": (-1, 0.45, 0.55),
}


def corners(stage, path):
    cache = G.BBoxCache(0, ["default", "render", "proxy", "guide"], False, True)
    box = cache.ComputeWorldBound(stage.GetPrimAtPath(path)).ComputeAlignedRange()
    if box.IsEmpty():
        raise ValueError("Missing geometry " + path)
    return [box.GetCorner(i) for i in range(8)]


def fit(stage, key, points, aspect=16 / 9):
    # Project world bounds into fixed camera axes and solve both FOV constraints.
    axis = V(*EYES.get(key, (-0.85, -1, 0.88))).GetNormalized()
    right = Gf.Cross(V(0, 0, 1), axis).GetNormalized()
    up = Gf.Cross(axis, right)

    def mid(v):
        a = [Gf.Dot(v, p) for p in points]
        return (min(a) + max(a)) * 0.5

    center = sum((v * mid(v) for v in (right, up, axis)), V(0))
    radius = max(
        max(abs(Gf.Dot(right, p - center)) / aspect, abs(Gf.Dot(up, p - center)))
        for p in points
    )
    distance = radius * 5
    for _ in range(3):
        slopes = [
            (
                Gf.Dot(right, p - center) / (distance - Gf.Dot(axis, p - center)),
                Gf.Dot(up, p - center) / (distance - Gf.Dot(axis, p - center)),
            )
            for p in points
        ]
        xs, ys = zip(*slopes)
        center += (
            distance * 0.5 * ((max(xs) + min(xs)) * right + (max(ys) + min(ys)) * up)
        )
    half = (
        max(
            max(abs(Gf.Dot(right, p - center)) / aspect, abs(Gf.Dot(up, p - center)))
            / (distance - Gf.Dot(axis, p - center))
            for p in points
        )
        / 0.82
    )
    cam = G.Camera.Define(stage, PATH)
    cam.MakeMatrixXform().Set(
        Gf.Matrix4d()
        .SetLookAt(center + axis * distance, center, V(0, 0, 1))
        .GetInverse()
    )
    cam.CreateClippingRangeAttr((0.001, 30))
    cam.CreateHorizontalApertureAttr(12 * aspect)
    cam.CreateVerticalApertureAttr(12)
    cam.CreateFocalLengthAttr(6 / half)
    return cam


def author(stage, key, source):
    base = Usd.Stage.Open(str(source))
    parts = corners(base, "/World/Stand")
    parts += corners(stage, "/World/Exchange" if key == "H1" else "/World/Bench")
    if key == "H1":
        parts.extend([V(0.505, 0, 0.39), V(0.512, -0.324, 0.39)])
    fit(stage, key, parts)
    stage.GetRootLayer().customLayerData = {"cameraSettings": {"boundCamera": PATH}}


def legacy(stage, key, demo):
    points = []
    for i in range(17):
        demo.update(i / 2)
        points += corners(stage, "/World/Stand") + corners(
            stage, "/World/Guide/Pointer"
        )
        if stage.GetPrimAtPath("/World/Guide/TrayMarker"):
            points += corners(stage, "/World/Guide/TrayMarker")
    demo.update(0)
    fit(stage, key, points)
