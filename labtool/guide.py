"""Animated Kit viewer. No robot controller, stepping or evaluation."""
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def show(app, task, initial, english=False):
    sys.path.insert(0, str(ROOT))
    from labtool.cards import CARDS
    from labtool.pointer import Illustration, DURATION, AccessDemo
    from labtool.hard import IDS, NAMES, INFO
    from labtool.operations import EXTRA, GOALS
    import omni.timeline
    import omni.usd
    import omni.ui as ui
    from omni.kit.viewport.utility import get_active_viewport

    tasks = json.loads((ROOT / "tasks.json").read_text())
    name = task if task in IDS else EXTRA[task] if task in EXTRA else tasks[task][0]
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
    for path in ("/World/FR3", "/World/Stand/Device/base"):
        if not stage.GetPrimAtPath(path):
            raise RuntimeError("Missing " + path)
    stage.SetEditTarget(stage.GetSessionLayer())

    base = task.split("-")[0]
    if base in INFO:
        from labtool.accessory import Motion
        animation = Motion(stage,base)
    elif task in ("H1","H1-open"):
        from labtool.ftir import Exchange, DURATION
        animation = Exchange(stage)
    else:
        animation = AccessDemo(stage, task) if task in EXTRA else Illustration(stage, task, tasks[task][1])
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
    if base in INFO:
        title = NAMES[base][1] + (" | Open" if task.endswith("-open") else "")
        action, result, invariant = INFO[base]
    elif task in ("H1","H1-open"):
        title = "FTIR | Reference exchange" if task == "H1" else "FTIR | Open control"
        action = "Park amber A, then seat teal B in the beam path."
        result = "Both supported, reference B aligned"
        invariant = "Keep both film faces untouched"
    else:
        title = CARDS[task][0]
        action, _, result, invariant = GOALS[task]
    label = ROOT / "labtool" / "cards_zh" / (task + ".png")
    panel = ui.Window("LabToolBench | " + title, width=430, height=365)
    with panel.frame:
        with ui.VStack(spacing=5):
            if not english and label.is_file():
                ui.Image(label.as_uri(), width=408, height=206)
            else:
                ui.Label(title, height=28)
                ui.Label(action, word_wrap=True, height=46)
                ui.Label("Required: " + result.replace("_", " "), word_wrap=True, height=40)
                ui.Label("Maintain: " + invariant.replace("_", " "), word_wrap=True, height=40)
                ui.Label("Demonstration only. Outcome not verified.", height=32)
            if base in INFO:
                readout = ui.Label(animation.readout, height=21)
            phase = ui.Label("Preparing the demonstration", height=24)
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
        if base in INFO:
            readout.text = animation.readout
        phase.text = f"{state}    {elapsed:.1f} s"
        if timeline.is_playing():
            timeline.stop()
        app.update()


if __name__ == "__main__":
    task, initial = sys.argv[1:3]
    english = "--english" in sys.argv[3:]
    sys.argv[:] = sys.argv[:1]
    from isaacsim import SimulationApp

    app = SimulationApp({"headless": False})
    try:
        show(app, task, initial, english)
    finally:
        app.close()
