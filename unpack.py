"""Check and expand the versioned Rigyd and ChemLab bundles without network or external packages."""

import argparse
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def unpack(item):
    if item["src"] == "LabToolBench":
        path = ROOT / item["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise RuntimeError(f"Checksum mismatch: {path}")
        print("OK", item["path"])
        return
    name = item["id"].removeprefix("lab_")
    archive = ROOT / "packages" / (name + ".zip")
    dest = ROOT / "assets" / name
    if hashlib.sha256(archive.read_bytes()).hexdigest() != item["sha256"]:
        raise RuntimeError(f"Checksum mismatch: {archive}")
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        if dest.exists():
            for meta in zf.infolist():
                if meta.is_dir():
                    continue
                f = dest / meta.filename
                if not f.is_file() or f.read_bytes() != zf.read(meta):
                    raise RuntimeError(
                        f"Missing or modified file: {f}. Move {dest} aside and retry."
                    )
        else:
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                staging = Path(tmp) / name
                zf.extractall(staging)
                staging.rename(dest)
    if not (ROOT / item["path"]).is_file():
        raise RuntimeError(f'Missing root layer: {item["path"]}')
    print("OK", item["path"])


if __name__ == "__main__":
    items = {
        a["id"]: a
        for a in json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "ids", nargs="*", help="Asset IDs, e.g. lab_dry_block_heater. Default: all."
    )
    args = parser.parse_args()
    for key in args.ids or items:
        if key not in items:
            parser.error(f"Unknown asset {key}. Choose from {', '.join(items)}")
        unpack(items[key])
