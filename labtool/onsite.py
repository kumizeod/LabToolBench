"""Single-action illustrations in the instrument's own coordinates.

The Kit timeline stays stopped. Only the session layer receives edits.
"""

from pxr import Gf
from pxr import UsdGeom as G
from pxr import UsdShade as S

from labtool import assist
from labtool.framing import corners, fit
from labtool.instruments import GUIDES
from labtool.pointer import V, finish, pointer, shift, smooth

DEVICE = "/World/Stand/Device/"


def turn(pivot, axis, angle):
    return (
        shift(-pivot) * Gf.Matrix4d().SetRotate(Gf.Rotation(axis, angle)) * shift(pivot)
    )


def mover(prim):
    # Preserve the initial parent and local frame, including non-uniform scale.
    world = G.Xformable(prim).ComputeLocalToWorldTransform(0)
    inverse = G.Xformable(prim.GetParent()).ComputeLocalToWorldTransform(0).GetInverse()
    attr = G.Xformable(prim).MakeMatrixXform()
    return lambda delta: attr.Set(world * delta * inverse)


class Instrument:
    def __init__(self, stage, key):
        self.key = key
        stage.SetEditTarget(stage.GetSessionLayer())
        get = stage.GetPrimAtPath
        device = lambda name: get(DEVICE + name)
        # Remove obsolete tray, index and arrow overlays before framing.
        old = get("/World/Guide")
        if old:
            for p in list(old.GetChildren()):
                if p.IsA(G.Gprim):
                    G.Imageable(p).MakeInvisible()
        self.parts = []
        self.delta = V(0)
        self.color = finish(
            stage, "ActivePart", (0.012, 0.52, 0.44), (0.005, 0.15, 0.1)
        )

        def track(p):
            if not p:
                raise ValueError("Missing instrument part " + key)
            S.MaterialBindingAPI.Apply(p).Bind(
                self.color, S.Tokens.strongerThanDescendants
            )
            self.parts.append(p)

        if key == "I1":
            # The FTIR source does not model a film holder. Use only the installed
            # holder in the optical bay. No tabletop supply rack is shown.
            get("/World/Exchange/Supply").SetActive(False)
            for name in ("FrontTop", "LFront", "RFront", "L"):
                G.Imageable(get("/World/Exchange/Beam/" + name)).MakeInvisible()
            sample = get("/World/Exchange/B")
            sample.GetAttribute("xformOp:translate").Set(V(0.505, 0, 0.1571))
            track(sample)
            self.tip = V(0.505, 0, 0.1952)
            self.delta = V(0, 0, 0.175)
        elif key == "I3":
            lid = device("clear_lid")
            G.Imageable(lid).MakeVisible()
            mover(lid)(turn(V(0.61594, 0, 0.1125), V(0, 1, 0), 95))
            track(device("heating_block_1"))
            self.tip = V(0.471, 0, 0.095)
            self.delta = V(0, 0, 0.112)
        elif key == "I4":
            # The slide is new. The stage, spring and its pivot are authored parts.
            slide = G.Cube.Define(stage, DEVICE + "ReferenceSlide")
            slide.CreateSizeAttr(1)
            parent = G.Xformable(
                device("stage_x_slide").GetParent()
            ).ComputeLocalToWorldTransform(0)
            slide.AddTransformOp().Set(
                Gf.Matrix4d().SetScale(V(0.025, 0.075, 0.00248))
                * shift(V(0.480, 0.0005, 0.19361))
                * parent.GetInverse()
            )
            track(slide.GetPrim())
            self.clip = mover(device("spring_slide_clip"))
            self.tip = V(0.4675, 0.026, 0.19485)
            self.delta = V(-0.121, 0, 0)
        elif key == "I5":
            # Start at the carrier's actual -185 mm joint limit. Move only
            # plate + wells relative to the carrier, including collision proxies.
            tray = device("plate_carrier")
            mover(tray)(shift(V(-0.185, 0, 0)))
            assist.carrier(stage, tray)
            for p in tray.GetChildren():
                if p.GetName().startswith(("Visual_microplate_", "Proxy_microplate_")):
                    track(p)
            if len(self.parts) != 4:
                raise ValueError("Incomplete plate")
            self.tip = V(0.32274, 0.105, 0.0812)
            self.delta = V(0, 0, 0.146)
        elif key in ("I6", "I7", "I8", "I9", "I10", "I11"):
            target = device("Interaction/Target")
            track(target)
            self.tip = V(target.GetAttribute("guide:tip").Get()) / 1000
            self.delta = V(target.GetAttribute("guide:travel").Get()) / 1000
            if key == "I8":
                mover(device("sample_lid"))(turn(V(0.575, 0.26, 0.269), V(0, 1, 0), 90))
            if key == "I7":
                mover(device("door"))(turn(V(0.543, -0.275, 0.402), V(0, 0, 1), 90))
        else:
            raise ValueError(key)
        self.outward = key in ("I3", "I6")
        self.tools = assist.tool(stage, key)
        self.moves = [mover(p) for p in self.parts]
        points = []
        for t in (0, 3, 5.4, 6, 7.5):
            self.position(t)
            points.extend(corners(stage, "/World/Stand"))
            if self.tools:
                points.extend(corners(stage, assist.ROOT))
            if key == "I1":
                points.extend(corners(stage, "/World/Exchange"))
        camera = fit(stage, key, points).GetLocalTransformation()
        self.eye = camera.ExtractTranslation()
        self.instrument_view = True
        size = dict(
            I1=0.069,
            I3=0.039,
            I4=0.042,
            I5=0.067,
            I6=0.043,
            I7=0.071,
            I8=0.071,
            I9=0.053,
            I10=0.044,
            I11=0.033,
        )[key]
        self.cursor = pointer(stage, size)
        self.orient = (
            Gf.Matrix4d().SetRotate(Gf.Rotation(V(1, 0, 0), -38))
            * Gf.Matrix4d().SetRotate(Gf.Rotation(V(0, 0, 1), -110))
            * Gf.Matrix4d(camera.ExtractRotationMatrix(), V(0))
        )
        self.readout = GUIDES[key][-1]
        self.update(0)

    def position(self, t):
        u = smooth(t, 1, 5.4)
        if self.key == "I4":
            # Hold the clip open during insertion. Return to the edge of the
            # 75 mm slide, not the empty-stage stop.
            angle = -40 + 17.18 * smooth(t, 5.4, 6.4)
            self.clip(turn(V(0.502, 0.052, 0.1955), V(0, 0, 1), angle))
        offset = self.delta * (u if self.outward else 1 - u)
        for move in self.moves:
            move(shift(offset))
        for side, attr in self.tools.items():
            attr.Set(offset + assist.release(self.key, side, t) / 1000)
        return self.tip + offset

    def update(self, t):
        # Move the cursor along its projection ray to avoid occlusion by
        # the rim. The projected tip stays on the actual moving part.
        target = self.position(t)
        fraction = 0.72 if self.instrument_view else 1.0
        self.cursor.Set(
            self.orient
            * Gf.Matrix4d().SetScale(fraction)
            * shift(self.eye * (1 - fraction) + target * fraction)
        )
        return self.readout
