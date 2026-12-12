"""Shared, metre-based FR3 workcell. The fixed base is the world origin."""
from pxr import Gf, UsdGeom, UsdPhysics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEVICE_X = 0.48
YAW = -90.0  # Rigyd front (-Y) points toward the robot (-X).


def add_robot(stage):
    arm = stage.DefinePrim("/World/FR3", "Xform")
    arm.GetReferences().AddReference("./robots/fr3/fr3.usda")
    if not arm.HasAPI(UsdPhysics.ArticulationRootAPI):
        raise RuntimeError("FR3 reference failed. Keep robots/fr3 alongside the scene.")
    camera = UsdGeom.Camera.Define(stage, "/World/Overview")
    eye = Gf.Vec3d(-0.63, -1.80, 1.14)
    target = Gf.Vec3d(0.19, 0, 0.39)
    matrix = Gf.Matrix4d().SetLookAt(eye, target, Gf.Vec3d(0, 0, 1)).GetInverse()
    camera.AddTransformOp().Set(matrix)
    camera.CreateFocalLengthAttr(19)
    camera.CreateClippingRangeAttr((0.01, 20))
    stage.GetRootLayer().customLayerData = {
        "cameraSettings": {"Perspective": {"position": eye, "target": target},
                           "boundCamera": "/OmniverseKit_Persp"}
    }


def add_stand(stage):
    stand = UsdGeom.Xform.Define(stage, "/World/Stand")
    stand.AddTranslateOp().Set((DEVICE_X, 0, 0))
    stand.AddRotateZOp().Set(YAW)
    return stand
