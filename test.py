from score import score,TASKS
import json
from pathlib import Path
A=json.loads(Path(__file__).with_name("audit.json").read_text())
for k,(asset,target,*_) in TASKS.items():
 if k!='D0':assert '/Root/'+target in A[asset]['bodies']
def frames():
 return [dict(step=i,invalid=False,new_valid_design=True,bilateral=True,lift_mm=25,tool_target_contact=i>=30,left_mm=7,right_mm=7,both_contacts=True) for i in range(100)]
assert score('D0',frames())
for key,val in [('invalid',True),('new_valid_design',False),('bilateral',False),('left_mm',0),('both_contacts',False),('tool_target_contact',False)]:
 r=frames()
 for a in r:a[key]=val
 assert not score('D0',r)
r=[dict(step=i,invalid=False,hand_target_contact=i<5,target_progress=True,passed_milestone=True,stable=True,withdrawn=i>=5,angle_error_deg=2,inside_tray=True,supported=True,travel_ratio=.9) for i in range(250)]
for t in ('C1','T1','T2'):
 assert score(t,r,mode='bare')
 assert not score(t,r[:130],mode='bare')
print('Asset targets and synthetic scoring checks passed.')
