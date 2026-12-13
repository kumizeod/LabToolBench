"""Offline workstation checks for the unscored, on-instrument illustrations."""

from pathlib import Path

from pxr import Usd
from pxr import UsdGeom as G

from labtool.exchange_score import beam_clear
from labtool.framing import PATH, corners
from labtool.instruments import GUIDES, scene_path
from labtool.onsite import DEVICE, Instrument, V

ROOT = Path(__file__).resolve().parent


def check(key, scene):
    stage = Usd.Stage.Open(str(scene_path(scene)))
    assert not stage.GetCompositionErrors()
    get = stage.GetPrimAtPath
    assert not get("/World/Bench")
    assert (ROOT / "labtool" / "cards_zh" / (key + ".png")).is_file()
    arm = G.Xformable(get("/World/FR3/fr3_link7"))
    rest = arm.ComputeLocalToWorldTransform(0)
    animation = Instrument(stage, key)
    camera = G.Camera(get(PATH))
    f = camera.GetCamera(0).frustum
    proj = f.ComputeViewMatrix() * f.ComputeProjectionMatrix()
    pointer = G.Mesh(get("/World/Guide/Pointer/Arrow"))
    points = pointer.GetPointsAttr().Get()

    def bounds(path):
        a = corners(stage, path)
        return a[0] * 1000, a[-1] * 1000

    def inside(v):
        x, y, z = proj.Transform(v)
        assert max(abs(x), abs(y)) < 0.95 and abs(z) < 1, (key, x, y)

    def close(x, y):
        assert abs(x - y) < 0.025, (key, x, y)

    def clip_y():
        mesh = G.Mesh(get(DEVICE + "spring_slide_clip/Visual"))
        w = mesh.ComputeLocalToWorldTransform(0)
        return min(w.Transform(V(v))[1] for v in mesh.GetPointsAttr().Get()) * 1000

    def combined():
        a = [bounds(p.GetPath()) for p in animation.parts]
        return [
            V(*(fn(v[i][j] for v in a) for j in range(3)))
            for i, fn in enumerate((min, max))
        ]

    initial = combined()
    if key == "I4":
        assert clip_y() > initial[1][1]
    for i in range(241):
        animation.update(i / 30)
        assert arm.ComputeLocalToWorldTransform(0) == rest
        world = pointer.ComputeLocalToWorldTransform(0)
        for v in points:
            inside(world.Transform(v))
        if i % 10 == 0:
            for p in corners(stage, "/World/Stand"):
                inside(p)
            for part in animation.parts:
                for p in corners(stage, part.GetPath()):
                    inside(p)
            a, b = combined()
            target = (
                animation.tip * 1000
                + (a - initial[0])
                + (V(0) if animation.outward else animation.delta * 1000)
            )
            assert all(a[j] - 0.05 <= target[j] <= b[j] + 0.05 for j in range(3))
            assert (
                max(
                    abs(u)
                    for u in (
                        proj.Transform(target / 1000)
                        - proj.Transform(world.Transform(V(0)))
                    )[:2]
                )
                < 1e-5
            )
    lo, hi = combined()
    if key == "I1":
        assert not get("/World/Exchange/Supply").IsActive()
        close(lo[2], bounds("/World/Exchange/Beam/Floor")[1][2])
        xf = G.Xformable(animation.parts[0]).ComputeLocalToWorldTransform(0)
        assert beam_clear((xf.ExtractTranslation() * 1000, xf.ExtractRotationMatrix()))
    elif key == "I3":
        neighbor = bounds(DEVICE + "heating_block_2")
        assert 0 < neighbor[0][0] - hi[0] < 3
        assert initial[0][2] < neighbor[1][2] < lo[2]
        close(neighbor[1][2], 95)
    elif key == "I4":
        close(clip_y(), hi[1])
        close((lo[0] + hi[0]) / 2, 480)
        assert hi[2] < bounds(DEVICE + "revolving_nosepiece")[0][2]
    elif key == "I5":
        tray = bounds(DEVICE + "plate_carrier/Proxy_plate_carrier_0")
        for j in (0, 1):
            close((lo[j] + hi[j]) / 2, (tray[0][j] + tray[1][j]) / 2)
            assert tray[0][j] < lo[j] < hi[j] < tray[1][j]
        close(lo[2], 66)
        assert initial[0][2] > tray[1][2]
    else:
        part = DEVICE + "Interaction/"
        fixed = lambda name: bounds(part + name)
        start, end = initial
        if key == "I6":
            close(start[2], fixed("GlassBottom")[1][2])
            assert lo[2] > fixed("Lip")[1][2]
            close(lo[0], start[0])
        elif key == "I7":
            seat = bounds(DEVICE + "sample_holder/Proxy_sample_holder_1")
            close(start[2], seat[1][2])
            assert start[0] > 672.5 and end[0] < 690 and start[1] > -21 and end[1] < 21
            assert lo[2] > bounds(DEVICE + "sample_holder")[1][2] and hi[2] < 612
        elif key == "I8":
            close(start[2], fixed("Sill")[1][2])
            close(
                fixed("Pedestal")[0][2],
                bounds(DEVICE + "base/Visual_chamber_floor_25_0")[1][2],
            )
            # Emission aperture centred at X=460 and Z=136 in the original device.
            assert start[0] < 460 < end[0] and start[2] < 136 < end[2]
            assert start[1] > fixed("Lip00")[1][1] and end[1] < fixed("Lip01")[0][1]
            assert lo[2] > bounds(DEVICE + "base")[1][2]
        elif key == "I9":
            assert start[1] < 0 < end[1] and hi[1] < fixed("Quartz")[0][1]
            close(lo[2], start[2])
            close(hi[0], end[0])
        elif key == "I10":
            chuck = fixed("VacuumSeal")
            close(lo[2], chuck[1][2])
            for j in (0, 1):
                close(lo[j] + hi[j], chuck[0][j] + chuck[1][j])
            assert start[2] > fixed("Gasket")[1][2]
        elif key == "I11":
            close(start[2], fixed("Sensor0")[1][2])
            close(fixed("Reference")[0][2], fixed("Sensor1")[1][2])
            assert end[1] < fixed("Reference")[0][1] and lo[2] > fixed("TopBezel")[1][2]
        else:
            raise AssertionError(key)
    assert not stage.GetRootLayer().dirty
    print(key, "on-device endpoint and camera OK (kinematic preview only)")


if __name__ == "__main__":
    assert len(GUIDES) == 10 and "I2" not in GUIDES
    for key, (scene, *_) in GUIDES.items():
        check(key, scene)
