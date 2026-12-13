"""Run after unpack.py with usd-core, without launching Kit."""
import json
from pathlib import Path
from pxr import Usd, UsdGeom as G, Gf
from labtool.pointer import Illustration, DURATION

root = Path(__file__).resolve().parent
tasks = json.loads((root / "tasks.json").read_text())
now = Usd.TimeCode.Default()


def world(p):
    return G.Xformable(p).ComputeLocalToWorldTransform(now)


for i in range(1, 7):
    key = f"T{i}"
    asset, target, kind, *_ = tasks[key]
    stage = Usd.Stage.Open(str(root / (asset + ".usda")))
    get = stage.GetPrimAtPath
    hand = get("/World/FR3/fr3_link7")
    rest = world(hand)
    demo = Illustration(stage, key, target)
    pointer = get("/World/Guide/Pointer")
    local = demo.start.GetInverse().Transform(demo.touch)
    demo.update(5)
    final = world(demo.body)
    assert not Gf.IsClose(final, demo.start, 1e-5)
    if kind == "place":
        bottom = min((demo.start.GetInverse()*final).Transform(v)[2] for v in demo.vertices)
        assert abs(bottom - .01) < 1e-5
    else:
        assert (final.Transform(demo.start.GetInverse().Transform(demo.center))-demo.center).GetLength() < 1e-6
    for frame in range(int(60*DURATION)):
        t = frame/60
        demo.update(t)
        assert world(hand) == rest
        pose = world(demo.body)
        gap = (pose.Transform(local) - world(pointer).ExtractTranslation()).GetLength()
        if 1.22 <= t <= 5.15:
            assert gap < 1e-6
        if t >= 6:
            assert gap > .005 and Gf.IsClose(pose, final, 1e-6)
    demo.update(0)
    assert Gf.IsClose(world(demo.body), demo.start, 1e-6)
    assert not stage.GetRootLayer().dirty
    print(key, "OK")

from labtool.pointer import AccessDemo
from labtool.operations import EXTRA, GOALS
from pxr import UsdPhysics

assert len(GOALS) == 16
for key, asset in EXTRA.items():
    stage = Usd.Stage.Open(str(root / (asset + ".usda")))
    get = stage.GetPrimAtPath
    hand = get("/World/FR3/fr3_link7")
    rest = world(hand)
    demo = AccessDemo(stage, key)
    local = demo.start.GetInverse().Transform(demo.touch)
    pointer = get("/World/Guide/Pointer")
    assert not stage.GetCompositionErrors()
    for frame in range(int(60*DURATION)):
        t = frame/60
        demo.update(t)
        pose = world(demo.body)
        assert world(hand) == rest
        gap = (pose.Transform(local) - world(pointer).ExtractTranslation()).GetLength()
        if 1.22 <= t <= 5.15:
            assert gap < 1e-6
        if 3 <= t <= 3.4:
            assert not Gf.IsClose(pose, demo.start, 1e-5)
        if t >= 6:
            assert gap > .002 and Gf.IsClose(pose, demo.start, 1e-6)
    assert not stage.GetRootLayer().dirty
    assert not get("/World/Guide/Pointer").HasAPI(UsdPhysics.CollisionAPI)
    print(key, "OK")
