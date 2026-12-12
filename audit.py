from pathlib import Path
from pxr import Usd, UsdPhysics as P, UsdGeom
import json

result = {}
for item in json.loads(
    Path(__file__).with_name("catalog.json").read_text(encoding="utf8")
):
    f = Path(__file__).parent / item["path"]
    if not f.is_file():
        raise SystemExit("Run python unpack.py first")
    assert f.stem == item["id"] and f.stem not in result
    s = Usd.Stage.Open(str(f))
    assert s and s.GetDefaultPrim()
    d = result[f.stem] = dict(
        root=f.relative_to(Path(__file__).parent).as_posix(),
        metersPerUnit=UsdGeom.GetStageMetersPerUnit(s),
        up=str(UsdGeom.GetStageUpAxis(s)),
        bodies=[],
        joints=[],
        colliders=[],
    )
    for p in s.Traverse():
        if p.HasAPI(P.RigidBodyAPI):
            d["bodies"].append(str(p.GetPath()))
        if p.IsA(P.Joint):
            d["joints"].append(
                dict(
                    path=str(p.GetPath()),
                    type=p.GetTypeName(),
                    targets=[str(t) for t in P.Joint(p).GetBody1Rel().GetTargets()],
                )
            )
        if p.HasAPI(P.CollisionAPI):
            d["colliders"].append(str(p.GetPath()))
    print(
        f.stem,
        len(d["joints"]),
        len(d["colliders"]),
        [b.split("/")[-1] for b in d["bodies"]],
    )

Path(__file__).with_name("audit.json").write_text(json.dumps(result, indent=2))
