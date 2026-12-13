"""Restricted geometry checks for on-instrument previews, not policy trials."""

import math
from itertools import product, combinations

import numpy as np
from pxr import Gf, Usd
from pxr import UsdGeom as G
from pxr import UsdPhysics as P

from check_hard import metrics
from labtool.framing import corners
from labtool.instruments import GUIDES, scene_path
from labtool.onsite import DEVICE, Instrument


def palm_bound(s):
    """Certify a ball in a subset of the palm convex hull and bound fingertip reach."""
    palm = s.GetPrimAtPath("/World/FR3/fr3_hand/collision_0")
    assert palm.GetAttribute("physics:approximation").Get() == "convexHull"
    assert P.CollisionAPI(palm).GetCollisionEnabledAttr().Get()
    mesh = G.Mesh(palm)
    xf = mesh.GetLocalTransformation()
    pts = np.array([xf.Transform(v) for v in mesh.GetPointsAttr().Get()]) * 1000
    dirs = np.array(list(product((-1, 0, 1), repeat=3)))
    pts = pts[np.unique((dirs @ pts.T).argmax(axis=1))] - [0, 0, 20]
    assert np.linalg.matrix_rank(pts - pts[0]) == 3
    # Every supporting plane through a non-collinear triple bounds the same ball.
    distances = []
    for a, b, c in combinations(pts, 3):
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-7:
            continue
        n /= np.linalg.norm(n)
        projections = pts @ n
        if min(projections) >= a @ n - 1e-7 or max(projections) <= a @ n + 1e-7:
            distances.append(
                max(projections)
                if max(projections) <= a @ n + 1e-7
                else -min(projections)
            )
    assert len(distances) >= 4 and min(distances) > 20
    for i in (1, 2):
        j = s.GetPrimAtPath("/World/FR3/Joints/fr3_finger_joint" + str(i))
        assert np.allclose(j.GetAttribute("physics:localPos0").Get(), [0, 0, 0.0584])
        assert np.allclose(j.GetAttribute("physics:localPos1").Get(), [0, 0, 0])
        assert j.GetAttribute("physics:lowerLimit").Get() == 0
        assert j.GetAttribute("physics:upperLimit").Get() <= 0.04
    reach = 0
    for side in ("left", "right"):
        for i in range(4):
            part = G.Cube(s.GetPrimAtPath(f"/World/FR3/fr3_{side}finger/collision_{i}"))
            for corner in product((-0.5, 0.5), repeat=3):
                v = part.GetLocalTransformation().Transform(
                    Gf.Vec3d(*corner) * part.GetSizeAttr().Get()
                )
                reach = max(reach, 38.4 + 40 + v.GetLength() * 1000)
    return reach


def channel(stage, guide, mesh_name, axis, cross, a, b, stock, min_radius):
    """Verify that the generated straight section really is a closed polygonal bore.
    Only the ring wall matters, not the drawing opacity or a silhouette.
    """
    mesh = G.Mesh(stage.GetPrimAtPath(DEVICE + "Interaction/" + mesh_name))
    assert mesh.GetPrim().HasAPI(P.CollisionAPI)
    assert P.CollisionAPI(mesh).GetCollisionEnabledAttr().Get()
    xf = np.array(mesh.ComputeLocalToWorldTransform(0))
    pts = 1000 * (np.array(mesh.GetPointsAttr().Get()) @ xf[:3, :3] + xf[3, :3])
    xy = np.delete(pts, axis, axis=1) - cross
    r = np.linalg.norm(xy, axis=1)
    at_radius = np.isclose(r, min_radius, atol=0.001)
    wall = set()
    faces = mesh.GetFaceVertexIndicesAttr().Get()
    offset = 0
    for count in mesh.GetFaceVertexCountsAttr().Get():
        ids = list(faces[offset : offset + count])
        offset += count
        if not at_radius[ids].all():
            continue
        ends = pts[ids, axis]
        if min(ends) > a + 0.001 or max(ends) < b - 0.001:
            continue
        angles = np.arctan2(xy[ids, 1], xy[ids, 0]) * 36 / math.pi
        rounded = angles.round().astype(int)
        assert np.max(abs(angles - rounded)) < 0.001
        pair = tuple(sorted(set(rounded % 72)))
        assert len(pair) == 2
        for k in pair:
            ring_end = ends[rounded % 72 == k]
            assert min(ring_end) <= a + 0.001 and max(ring_end) >= b - 0.001
        wall.add(pair)
    assert wall == {tuple(sorted([j, (j + 1) % 72])) for j in range(72)}
    travel = guide.delta * 1000
    assert all(abs(travel[j]) < 1e-5 for j in range(3) if j != axis)
    # The circumscribed radius bounds the target. The inscribed one bounds
    # the free space between vertices of the tube's faceted wall.
    clearance = min_radius * math.cos(math.pi / 72) - stock
    assert clearance > 0.01
    if guide.key == "I9":
        reach = palm_bound(stage)
        assert min_radius < 20 and clearance > 3
        assert (b - a) / 2 - 24 > reach + 40
        print(
            "I9 palm ball diameter 40 mm vs bore 32 mm, finger reach bound",
            round(reach, 2),
            "mm. Boat radial margin",
            round(clearance, 2),
            "mm",
        )
        return
    hands = metrics(stage)
    diameter = max(t[0] for t in hands)
    ball = min(t[1] for t in hands)

    def excluded(length, width):
        return length > diameter + 0.1 and width < ball - 0.1

    assert excluded(b - a, 2 * min_radius)
    assert not excluded(50, 2 * min_radius) and not excluded(b - a, 16)
    print(
        guide.key,
        "bore length / diameter",
        b - a,
        2 * min_radius,
        "mm, ideal radial clearance",
        round(clearance, 3),
        "mm. Finger passage excluded.",
    )


def check(key):
    s = Usd.Stage.Open(str(scene_path(GUIDES[key][0])))
    assert not s.GetCompositionErrors()
    g = Instrument(s, key)

    def bounds(path):
        pts = np.array(corners(s, DEVICE + path)) * 1000
        return pts.min(axis=0), pts.max(axis=0)

    g.position(0 if g.outward else 8)

    jaw = (
        sum(
            s.GetPrimAtPath("/World/FR3/Joints/fr3_finger_joint" + str(i))
            .GetAttribute("physics:upperLimit")
            .Get()
            for i in (1, 2)
        )
        * 1000
    )
    assert abs(jaw - 80) < 0.001
    # Restricted baseline: overhead TCP centred on the object, grasp held
    # down to the seat. A centred drop from above is a separate control.
    if key == "I5":
        low, high = bounds("plate_carrier/Proxy_microplate_0")
        assert min((high - low)[:2]) > jaw
        print(
            "I5 centred pinch: minimum width",
            round(min((high - low)[:2]), 2),
            "mm vs 80 mm stroke",
        )
        return
    if key in ("I1", "I8"):
        palm_bound(s)
        tcp = G.Xformable(s.GetPrimAtPath("/World/FR3/fr3_hand/fr3_hand_tcp"))
        ztcp = tcp.GetLocalTransformation().ExtractTranslation()[2] * 1000
        assert abs(ztcp - 103.4) < 0.01
        if key == "I1":
            # The 20 mm inscribed palm ball intersects the rear wall throughout
            # the TCP height interval. Worst distance is attained at an endpoint.
            wall = s.GetPrimAtPath("/World/Exchange/Beam/RearTop")
            assert P.CollisionAPI(wall).GetCollisionEnabledAttr().Get()
            a, *_, b = np.array(corners(s, wall.GetPath())) * 1000
            lo, *_, hi = np.array(corners(s, "/World/Exchange/B")) * 1000
            for h in [lo[2], hi[2]]:
                center = np.array([505, 0, h + ztcp - 20])
                assert np.linalg.norm(center - np.clip(center, a, b)) < 20
            print("I1 centred vertical pinch intersects the beam holder at seating")
            return
        # In either down-facing yaw one palm vertex stays inside this box for
        # the entire interval of TCP heights. Check both endpoints with the same vertex.
        low, high = bounds("Interaction/Target")
        top = "base/Proxy_top_right_0"
        assert (
            P.CollisionAPI(s.GetPrimAtPath(DEVICE + top))
            .GetCollisionEnabledAttr()
            .Get()
        )
        a, b = bounds(top)
        mesh = G.Mesh(s.GetPrimAtPath("/World/FR3/fr3_hand/collision_0"))
        pts = (
            np.array(
                [
                    mesh.GetLocalTransformation().Transform(v)
                    for v in mesh.GetPointsAttr().Get()
                ]
            )
            * 1000
        )
        for sign in (-1, 1):
            xyz = pts * [sign, -sign, -1] + [460, 212, ztcp]
            assert np.any(
                np.all(
                    (xyz + [0, 0, low[2]] > a + 0.1)
                    & (xyz + [0, 0, high[2]] < b - 0.1),
                    axis=1,
                )
            )
        print("I8 centred vertical pinch intersects the top housing at seating")
    low, high = bounds("Interaction/Target")
    span = high - low
    if key == "I6":
        assert high[2] < 222 and np.allclose((low + high)[:2] / 2, [486, 0])
        channel(s, g, "Flask", 2, [486, 0], 222, 308, np.linalg.norm(span[:2] / 2), 7)
    elif key == "I7":
        assert low[0] > bounds("sample_holder/Proxy_sample_holder_4")[1][0]
        assert high[0] < bounds("sample_holder/Proxy_sample_holder_0")[0][0]
        assert high[2] < bounds("sample_holder/Proxy_sample_holder_2")[1][2]
        print(key, "recessed below rim. Test edge tilt and sliding.")
    elif key == "I8":
        gap = bounds("Interaction/Lip01")[0][1] - bounds("Interaction/Lip00")[1][1]
        assert 2.99 < gap - span[1] < 3.01 and gap < min(t[1] for t in metrics(s))
        print(
            key, "guide gap", round(gap, 2), "mm. Exposed centre still needs testing."
        )
    elif key == "I9":
        depth = min(low[1] + 258, 258 - high[1])
        assert depth > 233
        assert abs((low[0] + high[0]) / 2 - 520) < 0.001
        stock = math.hypot(span[0] / 2, max(abs(low[2] - 214), abs(high[2] - 214)))
        channel(s, g, "Quartz", 1, [520, 214], -258, 258, stock, 16)
    elif key == "I10":
        assert span[0] > jaw and abs(span[2] - 0.5) < 0.001
        print(key, "diameter exceeds stroke. Edge grips not excluded.")
    else:
        # A centred straight pinch requires room for two full pads beside the pan.
        m = G.Mesh(s.GetPrimAtPath(DEVICE + "Interaction/CellWall"))
        xy = np.array(m.GetPointsAttr().Get())[:, :2] * 1000 - [469, 0]
        bore = 2 * np.linalg.norm(xy, axis=1).min()
        link = s.GetPrimAtPath("/World/FR3/fr3_leftfinger/collision_3")
        tip = (
            1000
            * G.Cube(link).GetSizeAttr().Get()
            * np.linalg.norm(
                np.array(G.Xformable(link).GetLocalTransformation())[1, :3]
            )
        )
        assert bore < span[0] + 2 * tip
        print(
            key,
            "straight pinch span",
            round(span[0] + 2 * tip, 2),
            "vs bore",
            round(bore, 2),
            "mm. Angled tips not excluded.",
        )


if __name__ == "__main__":
    for k in (1, 5, *range(6, 12)):
        check("I" + str(k))
