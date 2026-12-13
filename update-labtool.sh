#!/usr/bin/env bash
# Run with bash. Optional arguments: checkout directory, --check/--gui/--headless.
set -euo pipefail
branch=codex/isaac-preflight
url=https://github.com/kumizeod/LabToolBench.git
dest=${1:-/data2tb/test/benchmark/LabToolBench}
mode=${2:---check}
case "$mode" in --check|--gui|--headless) ;; *) echo 'Usage: bash update-labtool.sh DIRECTORY [--check|--gui|--headless]' >&2; exit 2;; esac
if [[ ! -e "$dest" ]]; then
    git clone --branch "$branch" "$url" "$dest"
fi
cd "$dest"
[[ -e .git && -f catalog.json && -f unpack.py ]] || { echo 'Expected a LabToolBench checkout.' >&2; exit 1; }
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
    echo 'Tracked files have local changes. Update stopped. Use a new directory to keep this checkout intact.' >&2
    exit 1
fi
# An explicit refspec also works with a single-branch clone of main.
git fetch "$url" "refs/heads/$branch:refs/remotes/origin/$branch"
tip=$(git rev-parse FETCH_HEAD)
if git show-ref --verify --quiet "refs/heads/$branch"; then
    git merge-base --is-ancestor "$branch" "$tip" || { echo 'Local branch has extra commits. Use a new directory.' >&2; exit 1; }
    git checkout --no-overwrite-ignore "$branch"
    git merge --ff-only "$tip"
else
    git checkout --no-overwrite-ignore -b "$branch" "$tip"
fi
[[ "$(git rev-parse HEAD)" == "$tip" ]]
git log -1 --format='LabToolBench %h %s'
if [[ "$mode" == --check ]]; then
    python3 unpack.py
    python3 test.py
    python3 -m labtool list --all
    exit 0
fi
export LABTOOL_ISAAC_VERSION="${LABTOOL_ISAAC_VERSION:-5.1}"
if [[ -z "${LABTOOL_PYTHON:-}" ]]; then
    launcher="${ISAAC_SIM_PATH:-$HOME/isaacsim}/python.sh"
    if [[ -x "$launcher" ]]; then export LABTOOL_PYTHON="$launcher"; fi
fi
args=()
if [[ "$mode" == --gui ]]; then args+=(--gui); fi
exec python3 -m labtool first-run "${args[@]}"
