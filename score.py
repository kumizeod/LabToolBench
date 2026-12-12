"""Offline example. Inputs MUST come from a trusted simulator-side recorder."""
from pathlib import Path
import sys,json,math
TASKS=json.loads(Path(__file__).with_name("tasks.json").read_text())
def score(task,frames,hz=120,mode="design"):
    kind=TASKS[task][2]
    assert mode in ("design","library","bare","expert")
    if not frames or len(frames)>60*hz:return False
    def num(row,k):
        v=row[k]
        if type(v) not in (int,float) or not math.isfinite(v):raise ValueError(k)
        return v
    def flag(row,k):
        if type(row[k]) is not bool:raise ValueError(k)
        return row[k]
    held=settled=0
    picked=used=changed=False
    tool=mode!="bare"
    for i,f in enumerate(frames):
        if num(f,'step')!=i or flag(f,'invalid'):return False
        if tool:
            if mode=='design' and not flag(f,'new_valid_design'):return False
            grip=flag(f,'bilateral') and num(f,'lift_mm')>=20
            held=held+1 if grip else 0
            picked |= held>=math.ceil(.2*hz)
            contact=picked and grip and flag(f,'tool_target_contact')
        else:contact=flag(f,'hand_target_contact')
        if kind=='press':
            ok=contact and min(num(f,'left_mm'),num(f,'right_mm'))>=6 and flag(f,'both_contacts')
        else:
            used |= contact and flag(f,'target_progress')
            changed |= used and flag(f,'passed_milestone')
            if kind=='rotate': goal=abs(num(f,'angle_error_deg'))<=3
            elif kind=='place': goal=flag(f,'inside_tray') and flag(f,'supported')
            else: goal=num(f,'travel_ratio')>=.8
            ok=changed and goal and flag(f,'stable') and flag(f,'withdrawn')
        settled=settled+1 if ok else 0
    return settled>=math.ceil(hz*(.5 if kind=='press' else 2))
if __name__=='__main__':
    d=json.load(open(sys.argv[1]))
    print(json.dumps({'success':score(d['task'],d['frames'],d['hz'],d['mode'])}))
