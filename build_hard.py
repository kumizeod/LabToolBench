"""Write rigid USD accessory layers in metres. No changes to source models."""

from pathlib import Path

from pxr import Gf, Sdf, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from labtool.ftir import build as build_ftir
from labtool.ftir import export_layer
from labtool.hard import HOUSING, NAMES, PARTS

ROOT = Path(__file__).resolve().parent
V = Gf.Vec3d
BODY = "/World/Bench/"
BLUE = (0.065, 0.15, 0.25)
TEAL = (0.015, 0.58, 0.48)
GOLD = (0.96, 0.45, 0.04)


def build(k):
    w, d, h, origin = HOUSING[k]
    s = Usd.Stage.CreateInMemory()
    s.SetDefaultPrim(G.Xform.Define(s, "/World").GetPrim())
    G.SetStageMetersPerUnit(s, 1)
    G.SetStageUpAxis(s, "Z")
    bench = G.Xform.Define(s, "/World/Bench")
    bench.AddTranslateOp().Set(V(*origin) / 1000)
    if k == "H5":
        bench.AddRotateXOp().Set(90)

    def box(p, loc, size, color=BLUE, cylinder=False):
        g = (G.Cylinder if cylinder else G.Cube).Define(s, BODY + p)
        if cylinder:
            g.CreateHeightAttr(size[2] / 1000)
            g.CreateRadiusAttr(size[0] / 2000)
        else:
            g.CreateSizeAttr(1)
            g.AddScaleOp().Set(Gf.Vec3f(*size) / 1000)
        op = g.AddTranslateOp()
        op.Set(V(*loc) / 1000)
        g.SetXformOpOrder([op] + [x for x in g.GetOrderedXformOps() if x != op])
        g.CreateDisplayColorAttr([color])
        if (k in ("H3", "H4") and p == "Base") or (
            k == "H2" and p.startswith("Sleeve/Y")
        ):
            g.CreateDisplayOpacityAttr([0.16])
        P.CollisionAPI.Apply(g.GetPrim())
        return g

    box("Base", (0, 0, 2), (w + 20, d + 20, 4))
    if k == "H5":
        for j, f in enumerate((-1, 1)):
            box("Seat/X" + str(j), (f * 2.35, 0, 17), (1.3, 6, 2), GOLD)
            box("Seat/Y" + str(j), (0, f * 2.35, 17), (3.4, 1.3, 2), GOLD)
        box("Pedestal", (0, -29, 2), (26, 38, 4))
    for a, sign in (("Minus", -1), ("Plus", 1)):
        box("Sleeve/X" + a, (sign * (w + 4) / 2, 0, (h + 4) / 2), (4, d + 8, h - 4))
        box("Sleeve/Y" + a, (0, sign * (d + 4) / 2, (h + 4) / 2), (w, 4, h - 4))

    for name, pos, axis, lo, hi, goal in PARTS[k]:
        body = G.Xform.Define(s, BODY + name)
        body.AddTranslateOp().Set(V(*pos) / 1000)
        if k == "H3":
            body.AddRotateZOp().Set(0)
        P.RigidBodyAPI.Apply(body.GetPrim())
        P.MassAPI.Apply(body.GetPrim()).CreateMassAttr(0.008)
        parent = BODY + "Carriage" if name == "Stop" else None
        joint = (P.RevoluteJoint if k == "H3" else P.PrismaticJoint).Define(
            s, BODY + "Joint" + name
        )
        joint.CreateBody1Rel().SetTargets([BODY + name])
        if parent:
            joint.CreateBody0Rel().SetTargets([parent])
            anchor = (V(*pos) - V(*PARTS[k][0][1])) / 1000
        else:
            anchor = bench.ComputeLocalToWorldTransform(0).Transform(V(*pos) / 1000)
        joint.CreateLocalPos0Attr(anchor)
        joint.CreateLocalPos1Attr((0, 0, 0))
        if k == "H5":
            joint.CreateLocalRot0Attr(Gf.Quatf(0.70710678, 0.70710678, 0, 0))
        joint.CreateAxisAttr(axis)
        unit = 1 if k == "H3" else 0.001
        joint.CreateLowerLimitAttr(lo * unit)
        joint.CreateUpperLimitAttr(hi * unit)
        drive = P.DriveAPI.Apply(joint.GetPrim(), "angular" if k == "H3" else "linear")
        drive.CreateStiffnessAttr(0)
        drive.CreateDampingAttr(0.000002 if k == "H3" else 0.16)
        drive.CreateTargetVelocityAttr(0)
        if k == "H2":
            box(name + "/Blade", (0, 0, 0), (10, 1.8, 12), TEAL)
            box(name + "/Lug", (0, 0, 7.5), (3, 2, 3), GOLD)
        elif k == "H3":
            box(name + "/Optic", (0, 0, 0), (11.6, 11.6, 3), TEAL, True)
            for j, x in enumerate((-4, 4)):
                box(name + "/Post" + str(j), (x, 0, 3), (1.8, 1.8, 3), GOLD, True)
        elif name == "Carriage":
            for j, f in enumerate((-1, 1)):
                box(name + "/Tab" + str(j), (f * 3.45, 0, 0), (1.1, 9, 2), BLUE)
        elif name == "Stop":
            for j, sign in enumerate((-1, 1)):
                box(name + "/Side" + str(j), (3 * sign, 0, 0), (2, 8, 2), TEAL)
                box(name + "/Bar" + str(j), (0, 3 * sign, 0), (4, 2, 2), TEAL)
            box(name + "/Peg", (-3, 0, 2.5), (1.5, 1.5, 3), GOLD)
        elif k == "H5":
            box(name + "/Insert", (0, 0, 0), (5, 5, 4), TEAL, True)

    # Non-contact reticles fixed to the housing, below moving optics.
    def mark(path, center, scale):
        marker = G.Cube.Define(s, BODY + "Reticle/" + path)
        marker.CreateSizeAttr(1)
        marker.AddTranslateOp().Set(V(*center) / 1000)
        marker.AddScaleOp().Set(Gf.Vec3f(*scale) / 1000)
        marker.CreateDisplayColorAttr([(0.98, 0.82, 0.18)])

    if k == "H2":
        mark("Band", (1, 0, 4.05), (2, 2, 0.08))
    if k == "H3":
        # Fixed polarization axis and two marks along the target orientation.
        for i, sign in enumerate((-1, 1)):
            mark("Axis" + str(i), (sign * 6.17, 0, 4.05), (0.5, 0.4, 0.08))
            mark("Index" + str(i), (sign * 3.53, sign * 6.11, 4.05), (0.45, 0.45, 0.08))
    if k == "H4":
        mark("Field", (0, 0, 4.05), (3.6, 3.6, 0.08))
    camera = G.Camera.Define(s, "/World/Guide/Detail")
    at = V(*origin) / 1000 + V(0, 0, 0.017)
    eye = at + V(0.016, -0.044, 0.135)
    if k == "H5":
        at = V(*origin) / 1000 + V(0, -0.026, 0)
        eye = at + V(0.035, -0.154, 0.029)
    camera.AddTransformOp().Set(
        Gf.Matrix4d().SetLookAt(eye, at, V(0, 0, 1)).GetInverse()
    )
    camera.CreateClippingRangeAttr((0.001, 20))
    camera.CreateFocalLengthAttr(29 if k == "H2" else 42)
    s.GetRootLayer().customLayerData = {
        "cameraSettings": {"boundCamera": "/World/Guide/Detail"}
    }
    layer = Sdf.Layer.CreateAnonymous()
    layer.TransferContent(s.GetRootLayer())
    layer.subLayerPaths = ["./" + NAMES[k][0] + ".usda"]
    export_layer(layer, ROOT / (k + ".usda"))
    (ROOT / (k + "-open.usda")).write_text(
        """#usda 1.0
(
    defaultPrim = "World"
    upAxis = "Z"
    metersPerUnit = 1
    subLayers = [@./"""
        + k
        + """.usda@]
)
over "World" {
    over "Bench" {
        over "Sleeve" (
            active = false
        )
        {
        }
    }
}
"""
    )


if __name__ == "__main__":
    build_ftir()
    for task in HOUSING:
        build(task)
