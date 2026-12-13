"""Animated Kit viewer. No robot controller, stepping or evaluation."""
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = {
    "T1": "Lift the first block into the tray. Leave the second in place.",
    "T2": "Turn the outer fine-focus knob to the requested angle.",
    "T3": "Turn the clamp wing screw without moving the stand.",
    "T4": "Move the detached inner lid to the tray. Leave the rotor in place.",
    "T5": "Turn the height lock screw without sliding the support.",
    "T6": "Lift the empty basket into the tray. Leave the bath in place.",
}


def show(app, task, initial):
    sys.path.insert(0, str(ROOT))
    from labtool.pointer import Illustration, DURATION
    import omni.timeline
    import omni.usd
    import omni.ui as ui
    from omni.kit.viewport.utility import get_active_viewport

    name, target, kind, *_ = json.loads((ROOT / "tasks.json").read_text())[task]
    context = omni.usd.get_context()
    timeline = omni.timeline.get_timeline_interface()
    timeline.stop()
    if not context.open_stage(str(ROOT / (name + ".usda"))):
        raise RuntimeError("Cannot open " + name)
    for _ in range(1800):
        app.update()
        stage = context.get_stage()
        view = get_active_viewport()
        if stage and view and not context.get_stage_loading_status()[2]:
            break
    else:
        raise RuntimeError("Timed out waiting for USD stage and viewport")
    for path in ("/World/FR3", "/World/Guide/Detail", "/World/Stand/Device/" + target):
        if not stage.GetPrimAtPath(path):
            raise RuntimeError("Missing " + path)
    stage.SetEditTarget(stage.GetSessionLayer())

    animation = Illustration(stage, task, target)
    elapsed = 0.0
    playing = True

    def replay():
        nonlocal elapsed, playing
        elapsed, playing = 0.0, True

    def toggle():
        nonlocal playing
        playing = not playing

    def camera(detail):
        view.camera_path = "/World/Guide/Detail" if detail else "/World/Overview"

    camera(initial == "Detail")
    criterion = ("Example: %+.0f deg (tolerance 3 deg)." % animation.angle if kind == "rotate"
                 else "Released and supported inside the tray.")
    panel = ui.Window("LabToolBench | " + task, width=365, height=254)
    with panel.frame:
        with ui.VStack(spacing=5):
            phase = ui.Label(task, height=20)
            ui.Label(ACTIONS[task], word_wrap=True, height=42)
            ui.Label(criterion, height=20)
            ui.Label("Withdraw and hold the result for 2 s.", height=20)
            ui.Label("Illustration only. No live scoring.", height=20)
            with ui.HStack(height=30):
                ui.Button("Pause / Resume", clicked_fn=toggle)
                ui.Button("Replay", clicked_fn=replay)
            with ui.HStack(height=30):
                ui.Button("Detail", clicked_fn=lambda: camera(True))
                ui.Button("FR3 overview", clicked_fn=lambda: camera(False))
    last = time.monotonic()
    while app.is_running():
        now = time.monotonic()
        if playing:
            elapsed = (elapsed + min(now - last, 0.1)) % DURATION
        last = now
        state = animation.update(elapsed)
        phase.text = f"{task}   /   {state}    {elapsed:.1f} s"
        if timeline.is_playing():
            timeline.stop()
        app.update()


if __name__ == "__main__":
    task, initial = sys.argv[1:3]
    sys.argv[:] = sys.argv[:1]
    from isaacsim import SimulationApp

    app = SimulationApp({"headless": False})
    try:
        show(app, task, initial)
    finally:
        app.close()
