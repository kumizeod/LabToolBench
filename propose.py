"""Geometric proposal only. Run from this directory with numpy and usd-core."""
from pxr import Usd, UsdGeom as G
import numpy as np
import json
from layout import add_robot,add_stand
source='assets/dry_block_heater/simready_usd/lab_dry_block_heater.usd'
s=Usd.Stage.Open(source)
assert G.GetStageMetersPerUnit(s)==1 and G.GetStageUpAxis(s)=='Z'
p=s.GetPrimAtPath('/Root/heating_block_1/Visual')
m=np.array(G.Xformable(p).ComputeLocalToWorldTransform(Usd.TimeCode.Default()))
v=np.array(p.GetAttribute('points').Get(),dtype=float)@m[:3,:3]*1000+m[3,:3]*1000
# This mesh has a regular grid of circular rings. Find matching levels.
levels,counts=np.unique(v[:,2].round(3),return_counts=True)
def clusters(a):
 a=np.sort(a)
 return np.split(a,np.where(np.diff(a)>2.5)[0]+1)
rings=[]
for z in levels[counts>=24*12]:
 a=v[np.isclose(v[:,2],z,atol=.001)]
 xs,ys=[clusters(a[:,i]) for i in (0,1)]
 if (len(xs),len(ys))!=(6,4):continue
 x,y=[np.array([c.mean() for c in groups]) for groups in (xs,ys)]
 r=np.hypot(abs(a[:,0,None]-x).min(1),abs(a[:,1,None]-y).min(1))
 if np.ptp(r)<.02:rings.append((z,x,y,r.mean()))
lo,hi=max([(l,h) for l in rings for h in rings if h[0]>l[0] and abs(l[3]-h[3])<.01],key=lambda pair:pair[1][0]-pair[0][0])
z,x,y,r=hi
top=v[:,2].max()
# Assumed 60 mm center spacing budget, radial error allowance and 0.3 mm reserve.
span=max(i-j for i in x for j in x if i>j and abs(i+j)<.01 and i-j<=60)
pitch=y[2]-y[1]
pin=max(d for d in range(2,15) if d/2+1.0+.3<r*np.cos(np.pi/24))
depth=int(top-lo[0]-3)
assert depth>0
data=dict(mm=True,ring_radius=r,straight_depth=z-lo[0],pin_diameter=pin,insert_depth=depth,jaw_center_span=span,row_pitch=pitch,center=[x.mean(),y.mean(),top])
print(data)
open('proposal.json','w').write(json.dumps(data,indent=2))
open('tip.scad','w').write(f'''// One tip, two copies required. No mounting interface. mm.
$fn=64;
union(){{
 translate([0,0,6]) cube([10,{pitch+10},6],center=true);
 for(y=[{-pitch/2},{pitch/2}]) translate([0,y,{-depth}]) cylinder(d={pin},h={depth+4});
}}
''')
# Visual-only overlay, no attachment or constraints.
out=Usd.Stage.CreateInMemory()
G.SetStageUpAxis(out,G.Tokens.z);G.SetStageMetersPerUnit(out,1)
out.SetDefaultPrim(G.Xform.Define(out,'/World').GetPrim())
add_robot(out)
add_stand(out)
out.DefinePrim('/World/Stand/Device','Xform').GetReferences().AddReference('./'+source)
for i,xx in enumerate([x.mean()-span/2,x.mean()+span/2]):
 for j,yy in enumerate(y[1:3]):
  c=G.Cylinder.Define(out,f'/World/Stand/Tips/Jaw{i}/Pin{j}')
  c.CreateRadiusAttr(pin/2000);c.CreateHeightAttr((depth+4)/1000)
  c.AddTranslateOp().Set((xx/1000,yy/1000,(top+(4-depth)/2)/1000))
  c.CreateDisplayColorAttr([(1,.32,.03)])
 c=G.Cube.Define(out,f'/World/Stand/Tips/Jaw{i}/Bridge')
 c.CreateSizeAttr(1);c.AddTranslateOp().Set((xx/1000,y.mean()/1000,(top+6)/1000))
 c.AddScaleOp().Set((.010,(pitch+10)/1000,.006));c.CreateDisplayColorAttr([(1,.32,.03)])
G.Imageable(out.GetPrimAtPath('/World/Stand/Device/clear_lid')).MakeInvisible()
out.GetRootLayer().Export('preview.usda')
check=Usd.Stage.Open('preview.usda')
assert check.GetPrimAtPath('/World/Stand/Device/heating_block_1/Visual')
