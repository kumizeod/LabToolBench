"""Verify the composed workcells without an Isaac Sim installation."""
from pathlib import Path
from selection import STAND_XY
import json
import numpy as np
from pxr import Usd, UsdGeom as G, UsdPhysics as P, Gf

ROOT = Path(__file__).resolve().parent
TIME = Usd.TimeCode.Default()


def check(file):
    s = Usd.Stage.Open(str(file))
    assert s and G.GetStageMetersPerUnit(s) == 1 and G.GetStageUpAxis(s) == 'Z'
    arm = s.GetPrimAtPath('/World/FR3')
    assert arm.HasAPI(P.ArticulationRootAPI)
    bodies = [p for p in Usd.PrimRange(arm) if p.HasAPI(P.RigidBodyAPI)]
    joints = [p for p in Usd.PrimRange(arm) if p.IsA(P.Joint)]
    assert len(bodies) == 11 and len(joints) == 11
    assert sum(p.IsA(P.RevoluteJoint) for p in joints) == 7
    assert sum(p.IsA(P.PrismaticJoint) for p in joints) == 2
    assert s.GetPrimAtPath('/World/Overview').IsA(G.Camera)
    wc = G.XformCache(TIME)
    bbox = G.BBoxCache(TIME, ['default','render','proxy','guide'])
    def bounds(p):
        b = bbox.ComputeWorldBound(p).ComputeAlignedBox()
        return np.array([b.GetMin(), b.GetMax()])
    for body in bodies:
        assert any(p.HasAPI(P.CollisionAPI) for p in Usd.PrimRange(body))
        assert P.MassAPI(body).GetMassAttr().Get() > 0
        assert bounds(body)[0, 2] >= -1e-5
    for p in joints:
        joint = P.Joint(p)
        frames = []
        for i in (0, 1):
            targets = p.GetRelationship(f'physics:body{i}').GetTargets()
            if not targets:
                assert p.GetName() == 'base' and i == 0
                frames.append(Gf.Matrix4d(1))
                continue
            link = s.GetPrimAtPath(targets[0])
            assert link in bodies
            rot = p.GetAttribute(f'physics:localRot{i}').Get()
            pos = p.GetAttribute(f'physics:localPos{i}').Get()
            local = Gf.Matrix4d(1).SetRotate(Gf.Quatd(rot))
            local.SetTranslateOnly(Gf.Vec3d(pos))
            frames.append(local * wc.GetLocalToWorldTransform(link))
        actual = np.array(frames[1] * frames[0].GetInverse())
        expected = Gf.Matrix4d(1)
        if not p.IsA(P.FixedJoint):
            rev = p.IsA(P.RevoluteJoint)
            drive = P.DriveAPI(p, 'angular' if rev else 'linear')
            q = drive.GetTargetPositionAttr().Get()
            assert p.GetAttribute('physics:lowerLimit').Get() <= q <= p.GetAttribute('physics:upperLimit').Get()
            if rev:
                expected.SetRotate(Gf.Rotation(Gf.Vec3d(0,0,1),q))
            else:
                expected.SetTranslate(Gf.Vec3d(0,q,0))
        assert np.allclose(actual, np.array(expected),atol=1e-6), p.GetPath()
    if file.stem == 'D0':
        obstacles = [p for p in s.GetDefaultPrim().GetChildren()
                     if p.GetName().startswith(('Wall','Side','Button','Tool'))]
        assert len(obstacles) >= 7
    else:
        device = s.GetPrimAtPath('/World/Stand/Device')
        xf = wc.GetLocalToWorldTransform(device)
        assert np.allclose(xf.ExtractTranslation(),(*STAND_XY.get(file.stem,(.48,0)),0))
        assert np.allclose(xf.TransformDir((0,-1,0)),(-1,0,0))
        obstacles = [device]
    gaps = []
    for obj in obstacles:
        box = bounds(obj)
        assert np.all(np.isfinite(box)) and np.all(box[1] > box[0])
        for link in bodies:
            r = bounds(link)
            gaps.append(np.linalg.norm(np.maximum(0, np.maximum(box[0]-r[1], r[0]-box[1]))))
    assert min(gaps) > 0, file
    print(file.name, 'min. link AABB clearance (mm)', round(min(gaps)*1000,1))


if __name__ == '__main__':
    for name in [*json.loads((ROOT/'audit.json').read_text()), 'D0','preview']:
        check(ROOT / (name + '.usda'))
