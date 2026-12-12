"""Offline API contract tests. Mock Kit and physics, compose real USD scenes."""

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import MagicMock, patch
import numpy as np
import pxr
from pxr import Usd
from labtool import cli, isaac51, runtime
from labtool.compat import select
from labtool.motion import HZ, NAMES


class Compat(unittest.TestCase):
    def test_versions(self):
        for v in ("5.1", "6.1"):
            self.assertEqual(select(v + ".0.0"), v)
            self.assertEqual(select(None, v), v)
        for v in ("5.10.0", "5.0.0", "6.0.0", "2023.1"):
            with self.assertRaises(ValueError):
                select(v)
        with self.assertRaises(ValueError):
            select("6.1.0", "5.1")

    def test_doctor(self):
        for version, python, kit, ready in [
            ("5.1.0.0", "3.11.11", True, True),
            ("5.1.0", "3.13.0", True, False),
            ("6.1.0", "3.12.0", True, True),
            ("5.0.0", "3.11.0", True, False),
            (None, "3.13.0", False, False),
        ]:
            probe = NS(
                stdout="launcher\n"
                + json.dumps(dict(python=python, version=version, kit=kit, lab=False))
            )
            with patch.dict(os.environ, LABTOOL_ISAAC_VERSION="auto"), patch.object(
                cli.subprocess, "run", return_value=probe
            ), redirect_stdout(io.StringIO()):
                self.assertEqual(cli.doctor(), 0 if ready else 2)

    def test_no_skipped_steps(self):
        context = NS(
            get_physics_dt=lambda: 1 / HZ,
            current_time_step_index=0,
            is_playing=lambda: True,
            step=lambda render: None,
        )
        with self.assertRaisesRegex(RuntimeError, "tick missing"):
            isaac51.step_loop(
                context, NS(is_running=lambda: True), False, 1, lambda dt: None, lambda dt: None, []
            )

    def test_mock_51(self):
        for task in ("T10", "T11", "D0", *cli.INSPECTION):
            with self.subTest(task=task):
                self.simulate(task)

    def test_mock_61(self):
        for task in ("T10", "D0", "CHEM-173"):
            with self.subTest(task=task):
                self.simulate(task, "6.1")

    def simulate(self, task, family="5.1"):
        # Deliberately shuffle the articulation DOFs. No contacts are generated,
        # so a demo can exercise the recorder but must always fail the task.
        events = []

        class Sim:
            def __init__(self, **kw):
                self.dt = kw["physics_dt"]
                assert kw["physics_prim_path"] == "/World/Physics"
                assert kw["backend"] == "numpy"

            def get_physics_dt(self):
                return self.dt

            def reset(self):
                self.current_time_step_index = 5

            def stop(self):
                events.append("stop")

            def is_playing(self):
                return True

            def render(self):
                events.append("render")

            def step(self, render):
                assert not render
                self.current_time_step_index += 1
                events.append("tick")

        class View:
            dof_names = NAMES[::-1]

            def __init__(self, prim_paths_expr, reset_xform_properties, name=None):
                self.path = prim_paths_expr
                self.ready = False
                assert not reset_xform_properties

            def initialize(self):
                self.ready = True

            def get_world_poses(self):
                assert self.ready
                z = 0.0005 if self.path == runtime.TOOL else 0.045
                return np.array([[0.0, 0.0, z]]), None

            def set_joint_position_targets(self, q):
                assert self.ready and q.shape == (1, 9)
                self.q = q
                events.append("command")

            def get_joint_positions(self):
                assert events[-1] == "tick"
                events.append("sample")
                return self.q

        stage = NS(is_stage_loading=lambda: False)

        def open_stage(path):
            stage.current = Usd.Stage.Open(path)
            return bool(stage.current)

        stage.open_stage = open_stage
        stage.get_current_stage = lambda: stage.current
        app = NS(is_running=lambda: True, update=lambda: None, get_version=lambda: "mock")
        modules = {
            "omni": NS(kit=NS(app=NS(get_app=lambda: app))),
            "omni.kit": NS(app=NS(get_app=lambda: app)),
            "omni.kit.app": NS(get_app=lambda: app),
            "omni.physx": NS(get_physx_simulation_interface=MagicMock()),
            "omni.physx.bindings._physx": NS(ContactEventType=MagicMock()),
            "isaacsim.core.version": NS(get_version=lambda: ("5.1.0", "", 5, 1, 0)),
            "isaacsim.core.utils": NS(stage=stage),
            "isaacsim.core.api": NS(SimulationContext=Sim),
            "isaacsim.core.prims": NS(Articulation=View, RigidPrim=View),
        }
        if family == "6.1":
            callbacks = {}

            def register(fn, event):
                callbacks[event] = fn
                return event

            def update():
                if callbacks:
                    callbacks["pre"](1 / HZ)
                    events.append("tick")
                    callbacks["post"](1 / HZ)

            class Experimental(View):
                def __init__(self, path):
                    super().__init__(path, False)
                    self.initialize()

                set_dof_position_targets = View.set_joint_position_targets

                def get_dof_positions(self):
                    q = self.get_joint_positions()
                    return NS(numpy=lambda: q)

                def get_world_poses(self):
                    pos, _ = super().get_world_poses()
                    return NS(numpy=lambda: pos), None

            app.update = update
            stage.open_stage = lambda path: (open_stage(path), stage.current)
            manager = NS(
                get_physics_dt=lambda: 1 / HZ,
                setup_simulation=lambda dt, device: None,
                register_callback=register,
                deregister_callback=callbacks.pop,
            )
            timeline = NS(
                play=lambda: None, is_playing=lambda: True, stop=lambda: events.append("stop")
            )
            modules.update(
                {
                    "isaacsim.core.version": NS(get_version=lambda: ("6.1.0", "", 6, 1, 0)),
                    "isaacsim.core.experimental.utils": NS(stage=stage, app=timeline),
                    "isaacsim.core.experimental.prims": NS(
                        Articulation=Experimental, RigidPrim=Experimental
                    ),
                    "isaacsim.core.simulation_manager": NS(
                        SimulationManager=manager,
                        SimulationEvent=NS(PHYSICS_PRE_STEP="pre", PHYSICS_POST_STEP="post"),
                    ),
                }
            )
        demo = task == "D0"
        scene = cli.INSPECTION[task] if task in cli.INSPECTION else ("D0" if demo else cli.TASKS[task][0])
        meta = dict(
            format=1,
            hz=HZ,
            scene=scene + ".usda",
            task=task,
            kind="demo" if demo else "smoke",
            gui=not demo,
            seed=0,
        )
        with TemporaryDirectory() as tmp, patch.dict(sys.modules, modules), patch.object(
            pxr, "PhysxSchema", MagicMock(), create=True
        ), patch.object(pxr, "PhysicsSchemaTools", MagicMock(), create=True):
            out = Path(tmp)
            (out / "run.json").write_text(json.dumps(meta))
            result = runtime.run(app, meta, out)
            self.assertTrue(result["runtime_ok"])
            self.assertIs(result["task_success"], False if demo else None)
            self.assertEqual(json.loads((out / "runtime.json").read_text())["isaac_family"], family)
            count = len((out / "trace.jsonl").read_text().splitlines())
            self.assertEqual(events.count("render"), 0 if demo or family == "6.1" else count // 4)
            self.assertEqual(
                [x for x in events if x != "render"],
                ["command", "tick", "sample"] * count + ["stop"],
            )


if __name__ == "__main__":
    unittest.main()
