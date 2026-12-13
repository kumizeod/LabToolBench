"""Audit a trusted lab's H1-H5 qualification runs, never promote them automatically."""
import json
from pathlib import Path
from collections import Counter
import re
import sys

from labtool.hard import NAMES
from score import operation_result

# One independently optimized strategy per frozen tool, not one weak library policy.
BASELINES = ("bare", "rod", "hook", "fork", "socket", "expert")


def audit(trials, task="H1"):
    if task not in NAMES:
        raise ValueError("restricted tasks only")
    counts = Counter()
    seen = set()
    by_seed = {}
    for trial in trials:
        key = trial["baseline"]
        seed = trial["seed"]
        snapshot = trial["initial_state_sha256"]
        if trial["task"] != task or key not in BASELINES or type(seed) is not int or seed not in range(30):
            raise ValueError("unexpected task, baseline or seed")
        if not re.fullmatch("[0-9a-f]{64}",snapshot) or by_seed.setdefault(seed,snapshot)!=snapshot:
            raise ValueError("missing or unpaired initial state")
        if (key,seed) in seen:
            raise ValueError("duplicate trial")
        seen.add((key,seed))
        if trial.get("termination") not in ("completed","timeout","task_failure"):
            raise ValueError("invalid or interrupted trial")
        mode = key if key in ("bare","expert") else "library"
        frames = trial["frames"]
        if (trial["hz"]!=120 or not 0<len(frames)<=7200 or
                (trial["termination"]=="timeout" and len(frames)!=7200) or
                any(f.get("step")!=i or f.get("source")!="physics" or
                    f.get("invalid") is not False for i,f in enumerate(frames))):
            raise ValueError("invalid recording; do not count as failure")
        result=operation_result(task,frames,120,mode)
        if result is None:
            raise ValueError("missing evidence")
        if result and key!="expert":
            return {"screen_passed":False,"counterexample":[key,seed]}
        counts[key]+=int(result)
    if len(seen)!=30*len(BASELINES) or len(set(by_seed.values()))!=30:
        raise ValueError("need 30 distinct initial states, paired across six baselines")
    return {"screen_passed":counts["expert"]>=24,"successes":dict(counts),
            "review_required":True}


if __name__=="__main__":
    directory=Path(sys.argv[1])
    rows=(json.loads(p.read_text()) for p in sorted(directory.glob("*.json")))
    print(json.dumps(audit(rows,sys.argv[2] if len(sys.argv)>2 else "H1")))
