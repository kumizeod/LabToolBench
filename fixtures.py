"""Build original, passive optical instrument interface mock-ups. Dimensions in mm."""

from pathlib import Path
import json
from hashlib import sha256
from pxr import Usd, UsdGeom as G, UsdPhysics as P

ROOT = Path(__file__).resolve().parent
TASKS = json.loads((ROOT / "tasks.json").read_text(encoding="utf8"))
MODELS = {
    "T7": (
        "紫外可见分光光度计",
        "UV–Vis spectrophotometer",
        300,
        210,
        128,
        [(0, 58, 9)],
    ),
    "T8": ("旋光仪", "Polarimeter", 370, 158, 138, [(106, 12, 12)]),
    "T9": (
        "双通道光学比较仪",
        "Dual optical comparator",
        260,
        188,
        116,
        [(-59, 10, 10), (59, 10, 10)],
    ),
    "T10": (
        "荧光分光光度计",
        "Spectrofluorometer",
        310,
        240,
        140,
        [(-82, 10, 10), (-14, 10, 10), (76, 10, 10)],
    ),
    "T11": ("双单色仪", "Double monochromator", 380, 194, 126, [(-80, 38, 9), (80, 38, 9)]),
}
WHITE = (0.74, 0.79, 0.81)
INK = (0.034, 0.069, 0.105)
STEEL = (0.25, 0.33, 0.4)
GOLD = (0.98, 0.49, 0.11)
MINT = (0.055, 0.63, 0.56)
BASE = "/Root/base"


def m(vec):
    return tuple(x / 1000 for x in vec)


def body(s, path, xyz, mass, fixed=False):
    obj = G.Xform.Define(s, path)
    obj.AddTranslateOp().Set(m(xyz))
    P.RigidBodyAPI.Apply(obj.GetPrim()).CreateKinematicEnabledAttr(fixed)
    P.MassAPI.Apply(obj.GetPrim()).CreateMassAttr(mass)


def shape(s, path, xyz, size, color, axis=None):
    if axis:
        g = G.Cylinder.Define(s, path)
        g.CreateRadiusAttr(size[0] / 1000)
        g.CreateHeightAttr(size[1] / 1000)
        g.CreateAxisAttr(axis)
    else:
        g = G.Cube.Define(s, path)
        g.CreateSizeAttr(1)
        g.AddTranslateOp().Set(m(xyz))
        g.AddScaleOp().Set(m(size))
    if axis:
        g.AddTranslateOp().Set(m(xyz))
    g.CreateDisplayColorAttr([color])
    P.CollisionAPI.Apply(g.GetPrim())


def joint(s, name, xyz, axis, lo, hi, angular=False, spring=False):
    path = "/Root/" + name
    body(s, path, xyz, 0.012)
    kind = P.RevoluteJoint if angular else P.PrismaticJoint
    j = kind.Define(s, path + "_joint")
    j.CreateBody0Rel().SetTargets([BASE])
    j.CreateBody1Rel().SetTargets([path])
    j.CreateLocalPos0Attr(m(xyz))
    j.CreateLocalPos1Attr((0, 0, 0))
    j.CreateAxisAttr(axis)
    j.CreateLowerLimitAttr(lo if angular else lo / 1000)
    j.CreateUpperLimitAttr(hi if angular else hi / 1000)
    drive = P.DriveAPI.Apply(j.GetPrim(), "angular" if angular else "linear")
    drive.CreateTypeAttr("force")
    drive.CreateTargetPositionAttr(0)
    drive.CreateTargetVelocityAttr(0)
    drive.CreateStiffnessAttr(400 if spring else 0)
    drive.CreateDampingAttr(0.00001 if angular else 2)
    return path


def make(task):
    zh, en, w, d, h, ports = MODELS[task]
    ident, targets, kind, desc, _ = TASKS[task]
    s = Usd.Stage.CreateInMemory()
    G.SetStageMetersPerUnit(s, 1)
    G.SetStageUpAxis(s, "Z")
    s.SetDefaultPrim(G.Xform.Define(s, "/Root").GetPrim())
    body(s, BASE, (0, 0, 0), 4, True)

    def case(name, *args):
        shape(s, BASE + "/" + name, *args)

    floor = h - 82
    y = -18
    case("Bottom", (0, 0, floor / 2), (w, d, floor), STEEL)
    # Continuous shell around all ports. A solid web separates the twin wells.
    gap = ports[0][2]
    for label, lo, hi in [("Front", -d / 2, y - gap / 2), ("Rear", y + gap / 2, d / 2)]:
        case(label, (0, (lo + hi) / 2, h - 41), (w, hi - lo, 82), WHITE)
    lo = -w / 2
    for i, (x, width, _) in enumerate(ports + [(w / 2, 0, 0)]):
        hi = x - width / 2
        case("Web" + str(i), ((lo + hi) / 2, y, h - 41), (hi - lo, gap, 82), STEEL)
        lo = x + width / 2
    case("Fascia", (0, -d / 2 - 2, h - 41), (w - 12, 4, 62), INK)
    case("Screen", (-w * 0.19, -d / 2 - 5, h - 41), (w * 0.42, 2, 41), (0.06, 0.23, 0.29))
    for i in range(5):
        case(
            f"Bar{i}",
            (-w * 0.33 + i * w * 0.067, -d / 2 - 6.5, h - 48 + i * 3),
            (w * 0.04, 1, 7 + i * 4),
            MINT,
        )
    for i in range(3):
        case(
            f"Key{i}",
            (w * 0.16 + i * 25, -d / 2 - 6, h - 41),
            (8, 4),
            MINT if i == 2 else STEEL,
            "Y",
        )
    if task == "T7":
        case("OpticalBay", (0, 51, h + 12), (262, 81, 24), INK)
        case("Hatch", (-46, 51, h + 26), (146, 74, 4), STEEL)
        case("Stripe", (84, 51, h + 25), (8, 69, 2), MINT)
        p = joint(s, targets, (-15, y, h - 70), "X", 0, 32)
        shape(s, p + "/Lug", (0, 0, 0), (8, 6, 12), GOLD)
    elif task == "T8":
        for i, x in enumerate([-144, 144]):
            case(f"Pedestal{i}", (x, 39, h + 16), (42, 44, 32), STEEL)
        case("Optics", (0, 39, h + 56), (24, 332), INK, "X")
        for i, x in enumerate([-170, 170]):
            case(f"End{i}", (x, 39, h + 56), (27, 8), MINT, "X")
        p = joint(s, targets, (106, y, h - 73), "Z", 0, 60, angular=True)
        shape(s, p + "/Disk", (0, 0, 0), (5, 6), STEEL, "Z")
        for i, sign in enumerate([-1, 1]):
            shape(s, p + f"/Jaw{i}", (0, sign * 3, 6), (5, 1.6, 6), GOLD)
    elif task == "T10":
        case("Detector", (0, 65, h + 22), (250, 76, 44), INK)
        for i, (x, _, _) in enumerate(ports):
            case(f"Channel{i}", (x, 65, h + 49), (20, 10), [MINT, STEEL, GOLD][i], "Z")
            case(f"Aperture{i}", (x, 65, h + 56), (14, 4), INK, "Z")
            depth = [56, 64, 58][i]
            p = joint(s, targets.split(" + ")[i], (x, y, h - depth - 4), "Z", -8, 0, spring=True)
            shape(s, p + "/Pad", (0, 0, 0), (7, 7, 8), GOLD)
    elif task == "T11":
        case("Link", (0, 50, h + 22), (64, 35, 44), STEEL)
        for i, (x, _, _) in enumerate(ports):
            case(f"GratingBay{i}", (x, 50, h + 28), (110, 70, 56), INK)
            case(f"Cover{i}", (x, 50, h + 59), (107, 67, 6), STEEL)
            for k in range(5):
                case(f"Mark{i}_{k}", (x + 12 * k - 24, 50, h + 63), (3, 36, 2), MINT)
            p = joint(s, targets.split(" + ")[i], (x - 6, y, h - 70), "X", 0, 14, spring=True)
            shape(s, p + "/Lug", (0, 0, 0), (8, 6, 12), GOLD)
    elif task == "T9":
        for i, (x, _, _) in enumerate(ports):
            case(f"Column{i}", (x, 48, h + 34), (23, 68), INK, "Z")
            case(f"Collar{i}", (x, 48, h + 73), (25, 10), MINT, "Z")
            case(f"Lens{i}", (x, 48, h + 80), (17, 4), STEEL, "Z")
            p = joint(s, targets.split(" + ")[i], (x, y, h - 68), "Z", -8, 0, spring=True)
            shape(s, p + "/Pad", (0, 0, 0), (7, 7, 8), GOLD)
    path = ROOT / "fixtures" / (ident + ".usda")
    path.parent.mkdir(exist_ok=True)
    path.write_bytes((s.GetRootLayer().ExportToString().rstrip() + "\n").encode("utf8"))
    return dict(
        id=ident,
        zh=zh + "接口仿件",
        en=en + " interface mock-up",
        cat="光学仪器机械仿件",
        src="LabToolBench",
        maker="LabToolBench",
        model="合成接口",
        j=len(ports),
        path=path.relative_to(ROOT).as_posix(),
        url=ident + ".usda",
        note=task + " " + desc,
        license="Project terms",
        sha256=sha256(path.read_bytes()).hexdigest(),
        components=targets.split(" + "),
    )


if __name__ == "__main__":
    catalog = ROOT / "catalog.json"
    items = [
        a for a in json.loads(catalog.read_text(encoding="utf8")) if a["src"] != "LabToolBench"
    ]
    items.extend(make(t) for t in MODELS)
    data = json.dumps(items, ensure_ascii=False, indent=2)
    catalog.write_text(data + "\n", encoding="utf8")
    index = ROOT / "LabAssets.html"
    html = index.read_text(encoding="utf8")
    start = html.index("const data=") + len("const data=")
    end = html.index(", $=id=>", start)
    index.write_text(html[:start] + data + html[end:], encoding="utf8")
