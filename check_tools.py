"""Check full-stroke clearances for two hand-designed tools. No dynamics."""

from pathlib import Path
import json
import sys
import numpy as np
from pxr import Usd, UsdGeom as G, UsdPhysics as P
from fixtures import shape, GOLD

ROOT = Path(__file__).resolve().parent
BASE = "/World/Stand/Device"
TASKS = json.loads((ROOT / "tasks.json").read_text(encoding="utf8"))


def interval(cache, p, ancestor):
    box = cache.ComputeRelativeBound(p, ancestor).ComputeAlignedBox()
    return np.array([box.GetMin(), box.GetMax()]) * 1000


def check(t, write=False):
    filename = TASKS[t][0] + ".usda"
    stage = Usd.Stage.Open(str(ROOT / filename))
    stand = stage.GetPrimAtPath("/World/Stand")
    fixed = stage.GetPrimAtPath(BASE + "/base")
    cache = G.BBoxCache(Usd.TimeCode.Default(), ["default", "proxy"])
    shell = [interval(cache, p, stand) for p in fixed.GetChildren() if p.HasAPI(P.CollisionAPI)]
    targets = [
        interval(cache, stage.GetPrimAtPath(BASE + "/" + name), stand)
        for name in TASKS[t][1].split(" + ")
    ]
    if t == "T10":
        # Bridge underside z=164 mm, three unequal pins.
        top = 164
        tips = [(-82, 80), (-14, 88), (76, 82)]
        stroke = np.array([0, 0, -8])
        axis = 2
    else:
        top = 150
        tips = [(-92.5, 94), (67.5, 94)]
        stroke = np.array([14, 0, 0])
        axis = 0
    assert len(tips) == len(targets)
    geom = [
        ("Bridge", (0, -18, top + 6), (196, 24, 12)),
        ("Grip", (0, -18, top + 32), (36, 24, 40)),
    ]
    geom.extend(
        (f"Tip{i}", (x, -18, top - length / 2), (5, 5, length))
        for i, (x, length) in enumerate(tips)
    )
    with Usd.EditContext(stage, stage.GetSessionLayer()):
        path = "/World/Stand/ReferenceTool"
        tool = G.Xform.Define(stage, path).GetPrim()
        P.RigidBodyAPI.Apply(tool)
        P.MassAPI.Apply(tool).CreateMassAttr(
            sum(float(np.prod(size)) for _, _, size in geom) * 1.2e-6
        )
        for name, center, size in geom:
            shape(stage, path + "/" + name, center, size, GOLD)
    cache.Clear()
    clearance = float("inf")
    for name, _, _ in geom:
        b = interval(cache, tool.GetChild(name), stand)
        # Pure translation along one axis: this box includes every point over
        # the entire stroke. Cylinder bounds overestimate the actual solid.
        sweep = np.array([np.minimum(b[0], b[0] + stroke), np.maximum(b[1], b[1] + stroke)])
        for wall in shell:
            gap = max(np.maximum(wall[0] - sweep[1], sweep[0] - wall[1]))
            clearance = min(clearance, gap)
        for i, target in enumerate(targets):
            overlap = np.minimum(b[1], target[1]) - np.maximum(b[0], target[0])
            if name == f"Tip{i}":
                face = b[0, 2] - target[1, 2] if axis == 2 else target[0, 0] - b[1, 0]
                assert abs(face) < 0.001 and min(np.delete(overlap, axis)) > 4
            else:
                assert min(overlap) < -1
    assert clearance > 1, (t, clearance)
    print(
        t, "reference stroke vs. housing, minimum conservative gap (mm)", round(float(clearance), 2)
    )
    if write:
        # Export a separate layer for inspection at first contact. The original
        # task scene and benchmark initial state never include a ready-held tool.
        file = ROOT / "outputs" / (t + "-fit.usda")
        file.parent.mkdir(exist_ok=True)
        layer = stage.GetSessionLayer()
        with Usd.EditContext(stage, layer):
            root = G.Xform.Define(stage, "/World").GetPrim()
            layer.defaultPrim = root.GetName()
            G.SetStageMetersPerUnit(stage, 1)
            G.SetStageUpAxis(stage, "Z")
        layer.Export(str(file))
        preview = Usd.Stage.Open(str(file))
        preview.GetDefaultPrim().GetReferences().AddReference("../" + filename)
        preview.GetRootLayer().Save()
        assert (
            preview.GetPrimAtPath(path)
            and preview.GetPrimAtPath(BASE + "/base")
            and preview.GetPrimAtPath("/World/FR3")
        )
        print(file)


if __name__ == "__main__":
    for task in ("T10", "T11"):
        check(task, "--preview" in sys.argv)
