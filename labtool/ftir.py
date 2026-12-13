"""H1: synthetic transmission accessory for a dry reference-film loading.
Lengths in mm except at USD boundaries. No spectroscopy or robot controller.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOT = (505, 0, 157.1)
SOURCE = (512, -324, 42.1)
DURATION = 9.0
ASSET = "lab_jasco_ftir4700"


def export_layer(layer, path):
    path.write_text(layer.ExportToString().rstrip() + "\n", encoding="utf-8")


def build():
    from pxr import Gf, Usd
    from pxr import UsdGeom as G
    from pxr import UsdPhysics as P

    scene = ROOT / "H1.usda"
    s = Usd.Stage.CreateInMemory()
    G.SetStageMetersPerUnit(s, 1)
    G.SetStageUpAxis(s, "Z")
    s.SetDefaultPrim(G.Xform.Define(s, "/World").GetPrim())
    # Start with the lid open. The original device and its joints are unchanged.
    s.OverridePrim("/World/Stand/Device/joint_sample_lid_link").SetActive(False)
    base = "/World/Exchange/"
    grey = (0.12, 0.17, 0.23)

    def block(path, xyz, size, color=grey):
        cube = G.Cube.Define(s, base + path)
        cube.CreateSizeAttr(1)
        cube.AddTranslateOp().Set(Gf.Vec3d(*xyz) / 1000)
        cube.AddScaleOp().Set(Gf.Vec3f(*size) / 1000)
        cube.CreateDisplayColorAttr([color])
        P.CollisionAPI.Apply(cube.GetPrim())
        if path.endswith("Window"):
            cube.CreateDisplayOpacityAttr([0.10])

    for name, (x, y, z), color in (
        ("Beam", SLOT, (0.24, 0.32, 0.48)),
        ("Supply", SOURCE, (0.18, 0.28, 0.38)),
    ):

        def wall(part, u, v, w, a, b, c):
            block(name + "/" + part, (x + u, y + v, z + w), (a, b, c), color)

        wall("Floor", 0, 0, -40.1, 66, 34, 4)
        for sign, side in ((-1, "L"), (1, "R")):
            wall(side, sign * 29.5, 0, 34.95, 7, 14, 146.1)
            # Narrow side rails guide the frame edges. Each face has a central
            # beam opening, leaving the optical area accessible to the observer.
            for f, face in ((-1, "Front"), (1, "Rear")):
                wall(side + face + "Rail", sign * 23, f * 3.4, 3, 6, 3.2, 82)
                wall(side + face, sign * 19.5, f * 6, 34.95, 13, 2, 146.1)
        for f, face in ((-1, "Front"), (1, "Rear")):
            wall(face + "Bottom", 0, f * 6, -22.05, 26, 2, 32.1)
            wall(face + "Top", 0, f * 6, 57, 26, 2, 102)
            wall(face + "Window", 0, f * 6, 0, 26, 2, 12)
    key, pos, color = "B", SOURCE, (0.02, 0.65, 0.56)
    card = G.Xform.Define(s, base + key)
    card.AddTranslateOp().Set(Gf.Vec3d(*pos) / 1000)
    P.RigidBodyAPI.Apply(card.GetPrim())
    P.MassAPI.Apply(card.GetPrim()).CreateMassAttr(0.012)

    def part(label, x, z, w, h):
        block(key + "/" + label, (x, 0, z), (w, 2, h), color)

    # 50.8 x 76.2 slide, 25 x 10 film, separate handling window.
    part("Left", -18.95, 0, 12.9, 76.2)
    part("Right", 18.95, 0, 12.9, 76.2)
    part("Lower", 0, -21.55, 25, 33.1)
    part("Upper", 0, 14.5, 25, 19)
    part("Bridge", 0, 35.05, 25, 6.1)
    block(key + "/Film", (0, 0, 0), (25, 0.6, 10), (0.04, 0.14, 0.29))
    from labtool.framing import author

    author(s, "H1", ROOT / (ASSET + ".usda"))
    layer = s.GetRootLayer()
    from pxr import Sdf

    target = Sdf.Layer.CreateAnonymous()
    target.TransferContent(layer)
    # Compose relative to the final file location.
    target.subLayerPaths = ["./" + ASSET + ".usda"]
    export_layer(target, scene)

    # Matched control: only shorten the two upper guides. Keep film, bases,
    # optical opening, start poses, hand and success test unchanged.
    control = Usd.Stage.CreateInMemory()
    G.SetStageMetersPerUnit(control, 1)
    G.SetStageUpAxis(control, "Z")
    control.SetDefaultPrim(G.Xform.Define(control, "/World").GetPrim())
    for name in ("Beam", "Supply"):
        for part in ("FrontTop", "RearTop"):
            control.OverridePrim(base + name + "/" + part).SetActive(False)
        for side in ("L", "R"):
            for suffix in ("", "Front", "Rear", "FrontRail", "RearRail"):
                path = base + name + "/" + side + suffix
                original = s.GetPrimAtPath(path)
                changed = control.OverridePrim(path)
                for key in ("xformOp:scale", "xformOp:translate"):
                    prop = original.GetAttribute(key)
                    value = prop.Get()
                    delta = 0.036 if suffix.endswith("Rail") else 0.100
                    value[2] -= delta if key == "xformOp:scale" else delta / 2
                    changed.CreateAttribute(key, prop.GetTypeName(), custom=False).Set(
                        value
                    )
    copy = Sdf.Layer.CreateAnonymous()
    copy.TransferContent(control.GetRootLayer())
    copy.subLayerPaths = ["./H1.usda"]
    export_layer(copy, ROOT / "H1-open.usda")


class Exchange:
    def __init__(self, stage):
        from pxr import Gf
        from pxr import UsdGeom as G

        from labtool.pointer import pointer

        stage.SetEditTarget(stage.GetSessionLayer())
        # Visual cutaway only. The collision geometry remains present.
        for holder in ("Beam", "Supply"):
            for part in ("FrontTop", "FrontBottom", "LFront", "RFront", "L"):
                prim = stage.GetPrimAtPath("/World/Exchange/" + holder + "/" + part)
                if prim and prim.IsActive():
                    G.Imageable(prim).MakeInvisible()
        self.move = stage.GetPrimAtPath("/World/Exchange/B").GetAttribute(
            "xformOp:translate"
        )
        self.cursor = pointer(stage, 0.075)
        camera = G.Camera(
            stage.GetPrimAtPath("/World/Guide/Instrument")
        ).GetLocalTransformation()
        self.tip = (
            Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d(1, 0, 0), -35))
            * Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d(0, 0, 1), -90))
            * Gf.Matrix4d(camera.ExtractRotationMatrix(), Gf.Vec3d(0))
        )
        self.update(0)

    def update(self, t):
        from labtool.pointer import V, shift, smooth

        def flight(a, b, clock):
            a, b = V(*a), V(*b)
            high_a, high_b = V(a[0], a[1], 346), V(b[0], b[1], 346)
            return (
                a
                + (high_a - a) * smooth(clock, 1, 2.65)
                + (high_b - high_a) * smooth(clock, 2.65, 4.45)
                + (b - high_b) * smooth(clock, 4.45, 6)
            )

        b = flight(SOURCE, SLOT, t)
        self.move.Set(b / 1000)
        gap = 1 - smooth(t, 0, 0.9) + smooth(t, 6.15, 7)
        self.cursor.Set(
            self.tip * shift((b + V(0, -1, 35) + V(-28, -42, 68) * gap) / 1000)
        )
        self.readout = "Load the reference slide into the beam path"
        return "Load reference slide"
