"""Host CLI. All Kit imports run in a separate process."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from .motion import HZ
from .records import replay
from .compat import select
from labtool.instruments import GUIDES, ALIASES, CORE
from labtool.operations import GOALS, EXTRA
from selection import ARCHIVED, DEVELOPMENT, SYNTHETIC, INSPECTION

ROOT = Path(__file__).resolve().parents[1]
TASKS = json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))
ASSETS = json.loads((ROOT / "audit.json").read_text(encoding="utf-8"))


def isaac_python():
    for key in ("LABTOOL_PYTHON", "LABSIM_PYTHON"):
        if os.environ.get(key):
            return str(Path(os.environ[key]).expanduser())
    if os.environ.get("ISAAC_SIM_PATH"):
        script = "python.bat" if os.name == "nt" else "python.sh"
        return str(Path(os.environ["ISAAC_SIM_PATH"]).expanduser() / script)
    return sys.executable


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def doctor():
    exe = isaac_python()
    info = dict(
        python=sys.executable,
        isaac_launcher=exe,
        nvidia_smi=shutil.which("nvidia-smi"),
        asset_count=len(ASSETS),
    )
    info["requested_version"] = os.environ.get("LABTOOL_ISAAC_VERSION", "auto")
    try:
        r = subprocess.run(
            [exe, str(ROOT / "labtool/compat.py")],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=ROOT,
            check=True,
        )
        info["probe"] = json.loads(
            next(x for x in reversed(r.stdout.splitlines()) if x.startswith('{"python"'))
        )
    except (OSError, ValueError, StopIteration, subprocess.SubprocessError) as e:
        info["probe_error"] = (
            str(e) or "Cannot probe launcher. Use an Isaac Python executable or python.sh."
        )
    version = info.get("probe", {}).get("version")
    try:
        info["backend"] = select(version, info["requested_version"]) or "detect after Kit starts"
        if not info.get("probe", {}).get("kit"):
            info["warning"] = (
                "Cannot import isaacsim. Set LABTOOL_PYTHON to the Isaac Sim python.sh or installed environment's Python."
            )
        elif info["backend"] == "5.1" and not info["probe"]["python"].startswith("3.11."):
            info["warning"] = (
                "Isaac Sim 5.1 requires its Python 3.11 runtime. Check LABTOOL_PYTHON."
            )
    except ValueError as exc:
        info["warning"] = str(exc)
    info["missing_assets"] = [a for a, v in ASSETS.items() if not (ROOT / v["root"]).exists()]
    info["ready_for_smoke"] = bool(info.get("probe", {}).get("kit")) and not info.get("warning")
    print(json.dumps(info, indent=2))
    return 0 if info["ready_for_smoke"] else 2


def launch(args):
    from admission import check_manifest

    check_manifest()
    kind, task = args.cmd, args.task
    scene = INSPECTION[task] if task in INSPECTION else ("D0" if task == "D0" else TASKS[task][0])
    if scene in ASSETS:
        subprocess.run([sys.executable, "unpack.py", scene], cwd=ROOT, check=True)
    inputs = [
        scene + ".usda",
        "robots/fr3/fr3.usda",
        "robots/fr3/links.usdc",
        "labtool/motion.py",
        "labtool/records.py",
        "labtool/runtime.py",
        "labtool/compat.py",
        "labtool/isaac51.py",
        "score.py",
        "admission.py",
        "tasks.json",
        "selection.py",
    ]
    if scene in ASSETS:
        layer = ASSETS[scene]["root"]
        inputs.append(
            layer
            if layer.startswith("fixtures/")
            else "packages/" + scene.removeprefix("lab_") + ".zip"
        )
    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = None
    meta = dict(
        format=1,
        kind=kind,
        task=task,
        seed=args.seed,
        scene=inputs[0],
        hz=HZ,
        gui=args.gui,
        revision=revision,
        sha256={p: digest(ROOT / p) for p in inputs},
        mode="expert" if kind == "demo" else "diagnostic",
        ranking=False,
        requested_version=os.environ.get("LABTOOL_ISAAC_VERSION", "auto"),
    )
    out = (
        args.output or ROOT / "outputs" / (kind + "-" + task + "-" + time.strftime("%Y%m%d-%H%M%S"))
    ).resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out / "run.json").write_text(json.dumps(meta, indent=2))
    print(f"Run: {out}", flush=True)
    with (out / "kit.log").open("x") as log:
        proc = subprocess.run(
            [isaac_python(), str(ROOT / "labtool/runtime.py"), str(out)],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    if proc.returncode or not (out / "result.json").is_file():
        print(
            "Runtime error. Inspect kit.log and error.txt in the run directory.",
            file=sys.stderr,
        )
        return 2
    result = replay(out)
    if result != json.loads((out / "result.json").read_text()):
        raise ValueError("independent replay mismatch")
    print(json.dumps(result, indent=2))
    return 0 if result["runtime_ok"] and result["task_success"] is not False else 1


def main():
    parser = argparse.ArgumentParser(prog="python -m labtool")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").add_argument(
        "--all", action="store_true", help="Include synthetic diagnostics and ChemLab inspection scenes"
    )
    for name in ("prepare", "doctor", "check"):
        sub.add_parser(name)
    for k in ("smoke", "demo"):
        p = sub.add_parser(k)
        p.add_argument(
            "--task", choices=[*TASKS, *INSPECTION] if k == "smoke" else ["D0"], default="D0"
        )
        p.add_argument("--output", type=Path)
        if k == "demo":
            p.add_argument("--seed", type=int, choices=range(30), default=0)
        else:
            p.set_defaults(seed=0)
        mode = p.add_mutually_exclusive_group()
        mode.add_argument("--gui", action="store_true")
        mode.add_argument("--headless", dest="gui", action="store_false")
        p.set_defaults(gui=False)
    guide = sub.add_parser("guide", help="Animated cursor and instrument in the Isaac Sim viewport")
    guide.add_argument("--task", choices=["core", "all", *GUIDES, *ALIASES, *GOALS], default="core")
    guide.add_argument("--english", action="store_true", help="Use native English text instead of bundled Chinese labels")
    guide.add_argument("--overview", action="store_true")
    first = sub.add_parser("first-run")
    first.add_argument("--gui", action="store_true")
    first.add_argument("--output", type=Path)
    sub.add_parser("replay").add_argument("output", type=Path)
    args = parser.parse_args()
    if args.cmd == "guide":
        args.task=ALIASES.get(args.task,args.task)
        if args.task in ("core", "all"):
            assets=[GUIDES[k][1] for k in (CORE if args.task=="core" else GUIDES)]
        elif args.task in GUIDES:
            assets=[GUIDES[args.task][1]]
        else:
            assets=[EXTRA[args.task] if args.task in EXTRA else TASKS[args.task][0]]
        assets=[asset for asset in assets if asset]
        if assets:
            subprocess.run([sys.executable, "unpack.py", *assets], cwd=ROOT, check=True)
        print(args.task, "Instrument preview only", flush=True)
        return subprocess.call([isaac_python(), str(ROOT / "labtool/guide.py"),
                                args.task, "Overview" if args.overview else "Instrument",
                                *(["--english"] if args.english else [])], cwd=ROOT)
    if args.cmd == "first-run":
        for program in ("unpack.py", "test.py"):
            subprocess.run([sys.executable, program], cwd=ROOT, check=True)
        if doctor():
            return 2
        folder = (
            args.output or ROOT / "outputs" / ("first-" + time.strftime("%Y%m%d-%H%M%S"))
        ).resolve()
        folder.mkdir(parents=True, exist_ok=False)
        for k, task in (("smoke", "T2"), ("demo", "D0")):
            status = launch(
                argparse.Namespace(cmd=k, task=task, gui=args.gui, seed=0, output=folder / k)
            )
            if status:
                return status
        return 0
    if args.cmd == "doctor":
        return doctor()
    if args.cmd == "list":
        print(f"主榜 0 项 | 机上动作演示 {len(GUIDES)} 项，裸爪难度待验证")
        for key, (_, _, name, action, _) in GUIDES.items():
            print(key, name, action)
        for task in (DEVELOPMENT + ARCHIVED + SYNTHETIC if args.all else ()):
            desc = TASKS[task]
            label = "合成调试" if task in SYNTHETIC else ("校准" if task == "D0" else "动作演示")
            print(task, label, desc[0], desc[3])
        if args.all:
            names = {
                v["id"]: v["zh"]
                for v in json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))
            }
            for key, asset in EXTRA.items():
                print(key, "结构检查", asset, names[asset])
    elif args.cmd == "replay":
        print(json.dumps(replay(args.output), indent=2))
    elif args.cmd in ("prepare", "check"):
        programs = (
            ["unpack.py", "test.py"]
            if args.cmd == "prepare"
            else [
                "admission.py",
                "check_tools.py",
                "check_fr3.py",
                "check_chem.py",
                "test_runtime.py",
                "test_compat.py",
            ]
        )
        for program in programs:
            subprocess.run([sys.executable, program], cwd=ROOT, check=True)
    else:
        return launch(args)
    return 0
