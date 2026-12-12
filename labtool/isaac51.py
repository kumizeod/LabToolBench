"""Isaac Sim 5.1 Core API. Import only after SimulationApp starts."""

from .motion import HZ


def setup(paths):
    from isaacsim.core.api import SimulationContext
    from isaacsim.core.prims import Articulation, RigidPrim

    sim = SimulationContext(
        physics_dt=1 / HZ,
        rendering_dt=1 / 60,
        physics_prim_path="/World/Physics",
        stage_units_in_meters=1.0,
        backend="numpy",
        device="cpu",
    )
    arm = Articulation(prim_paths_expr="/World/FR3", reset_xform_properties=False)
    objects = [
        RigidPrim(prim_paths_expr=p, name=f"body_{i}", reset_xform_properties=False)
        for i, p in enumerate(paths)
    ]
    return sim, arm, objects


def initialize(sim, arm, objects):
    # No World.reset() defaults or joint teleports. Keep the authored rest poses.
    sim.reset()
    for view in [arm, *objects]:
        view.initialize()


def step_loop(sim, app, gui, count, before, after, errors):
    dt = sim.get_physics_dt()
    start = sim.current_time_step_index
    for i in range(count):
        if not app.is_running() or not sim.is_playing():
            raise RuntimeError("Kit stopped before completion")
        before(dt)
        if errors:
            raise RuntimeError(errors[0])
        sim.step(render=False)
        if sim.current_time_step_index != start + i + 1:
            raise RuntimeError("5.1 physics tick missing or duplicated")
        after(dt)
        if errors:
            raise RuntimeError(errors[0])
        if gui and (i + 1) % (HZ // 60) == 0:
            sim.render()
            if sim.current_time_step_index != start + i + 1:
                raise RuntimeError("render advanced physics")
