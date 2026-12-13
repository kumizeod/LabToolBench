"""Kinematic cutaways of the H2-H5 calibration modules. No physics stepping."""

import math

from pxr import Gf
from pxr import UsdGeom as G

from labtool.hard import PARTS
from labtool.pointer import V, pointer, shift, smooth


class Motion:
    def __init__(self, stage, key):
        self.key = key
        self.get = stage.GetPrimAtPath
        stage.SetEditTarget(stage.GetSessionLayer())
        self.base = G.Xformable(self.get("/World/Bench")).ComputeLocalToWorldTransform(
            0
        )
        # Remove the foreground from the drawing only. Its collision API stays active.
        for name in ("YMinus", "XPlus", "XMinus", "YPlus"):
            p = self.get("/World/Bench/Sleeve/" + name)
            if p and p.IsActive():
                if name in (("YPlus", "XPlus") if key == "H5" else ("YMinus", "XPlus")):
                    G.Imageable(p).MakeInvisible()
                else:
                    G.Cube(p).CreateDisplayOpacityAttr().Set([0.12])
        camera = G.Camera(self.get("/World/Guide/Detail")).GetLocalTransformation()
        self.size = {"H2": 0.014, "H3": 0.009, "H4": 0.009, "H5": 0.008}[key]
        self.cursor = pointer(stage, self.size)
        self.orient = (
            Gf.Matrix4d().SetRotate(Gf.Rotation(V(1, 0, 0), -30))
            * Gf.Matrix4d().SetRotate(Gf.Rotation(V(0, 0, 1), -34))
            * Gf.Matrix4d(camera.ExtractRotationMatrix(), V(0))
        )
        self.update(0)

    def update(self, t):
        k = self.key
        u = smooth(t, 1.3, 4.9)
        tips = []
        q = []
        for i, (name, origin, axis, lo, hi, goal) in enumerate(PARTS[k]):
            body = self.get("/World/Bench/" + name)
            xyz = V(*origin)
            if k == "H3":
                body.GetAttribute("xformOp:rotateZ").Set(u * goal)
                q.append(u * goal)
                tips.append(
                    xyz + Gf.Rotation(V(0, 0, 1), u * goal).TransformDir(V(4, 0, 4.5))
                )
                continue
            value = u * goal
            if k == "H2":
                value = goal * smooth(t, 1.3 + 2.1 * i, 2.7 + 2.1 * i)
            q.append(value)
            xyz["XYZ".index(axis)] += value
            if k == "H4" and i == 1:
                xyz[0] += PARTS[k][0][-1] * u
            body.GetAttribute("xformOp:translate").Set(xyz / 1000)
            local = {"H2": V(0, 0, 9), "H4": V(-3, 0, 4), "H5": V(2, 0, 2)}
            tips.append(xyz + local[k])
        gap = 1 - smooth(t, 0, 1.15) + smooth(t, 5.1, 5.9)
        tip = tips[-1]
        if k == "H2":
            blend = smooth(t, 2.75, 3.35)
            tip = tips[0] * (1 - blend) + tips[1] * blend
            gap += smooth(t, 2.70, 2.95) - smooth(t, 3.15, 3.40)
        point = self.base.Transform(tip / 1000 + V(0, 0, self.size * 0.85 * gap))
        self.cursor.Set(self.orient * shift(point))
        # Live readouts are guide geometry only. Never call the scorer here.
        if k == "H2":
            left, right = q[0] - 5, q[1] + 5
            self.readout = (
                f"Gap {right - left:.2f} mm | Center {(right + left) / 2:+.2f} mm"
            )
        elif k == "H3":
            self.readout = f"Angle {q[0]:.1f} deg | Ideal transmission {math.cos(math.radians(q[0])) ** 2:.3f}"
        elif k == "H4":
            self.readout = f"Offset X {q[0] - 1.8:+.2f} mm | Y {q[1] + 1.5:+.2f} mm"
        else:
            self.readout = f"Distance to seat {10 + q[0]:.2f} mm"
        if t < 1.3:
            return "Approach"
        if t < 4.9:
            return {
                "H2": "Left edge" if t < 3 else "Right edge",
                "H3": "Orient analyzer",
                "H4": "Center stop",
                "H5": "Seat disk",
            }[k]
        return "Withdraw" if t < 5.9 else "Observe"
