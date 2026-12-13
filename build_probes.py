"""Optional, unvalidated passive tools in independent developer layers.
Tool origin is the low point of the distal feature. Dimensions in mm.
"""

from pathlib import Path

from pxr import Gf, Sdf, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from labtool.ftir import export_layer
from labtool.hard import NAMES

ROOT = Path(__file__).resolve().parent


def geometry(key):
    # Each tuple is label, centre, full size (mm). Face-adjacent solids.
    if key == "H1":
        yield "Lip", (0, -1, 1), (17, 3.2, 2)
        yield "Stem", (0, 0, 56), (17, 1.2, 108)
    elif key == "H2":
        yield "Blade", (0, 0, 55), (2, 1.5, 110)
    elif key == "H3":
        for j, sign in enumerate((-1, 1)):
            yield "Tooth" + str(j), (4 * sign, -1.6 * sign, 1.75), (1.6, 1.4, 3.5)
        yield "Bridge", (0, 0, 4.5), (9.6, 4.6, 2)
        yield "Stem", (0, 0, 57.75), (4, 4, 104.5)
    elif key == "H4":
        # A square driver enters the stop opening, leaving the reference field intact after withdrawal.
        yield "Key", (0, 0, 1), (3.6, 3.6, 2)
        yield "Stem", (0, 0, 56), (3.6, 3.6, 108)
    elif key == "H5":
        for j, (x, y) in enumerate(((2.1, 0), (-2.1, 0), (0, 2.1), (0, -2.1))):
            yield "Pad" + str(j), (x, y, 0.75), (0.6, 0.6, 1.5)
        yield "Stem", (0, 0, 55.75), (4.8, 4.8, 108.5)
    else:
        raise ValueError(key)
    yield "Grip", (0, 0, 129), (24, 20, 38)


def build(key):
    s = Usd.Stage.CreateInMemory()
    G.SetStageMetersPerUnit(s, 1)
    G.SetStageUpAxis(s, "Z")
    s.SetDefaultPrim(G.Xform.Define(s, "/World").GetPrim())
    root = G.Xform.Define(s, "/World/Reference")

    # The tabletop cradle presents the handle in its working orientation.
    # There is no fixed joint to the tool. It can be lifted straight up.
    def rest(name, pos, size):
        block = G.Cube.Define(s, "/World/Rest/" + name)
        block.CreateSizeAttr(1)
        block.AddTranslateOp().Set(Gf.Vec3d(*pos) / 1000)
        block.AddScaleOp().Set(Gf.Vec3f(*size) / 1000)
        block.CreateDisplayColorAttr([(0.19, 0.25, 0.32)])
        P.CollisionAPI.Apply(block.GetPrim())

    if key == "H5":
        root.AddTranslateOp().Set(Gf.Vec3d(0.165, -0.235, 0.030))
        root.AddRotateXOp().Set(90)
        rest("Plinth", (165, -364, 10), (23, 36, 20))
    else:
        root.AddTranslateOp().Set(Gf.Vec3d(0.140, -0.390, 0.010))
        rest("Front", (140, -397.5, 60), (24, 5, 120))
        rest("Rear", (140, -382.5, 60), (24, 5, 120))
    P.RigidBodyAPI.Apply(root.GetPrim())
    volume = 0.0
    for name, center, size in geometry(key):
        g = G.Cube.Define(s, "/World/Reference/" + name)
        g.CreateSizeAttr(1)
        g.AddTranslateOp().Set(Gf.Vec3d(*center) / 1000)
        g.AddScaleOp().Set(Gf.Vec3f(*size) / 1000)
        g.CreateDisplayColorAttr(
            [(0.37, 0.18, 0.69) if name == "Grip" else (0.47, 0.56, 0.71)]
        )
        P.CollisionAPI.Apply(g.GetPrim())
        volume += size[0] * size[1] * size[2]
    P.MassAPI.Apply(root.GetPrim()).CreateMassAttr(volume * 1.2e-6)
    layer = Sdf.Layer.CreateAnonymous()
    layer.TransferContent(s.GetRootLayer())
    layer.subLayerPaths = ["../" + key + ".usda"]
    path = ROOT / "probes" / (key + ".usda")
    path.parent.mkdir(exist_ok=True)
    export_layer(layer, path)


if __name__ == "__main__":
    for name in NAMES:
        build(name)
