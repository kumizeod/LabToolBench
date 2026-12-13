"""On-device reference tools. Box centres and full dimensions in world mm at seating."""

from pxr import Gf, UsdGeom as G, UsdPhysics as P, UsdShade as S

from labtool.pointer import finish, smooth

ROOT = "/World/ReferenceTool"
V = Gf.Vec3d


def boxes(key):
    # Each group travels as a single rigid tool or a single jaw attachment.
    if key == "I1":
        from build_probes import geometry

        for name, pos, size in geometry("H1"):
            yield 0, name, V(*pos) + V(505, 2, 187.1), size
    elif key == "I9":
        yield 0, "Rod", (520, -159, 209), (6, 270, 6)
        yield 0, "Grip", (520, -306, 231), (30, 24, 50)
    elif key == "I5":
        for side in (-1, 1):
            x = 322.74 + side * 45.74
            yield side, "Pad", (x, 105, 77.5), (6, 36, 5)
            yield side, "Leg", (x, 105, 105), (6, 36, 50)
            yield side, "Mount", (322.74 + side * 39.37, 105, 135), (18.74, 36, 10)
    elif key == "I8":
        for side in (-1, 1):
            yield side, "Pad", (460, 212 + side * 3, 145), (10, 4, 12)
            yield side, "Leg", (460, 212 + side * 3, 223), (10, 4, 144)
            yield side, "Mount", (460, 212 + side * 7, 300), (10, 12, 10)


def release(key, side, t):
    if key == "I9":
        return V(0, -12 * (1 - smooth(t, 0, 1)) - 242 * smooth(t, 5.4, 7.4), 0)
    if key == "I1":
        return V(
            0,
            1.9 * smooth(t, 5.8, 6.1),
            -3 * smooth(t, 5.4, 5.8) + 176 * smooth(t, 6.1, 7.5),
        )
    axis = V(1, 0, 0) if key == "I5" else V(0, 1, 0)
    return axis * (side * 4 * smooth(t, 5.4, 6)) + V(
        0, 0, (92 if key == "I5" else 165) * smooth(t, 6, 7.5)
    )


def tool(stage, key):
    moves = {}
    paint = finish(stage, "Tool", (0.94, 0.45, 0.055), (0.065, 0.025, 0))
    for side, name, pos, size in boxes(key):
        path = ROOT + "/" + {-1: "Left", 1: "Right", 0: "Probe"}[side]
        if side not in moves:
            moves[side] = G.Xform.Define(stage, path).AddTranslateOp()
        p = G.Cube.Define(stage, path + "/" + name)
        p.CreateSizeAttr(1)
        p.AddTranslateOp().Set(V(*pos) / 1000)
        p.AddScaleOp().Set(Gf.Vec3f(*size) / 1000)
        S.MaterialBindingAPI.Apply(p.GetPrim()).Bind(paint)
        P.CollisionAPI.Apply(p.GetPrim())
    return moves


def carrier(stage, tray):
    """Replace the solid proxy in this session with the authored visual's six boxes."""
    mesh = G.Mesh(tray.GetChild("Visual_plate_carrier_15_0"))
    points = mesh.GetPointsAttr().Get()
    if len(points) != 48:
        raise ValueError("Recheck plate carrier geometry")
    P.CollisionAPI(tray.GetChild("Proxy_plate_carrier_0")).CreateCollisionEnabledAttr(
        False
    )
    P.CollisionAPI(tray.GetChild("Proxy_carrier_label_0")).CreateCollisionEnabledAttr(
        False
    )
    frame = mesh.ComputeLocalToWorldTransform(0)
    for i in range(6):
        limits = Gf.Range3d()
        for pt in points[i * 8 : i * 8 + 8]:
            limits.UnionWith(frame.Transform(V(pt)))
        p = G.Cube.Define(stage, "/World/CarrierSupport/Block" + str(i))
        p.CreateSizeAttr(1)
        p.AddTranslateOp().Set(limits.GetMidpoint())
        p.AddScaleOp().Set(Gf.Vec3f(limits.GetSize()))
        p.MakeInvisible()
        P.CollisionAPI.Apply(p.GetPrim())
