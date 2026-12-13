"""Animated Kit viewer. No robot controller, stepping or evaluation."""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def show(app, task, initial, english=False, once=False):
    sys.path.insert(0, str(ROOT))
    import omni.timeline
    import omni.ui as ui
    import omni.usd
    from omni.kit.viewport.utility import get_active_viewport
    from pxr import UsdGeom

    from labtool.cards import CARDS
    from labtool.framing import PATH, legacy
    from labtool.instruments import GUIDES, scene_path
    from labtool.operations import EXTRA, GOALS
    from labtool.pointer import DURATION, AccessDemo, Illustration

    tasks = json.loads((ROOT / "tasks.json").read_text())
    name = (
        GUIDES[task][0]
        if task in GUIDES
        else EXTRA[task]
        if task in EXTRA
        else tasks[task][0]
    )
    context = omni.usd.get_context()
    timeline = omni.timeline.get_timeline_interface()
    timeline.stop()
    if not context.open_stage(str(scene_path(name))):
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

    if task in GUIDES:
        from labtool.onsite import Instrument

        animation = Instrument(stage, task)
    else:
        animation = (
            AccessDemo(stage, task)
            if task in EXTRA
            else Illustration(stage, task, tasks[task][1])
        )
    if task not in GUIDES:
        legacy(stage, task, animation)
    elapsed = 0.0
    playing = True

    def replay():
        nonlocal elapsed, playing
        elapsed, playing = 0.0, True

    def toggle():
        nonlocal playing
        playing = not playing

    robot = UsdGeom.Imageable(stage.GetPrimAtPath("/World/FR3"))
    device_camera = UsdGeom.Camera(stage.GetPrimAtPath(PATH))
    original = device_camera.GetFocalLengthAttr().Get()
    ratio = (
        device_camera.GetHorizontalApertureAttr().Get()
        / device_camera.GetVerticalApertureAttr().Get()
    )
    last_aspect = None

    def fit_viewport():
        nonlocal last_aspect
        width, height = getattr(view, "resolution", (0, 0)) or (0, 0)
        if not width or not height or last_aspect == width / height:
            return
        last_aspect = width / height
        # Allow both horizontal and vertical aperture fitting as the viewport changes.
        device_camera.GetHorizontalApertureAttr().Set(12 * last_aspect)
        device_camera.GetFocalLengthAttr().Set(original * min(1, last_aspect / ratio))

    def camera(instrument):
        if task in GUIDES:
            animation.instrument_view = instrument
        if instrument:
            robot.MakeInvisible()
            fit_viewport()
        else:
            robot.MakeVisible()
        view.camera_path = PATH if instrument else "/World/Overview"

    camera(initial != "Overview")
    if task in GUIDES:
        title = GUIDES[task][-1].split(" | ")[0]
    else:
        title = CARDS[task][0]
        action, _, result, invariant = GOALS[task]
    label = ROOT / "labtool" / "cards_zh" / (task + ".png")
    overlay = None
    if (
        task in GUIDES
        and not english
        and label.is_file()
        and hasattr(view, "get_frame")
    ):
        overlay = view.get_frame("LabToolBenchInstruction")
        with overlay:
            with ui.VStack():
                ui.Spacer()
                with ui.HStack(height=56):
                    ui.Spacer()
                    ui.Image(label.as_uri(), width=396, height=54)
                    ui.Spacer()
                ui.Spacer(height=6)
    panel = ui.Window(
        title + " | Preview",
        width=345 if task in GUIDES else 430,
        height=110 if task in GUIDES else 365,
    )
    if once and overlay is not None:
        panel.visible = False
    panel.position_x = 10
    panel.position_y = 65
    with panel.frame:
        with ui.VStack(spacing=5):
            if task in GUIDES:
                if overlay is None and not english and label.is_file():
                    ui.Image(label.as_uri(), width=330, height=45)
                else:
                    ui.Label(animation.readout, word_wrap=True, height=32)
            elif not english and label.is_file():
                ui.Image(label.as_uri(), width=408, height=206)
            else:
                ui.Label(title, height=28)
                ui.Label(action, word_wrap=True, height=46)
                ui.Label(
                    "Required: " + result.replace("_", " "), word_wrap=True, height=40
                )
                ui.Label(
                    "Maintain: " + invariant.replace("_", " "),
                    word_wrap=True,
                    height=40,
                )
                ui.Label("Demonstration only. Outcome not verified.", height=32)
            if task not in GUIDES:
                phase = ui.Label("Preparing the demonstration", height=24)
            with ui.HStack(height=28):
                ui.Button("Pause / Resume", clicked_fn=toggle)
                ui.Button("Replay", clicked_fn=replay)
                ui.Button("Instrument", clicked_fn=lambda: camera(True))
                ui.Button("FR3", clicked_fn=lambda: camera(False))
    last = time.monotonic()
    while app.is_running():
        now = time.monotonic()
        if playing:
            elapsed += min(now - last, 0.1)
            if once and elapsed >= DURATION:
                break
            elapsed %= DURATION
        last = now
        state = animation.update(elapsed)
        fit_viewport()
        if task not in GUIDES:
            phase.text = f"{state}    {elapsed:.1f} s"
        if timeline.is_playing():
            timeline.stop()
        app.update()
    if once and app.is_running():
        panel.visible = False
        if overlay is not None:
            with overlay:
                ui.Spacer()
        context.close_stage()
        app.update()


if __name__ == "__main__":
    task, initial = sys.argv[1:3]
    english = "--english" in sys.argv[3:]
    sys.argv[:] = sys.argv[:1]
    from isaacsim import SimulationApp

    app = SimulationApp({"headless": False})
    try:
        sys.path.insert(0, str(ROOT))
        from labtool.instruments import ALIASES, CORE, GUIDES

        if task in ("core", "all"):
            for key in (CORE if task == "core" else GUIDES):
                if not app.is_running():
                    break
                show(app, key, initial, english, once=True)
        else:
            show(app, ALIASES.get(task, task), initial, english)
    finally:
        app.close()
