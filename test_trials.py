"""Test only the count gate, not a controller or measured result."""
import hashlib
from unittest.mock import patch
from check_trials import BASELINES, audit


def trials(successes=24):
    for seed in range(30):
        for key in BASELINES:
            yield dict(task="H1",seed=seed,baseline=key,hz=120,
                       initial_state_sha256=hashlib.sha256(str(seed).encode()).hexdigest(),
                       termination="completed",frames=[dict(source="physics",step=0,invalid=False,
                                                            mock=key=="expert" and seed<successes)])


def reject(rows):
    try:
        audit(rows)
    except ValueError:
        return
    raise AssertionError("incomplete or unpaired data accepted")


with patch("check_trials.operation_result", side_effect=lambda task, frames, *args: frames[0]["mock"]):
    assert audit(trials())["screen_passed"]
    assert not audit(trials(23))["screen_passed"]
    rows=list(trials())
    reject(rows[:-1])
    reject(rows+[rows[0]])
    reject([dict(rows[0],termination="crash")]+rows[1:])
    reject([dict(rows[0],initial_state_sha256="a"*64)]+rows[1:])
    for key in ("bare","hook"):
        test=list(trials())
        test[BASELINES.index(key)]["frames"][0]["mock"]=True
        assert audit(test)["counterexample"]==[key,0]
print("Trial count logic passed (mocked results).")
