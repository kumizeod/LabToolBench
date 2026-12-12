"""Verify the six inspection assemblies and all local texture dependencies."""
from pathlib import Path
import json
import numpy as np
from pxr import Usd, UsdGeom as G, UsdPhysics as P, UsdShade as S
from selection import INSPECTION

ROOT = Path(__file__).resolve().parent


def check():
    catalog = {a["id"]: a for a in json.loads((ROOT/"catalog.json").read_text(encoding="utf8"))}
    for key, name in INSPECTION.items():
        item = catalog[name]
        s = Usd.Stage.Open(str(ROOT / (name + ".usda")))
        device = s.GetPrimAtPath("/World/Stand/Device")
        nodes = list(Usd.PrimRange(device))
        joints = [P.Joint(p) for p in nodes if p.IsA(P.Joint)]
        bodies = [p for p in nodes if p.HasAPI(P.RigidBodyAPI)]
        assert len(joints) == item["j"] == len(bodies)-1, key
        assert all(P.RigidBodyAPI(p).GetKinematicEnabledAttr().Get() for p in bodies)
        xf = G.XformCache()
        for j in joints:
            assert not j.GetJointEnabledAttr().Get()
            centers = []
            for k in (0, 1):
                prim = j.GetPrim()
                path, = prim.GetRelationship(f"physics:body{k}").GetTargets()
                b = s.GetPrimAtPath(path)
                assert b in bodies
                point = prim.GetAttribute(f"physics:localPos{k}").Get()
                centers.append(xf.GetLocalToWorldTransform(b).Transform(point))
            assert np.allclose(*centers, atol=1e-5)
        for p in nodes:
            if p.IsA(S.Shader) and p.HasAttribute("inputs:file"):
                assert p.GetAttribute("inputs:file").Get().resolvedPath, p
        cache = G.BBoxCache(Usd.TimeCode.Default(), ["default", "guide"], False, True)
        def extent(prims):
            boxes = [cache.ComputeWorldBound(p).ComputeAlignedBox() for p in prims]
            lo = np.min([b.GetMin() for b in boxes], axis=0)
            hi = np.max([b.GetMax() for b in boxes], axis=0)
            assert abs(lo[2]) < .001 and np.all(lo >= [-.4,-.5,-.001]), (key,lo)
            assert hi[0] <= 1 and hi[1] <= .5 and np.all(hi>lo), (key,hi)
            return np.array([lo,hi])
        visual = extent(p for p in nodes if p.IsA(G.Mesh))
        proxy = extent(p for p in nodes if p.HasAPI(P.CollisionAPI))
        assert np.max(abs(visual-proxy)) < .003, (key,visual,proxy)
        print(key, len(joints), "locked joints, bounds and dependencies OK")


if __name__ == "__main__":
    check()
