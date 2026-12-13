"""Check the six composed scenes without launching Isaac Sim."""
import json
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade

root = Path(__file__).resolve().parent
tasks = json.loads((root / "tasks.json").read_text())
for i in range(1, 7):
    key = f"T{i}"
    name, target, kind, *_ = tasks[key]
    stage = Usd.Stage.Open(str(root / (name + ".usda")))
    assert not stage.GetCompositionErrors()
    get = stage.GetPrimAtPath
    assert get("/World/FR3") and get("/World/Guide/Detail")
    visual = get("/World/Stand/Device/" + target + "/Visual")
    assert UsdShade.MaterialBindingAPI(visual).ComputeBoundMaterial()[0].GetPath() == "/World/Guide/GoalTeal"
    assert get("/World/Guide/" + ("Turn" if kind == "rotate" else "Down"))
    for p in Usd.PrimRange(get("/World/Guide")):
        assert not p.HasAPI(UsdPhysics.CollisionAPI) and not p.HasAPI(UsdPhysics.RigidBodyAPI)
    stage.MuteLayer(str(root / "guides/marks" / (key + ".usda")))
    assert not get("/World/Guide") and visual and get("/World/FR3")
    assert not stage.GetCompositionErrors()
    print(key, "OK")
