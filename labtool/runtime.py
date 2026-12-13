"""Single process, single episode. Import Isaac extensions only after Kit starts."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labtool.motion import HZ, NAMES, pickup, plan
from labtool.records import ARM, PADS, TOOL, replay


def run(app, meta, out):
    import numpy as np
    from omni.physx import get_physx_simulation_interface
    from omni.physx.bindings._physx import ContactEventType
    from pxr import Gf, PhysicsSchemaTools, PhysxSchema, Usd, UsdGeom, UsdPhysics
    from labtool.compat import runtime_version

    family, version = runtime_version(meta.get("requested_version", "auto"))
    legacy = family == "5.1"
    kind = meta["kind"]
    path = str(ROOT / meta["scene"])
    if legacy:
        from isaacsim.core.utils import stage as stage_utils
        from labtool import isaac51

        ok = stage_utils.open_stage(path)
        stage = stage_utils.get_current_stage() if ok else None
    else:
        from isaacsim.core.experimental.prims import Articulation, RigidPrim
        from isaacsim.core.experimental.utils import app as timeline, stage as stage_utils
        from isaacsim.core.simulation_manager import SimulationEvent, SimulationManager as sim

        ok, stage = stage_utils.open_stage(path)
    if not ok or stage is None:
        raise RuntimeError(f"stage open failed: {meta['scene']}")
    app.update()
    for _ in range(1200):
        if not stage_utils.is_stage_loading():
            break
        app.update()
    else:
        raise RuntimeError("asset loading timed out")
    stage.SetEditTarget(stage.GetSessionLayer())
    if stage.GetPrimAtPath("/World/Guide"):
        marks = ROOT / "guides" / "marks" / (meta["task"] + ".usda")
        stage.MuteLayer(str(marks.resolve()))
        if stage.GetPrimAtPath("/World/Guide"):
            raise RuntimeError("guide still active in physics scene")
        if meta["gui"]:
            import omni.kit.viewport.utility as viewport
            view = viewport.get_active_viewport()
            if view is not None:
                view.camera_path = "/World/Overview"
    arm = stage.GetPrimAtPath("/World/FR3")
    if not arm or not arm.HasAPI(UsdPhysics.ArticulationRootAPI):
        raise RuntimeError("missing FR3 articulation")
    if meta["task"] != "D0" and not stage.GetPrimAtPath("/World/Stand/Device/base"):
        raise RuntimeError("instrument reference did not resolve")
    from admission import SCREENED, screen

    fixture = meta["task"] in SCREENED
    if fixture:
        screen(stage, meta["task"])
    if kind == "demo":
        tool = stage.GetPrimAtPath(TOOL)
        if not tool:
            raise RuntimeError(
                "D0 needs reference tool. Rebuild with python build.py D0 reference.json"
            )
        tool.GetAttribute("xformOp:translate").Set(Gf.Vec3d(*pickup(meta["seed"]), 0.0005))
    # Runtime-only overrides. Compensate arm gravity, keep the tool free.
    for prim in stage.Traverse():
        path = str(prim.GetPath())
        if path.startswith(ARM) and prim.HasAPI(UsdPhysics.RigidBodyAPI):
            PhysxSchema.PhysxRigidBodyAPI.Apply(prim).CreateDisableGravityAttr(True)
        if kind == "demo" or fixture:
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                collision = PhysxSchema.PhysxCollisionAPI.Apply(prim)
                collision.CreateRestOffsetAttr(0.0)
                collision.CreateContactOffsetAttr(0.0005)
            if kind == "demo" and prim.HasAPI(UsdPhysics.RigidBodyAPI):
                PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.0)

    # One PhysX environment. Use CPU physics for contact reporting, Kit for the renderer.
    paths = [TOOL, *PADS] if kind == "demo" else []
    if legacy:
        sim, robot, objects = isaac51.setup(paths)
        timeline = sim
        set_target = robot.set_joint_position_targets
        read_position = robot.get_joint_positions
    else:
        sim.setup_simulation(dt=1 / HZ, device="cpu")
        robot = Articulation("/World/FR3")
        objects = [RigidPrim(p) for p in paths]
        set_target = robot.set_dof_position_targets
        read_position = robot.get_dof_positions

    def array(value):
        return np.asarray(value) if legacy else value.numpy()

    live, errors = set(), []

    def report(headers, data):
        try:
            for h in headers:
                paths = [
                    str(PhysicsSchemaTools.intToSdfPath(x))
                    for x in (h.actor0, h.actor1, h.collider0, h.collider1)
                ]
                key = tuple(paths)
                if h.type == ContactEventType.CONTACT_LOST or h.num_contact_data == 0:
                    live.discard(key)
                else:
                    live.add(key)
        except Exception as exc:
            errors.append(repr(exc))

    sub = (
        get_physx_simulation_interface().subscribe_contact_report_events(report)
        if objects
        else None
    )
    callbacks = []
    try:
        if legacy:
            isaac51.initialize(sim, robot, objects)
        else:
            timeline.play()
            app.update()
        order = list(robot.dof_names)
        if sorted(order) != sorted(NAMES):
            raise RuntimeError(f"unexpected FR3 joints: {order}")
        to_sim = [NAMES.index(name) for name in order]
        from_sim = [order.index(name) for name in NAMES]
        dt = float(sim.get_physics_dt())
        if abs(dt * HZ - 1) > 1e-4:
            raise RuntimeError(f"physics dt is {dt}, expected {1/HZ}")
        import omni.kit.app

        kit_version = getattr(omni.kit.app.get_app(), "get_version", lambda: "unknown")()
        (out / "runtime.json").write_text(
            json.dumps(
                dict(
                    isaac_family=family,
                    isaac_version=version,
                    sim_dof_order=order,
                    log_order=NAMES,
                    dt=dt,
                    python=sys.version,
                    kit=kit_version,
                ),
                indent=2,
            )
        )
        commands = list(plan(kind, meta["seed"]))
        i = 0
        with (out / "trace.jsonl").open("x", buffering=1) as stream:
            # A Kit frame can contain multiple PhysX ticks. Act and record once per tick.
            def before(dt, *args, **kwargs):
                if i >= len(commands) or errors:
                    return
                try:
                    if abs(float(dt) * HZ - 1) > 1e-4:
                        raise RuntimeError(f"physics callback dt changed: {dt}")
                    q = commands[i][1]
                    set_target(np.array(q, np.float32)[None, to_sim])
                except Exception as exc:
                    errors.append(repr(exc))

            def after(dt, *args, **kwargs):
                nonlocal i
                if i >= len(commands) or errors:
                    return
                try:
                    phase, q, cart = commands[i]
                    actual = array(read_position())[0, from_sim].tolist()
                    row = dict(step=i, phase=phase, requested=q, tcp_reference=cart, actual=actual)
                    if objects:
                        pos = [array(obj.get_world_poses()[0])[0].tolist() for obj in objects]
                        row.update(
                            tool_xyz=pos[0],
                            button_mm=[(0.045 - v[2]) * 1000 for v in pos[1:]],
                            contacts=sorted({tuple(sorted(pair[:2])) for pair in live}),
                        )
                    stream.write(json.dumps(row, allow_nan=False) + "\n")
                    i += 1
                except Exception as exc:
                    errors.append(repr(exc))

            if legacy:
                isaac51.step_loop(sim, app, meta["gui"], len(commands), before, after, errors)
            else:
                callbacks.append(
                    sim.register_callback(before, event=SimulationEvent.PHYSICS_PRE_STEP)
                )
                callbacks.append(
                    sim.register_callback(after, event=SimulationEvent.PHYSICS_POST_STEP)
                )
                idle = 0
                while i < len(commands):
                    if not app.is_running() or not timeline.is_playing():
                        raise RuntimeError("Kit stopped before completion")
                    previous = i
                    app.update()
                    if errors:
                        raise RuntimeError(errors[0])
                    idle = idle + 1 if previous == i else 0
                    if idle > 300:
                        raise RuntimeError("Kit did not emit physics steps")
    finally:
        for cb in callbacks:
            sim.deregister_callback(cb)
        sub = None
        timeline.stop()
    return replay(out)


def main():
    import traceback

    out = Path(sys.argv[1]).resolve()
    meta = json.loads((out / "run.json").read_text())
    sys.argv[:] = [sys.argv[0]]
    app = None
    try:
        from isaacsim import SimulationApp

        app = SimulationApp({"headless": not meta["gui"]})
        result = run(app, meta, out)
        (out / "result.json").write_text(json.dumps(result, indent=2))
    except Exception:
        (out / "error.txt").write_text(traceback.format_exc())
        raise
    finally:
        if app is not None:
            app.close()


if __name__ == "__main__":
    main()
