"""Contract tests only. Synthetic telemetry is not a physical validation."""
from copy import deepcopy
from labtool.operations import GOALS, EXTRA
from score import operation_result, score

for task, (_, event, outcome, guard) in GOALS.items():
    data = [dict(step=i, invalid=False, hand_target_contact=i in (1,2),
                 withdrawn=i>=3, stable=True, released=i>=3, source="instrument_observer",
                 observation={"ready_at_start": True, event:i==2, outcome:i>=3, guard:True})
            for i in range(23)]

    def evaluate(rows):
        return operation_result(task, rows, 10, "bare")

    assert not score(task, [dict(f, source="guide") for f in data], 10, "bare")
    assert evaluate([dict(f, observation={}) for f in data]) is None
    if task in EXTRA:
        assert evaluate(data) is None
        continue
    assert evaluate(data) is True
    assert evaluate(data[:-1]) is False
    for step, key, value in [(0,outcome,True),(5,guard,False),(1,outcome,True),
                             (2,event,False),(22,outcome,False)]:
        bad = deepcopy(data)
        bad[step]["observation"][key] = value
        assert evaluate(bad) is False
    assert evaluate([dict(f, released=False) for f in data]) is False
    assert evaluate([dict(f, hand_target_contact=False) for f in data]) is False
print("Operation evidence checks passed.")
