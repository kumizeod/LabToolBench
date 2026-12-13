"""Build I6–I11 from measured USD landmarks and explicit design dimensions (mm).
Run python unpack.py first. Only the illustration layers are written.
"""

import math
from pathlib import Path

from pxr import Gf, Sdf, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P
from pxr import UsdShade as S

from labtool.instruments import GUIDES

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "guide_assets"
DEVICE = "/World/Stand/Device"
V = Gf.Vec3d
# linear display colours
WHITE = (0.76, 0.82, 0.87)
NAVY = (0.035, 0.085, 0.16)
BLUE = (0.06, 0.21, 0.36)
METAL = (0.40, 0.49, 0.56)
INK = (0.016, 0.027, 0.04)
TEAL = (0.015, 0.54, 0.44)
GOLD = (0.95, 0.43, 0.075)
IVORY = (0.88, 0.82, 0.71)


class Model:
    def __init__(self, key):
        self.key = key
        source = GUIDES[key][1]
        self.src = "../" + source + ".usda" if source else "./workcell.usda"
        stage = Usd.Stage.Open(str(OUT / self.src))
        if not stage or stage.GetCompositionErrors():
            raise RuntimeError(self.src)
        frame = G.Xformable(stage.GetPrimAtPath(DEVICE)).ComputeLocalToWorldTransform(0)
        self.s = Usd.Stage.CreateInMemory()
        G.SetStageMetersPerUnit(self.s, 1)
        G.SetStageUpAxis(self.s, "Z")
        self.s.SetDefaultPrim(G.Xform.Define(self.s, "/World").GetPrim())
        self.root = DEVICE + "/Interaction/"
        G.Xform.Define(self.s, self.root[:-1]).AddTransformOp().Set(frame.GetInverse())
        self.target = G.Xform.Define(self.s, self.root + "Target").GetPrim()
        self.mats = {}

    def save(self, tip, travel):
        for key, val in (("tip", tip), ("travel", travel)):
            self.target.CreateAttribute("guide:" + key, Sdf.ValueTypeNames.Double3).Set(
                V(*val)
            )
        # Relative paths must resolve from the output, not the anonymous stage.
        layer = Sdf.Layer.CreateAnonymous()
        layer.TransferContent(self.s.GetRootLayer())
        layer.subLayerPaths = [self.src]
        layer.Export(str(OUT / (self.key + ".usdc")))

    def paint(self, g, color, alpha=1, solid=True):
        g.CreateDisplayColorAttr([color])
        if solid:
            P.CollisionAPI.Apply(g.GetPrim())
        if (color, alpha) not in self.mats:
            mat = S.Material.Define(self.s, self.root + "Looks/M" + str(len(self.mats)))
            sh = S.Shader.Define(self.s, mat.GetPath().AppendChild("Surface"))
            sh.CreateIdAttr("UsdPreviewSurface")
            for k, x in (
                ("roughness", 0.26 if color == METAL else 0.42),
                ("metallic", 0.68 if color == METAL else 0.0),
                ("opacity", alpha),
            ):
                sh.CreateInput(k, Sdf.ValueTypeNames.Float).Set(x)
            sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(color)
            sh.CreateOutput("surface", Sdf.ValueTypeNames.Token)
            mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
            self.mats[color, alpha] = mat
        S.MaterialBindingAPI.Apply(g.GetPrim()).Bind(self.mats[color, alpha])

    def box(self, name, pos, size, color, angle=0, solid=True):
        g = G.Cube.Define(self.s, self.root + name)
        g.CreateSizeAttr(1)
        g.AddTranslateOp().Set(V(*pos) / 1000)
        if angle:
            g.AddRotateYOp().Set(angle)
        g.AddScaleOp().Set(Gf.Vec3f(*size) / 1000)
        self.paint(g, color, solid=solid)

    def disk(self, name, pos, r, h, color, axis="Z", solid=True):
        g = G.Cylinder.Define(self.s, self.root + name)
        g.CreateRadiusAttr(r / 1000)
        g.CreateHeightAttr(h / 1000)
        g.CreateAxisAttr(axis)
        g.AddTranslateOp().Set(V(*pos) / 1000)
        self.paint(g, color, solid=solid)

    def ring(self, name, pos, profile, color, alpha=1, horizontal=False, half=False):
        # Closed radial section. Tube axis +Y when horizontal.
        n = 72
        vertices = []
        for i in range(n + 1):
            theta = (math.pi if half else 2 * math.pi) * i / n
            for r, z in profile:
                a, b = r * math.cos(theta), r * math.sin(theta)
                offset = V(a, z, -b) if horizontal else V(a, b, z)
                vertices.append((offset + V(*pos)) / 1000)
        m = len(profile)
        faces = []
        for i in range(n):
            for j in range(m):
                p = i * m + j
                q = i * m + (j + 1) % m
                faces.append([p, p + m, q + m, q])
        if half:
            faces.extend([list(range(m)), list(reversed(range(n * m, (n + 1) * m)))])
        g = G.Mesh.Define(self.s, self.root + name)
        g.CreatePointsAttr(vertices)
        g.CreateFaceVertexIndicesAttr([a for face in faces for a in face])
        g.CreateFaceVertexCountsAttr([len(face) for face in faces])
        g.CreateSubdivisionSchemeAttr("none")
        g.CreateDoubleSidedAttr(True)
        self.paint(g, color, alpha)

    def collar(self, name, center, inside, outside, height, color, **kwargs):
        h = height / 2
        self.ring(
            name,
            center,
            [(inside, -h), (outside, -h), (outside, h), (inside, h)],
            color,
            **kwargs,
        )

    def console(self, x, width, depth, h):
        # Front is -X. Controls are illustrative and have no electronics.
        self.box("Plinth", (x, 0, 20), (depth - 10, width - 10, 16), NAVY)
        for i, s in enumerate((-1, 1)):
            for j, t in enumerate((-1, 1)):
                self.disk(
                    f"Foot{i}{j}",
                    (x + s * (depth / 2 - 26), t * (width / 2 - 26), 6),
                    12,
                    12,
                    INK,
                )
        self.box("Housing", (x, 0, (h + 28) / 2), (depth, width, h - 28), WHITE)
        self.box("Fascia", (x - depth / 2 - 2, 0, 65), (5, width - 8, 68), NAVY)
        self.box("Screen", (x - depth / 2 - 5, 22, 66), (2, 90, 42), INK)
        for i, w in enumerate((44, 67, 28)):
            self.box(
                "Status" + str(i),
                (x - depth / 2 - 6.2, 55 - w / 2, 76 - 10 * i),
                (0.4, w, 3),
                TEAL,
                solid=False,
            )
        self.disk("Dial", (x - depth / 2 - 11, -58, 66), 19, 18, METAL, "X")
        self.disk("Inset", (x - depth / 2 - 21, -58, 66), 15, 2, INK, "X")
        self.disk("Indicator", (x - depth / 2 - 6, 84, 65), 5, 4, GOLD, "X")
        for i in range(10):
            self.box(
                "Vent" + str(i),
                (x + depth * 0.12 + i * 6, -width / 2 - 0.4, 62),
                (2, 0.8, 36),
                NAVY,
                solid=False,
            )


def stirrer():
    a = Model("I6")
    # One stationary dry flask on the existing ceramic plate.
    a.disk("GlassBottom", (486, 0, 144), 39, 4, METAL)
    a.ring(
        "Flask",
        (486, 0, 146),
        [
            (37, 0),
            (39, 0),
            (39, 12),
            (9, 76),
            (9, 158),
            (11, 159),
            (11, 162),
            (7, 162),
            (7, 76),
            (37, 12),
        ],
        (0.23, 0.63, 0.79),
        0.18,
    )
    a.collar("Lip", (486, 0, 308), 7, 11, 2, METAL)
    a.disk("Target/Bar", (486, 0, 148), 2, 10, TEAL, "Y")
    a.save((486, 0, 150), (0, 0, 184))


def xrd():
    a = Model("I7")
    # Use the unobstructed front subarea of the original pocket, clear of the
    # rotary hub starting at X=690. Not a manufacturer insert specification.
    a.box("Target/Blank", (681, 0, 453), (13, 36, 4), TEAL)
    a.save((681, 0, 455), (0, 0, 94))


def fluorescence():
    a = Model("I8")
    # Existing emission aperture is centred at (460,184.5,136).
    a.box("Pedestal", (460, 212, 96.5), (38, 20, 43), NAVY)
    a.box("Sill", (460, 212, 119), (34, 10, 2), METAL)
    for i, s in enumerate((-1, 1)):
        a.box(f"Side{i}", (460 + s * 15.5, 212, 139), (2, 10, 38), BLUE)
        for j, t in enumerate((-1, 1)):
            a.box(
                f"Lip{i}{j}", (460 + 12 * s, 212 + t * 4.25, 139), (5, 3.5, 38), METAL
            )
    a.box("Target/Filter", (460, 212, 136), (25, 2, 32), TEAL)
    a.save((460, 212, 152), (0, 0, 165))


def furnace():
    a = Model("I9")
    a.console(520, 434, 242, 122)
    a.box("Cradle", (520, 0, 155), (182, 364, 66), BLUE)
    # Split furnace shown cold and open. Upper half is hinged to the rear.
    a.box("UpperShell", (626, 0, 282), (50, 364, 191), NAVY)
    a.box("Insulation", (598, 0, 282), (8, 348, 171), IVORY)
    for i in range(12):
        a.box(
            "Groove" + str(i),
            (593, -143 + i * 26, 282),
            (2, 4, 144),
            METAL,
            solid=False,
        )
    a.disk("Hinge", (610, 0, 188), 14, 366, METAL, "Y")
    a.collar(
        "LowerLiner", (520, 0, 214), 18.5, 26, 356, IVORY, horizontal=True, half=True
    )
    for i, y in enumerate((-203, 203)):
        a.box("Saddle" + str(i), (520, y, 157), (45, 14, 70), NAVY)
        a.collar(
            "TubeSeal" + str(i), (520, y, 214), 18.5, 22, 14, METAL, horizontal=True
        )
    a.collar(
        "Quartz",
        (520, 0, 214),
        16,
        18,
        516,
        (0.28, 0.66, 0.8),
        alpha=0.2,
        horizontal=True,
    )
    # Flat bed supports the boat throughout loading. No hook or undercut.
    a.box("Bed", (520, 0, 203), (20, 516, 2), IVORY)
    a.box("Target/Keel", (520, 0, 205), (16, 48, 2), TEAL)
    for i, s in enumerate((-1, 1)):
        a.box("Target/Edge" + str(i), (520 + 7 * s, 0, 210), (2, 48, 8), TEAL)
        a.box("Target/End" + str(i), (520, 23 * s, 210), (12, 2, 8), TEAL)
    a.save((520, -24, 214), (0, -186, 0))


def spinner():
    a = Model("I10")
    a.console(515, 302, 321, 126)
    a.disk("BasinFloor", (515, 0, 130), 134, 8, INK)
    a.collar("Bowl", (515, 0, 168), 119, 135, 68, BLUE)
    a.collar("Gasket", (515, 0, 204), 118, 136, 4, METAL)
    a.disk("Spindle", (515, 0, 149), 16, 30, METAL)
    a.disk("Chuck", (515, 0, 169), 32, 10, INK)
    a.collar("VacuumSeal", (515, 0, 175), 24, 27, 2, METAL)
    a.disk("Hinge", (653, 0, 208), 9, 168, NAVY, "Y")
    a.collar("CoverFrame", (653, 0, 344), 119, 136, 10, NAVY, horizontal=False)
    # Rotate the lid around its own centre into the vertical open position.
    lid = G.Xformable(a.s.GetPrimAtPath(a.root + "CoverFrame"))
    lid.AddTransformOp().Set(
        Gf.Matrix4d().SetTranslate(V(-0.653, 0, -0.344))
        * Gf.Matrix4d().SetRotate(Gf.Rotation(V(0, 1, 0), 90))
        * Gf.Matrix4d().SetTranslate(V(0.653, 0, 0.344))
    )
    a.collar("CoverGlass", (653, 0, 344), 0.01, 119, 3, (0.38, 0.59, 0.69), alpha=0.24)
    G.Xformable(a.s.GetPrimAtPath(a.root + "CoverGlass")).AddTransformOp().Set(
        lid.GetLocalTransformation()
    )
    a.disk("Target/Wafer", (515, 0, 176.25), 50, 0.5, TEAL)
    a.save((515, 0, 176.5), (0, 0, 117))


def calorimeter():
    a = Model("I11")
    a.console(525, 236, 316, 142)
    a.box("BackTower", (629, 0, 167), (104, 224, 50), NAVY)
    a.box("TopPanel", (629, 0, 194), (104, 224, 4), BLUE)
    a.disk("CellBase", (469, 0, 151), 65, 18, METAL)
    a.collar("ThermalShield", (469, 0, 171), 23, 60, 22, NAVY)
    a.collar("CellWall", (469, 0, 171), 12.5, 23, 22, METAL)
    a.collar("TopBezel", (469, 0, 184), 12.5, 50, 4, IVORY)
    a.disk("SensorPlate", (469, 0, 161), 12.5, 2, INK)
    for i, y in enumerate((-5.5, 5.5)):
        a.disk("Sensor" + str(i), (469, y, 162.5), 3.6, 1, GOLD)
        a.disk(
            "Reference" if i else "Target/Pan",
            (469, y, 164.25),
            3.25,
            2.5,
            METAL if i else TEAL,
        )
    a.disk("LidArm", (572, 68, 214), 9, 144, METAL)
    a.box("LidBridge", (550, 68, 284), (52, 16, 9), BLUE)
    a.disk("RaisedCover", (528, 68, 273), 34, 14, METAL)
    a.save((469, -5.5, 165.5), (0, 0, 82))


if __name__ == "__main__":
    for build in (stirrer, xrd, fluorescence, furnace, spinner, calorimeter):
        build()
