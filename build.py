"""Generate a passive tool calibration fixture or a single-instrument inspection scene.
All distances in the spec are mm, stage units m. Includes a fixed-base FR3 with a parallel hand.
"""
import json,sys,os
from layout import add_robot, add_stand
from pathlib import Path
from pxr import Usd,UsdGeom as G,UsdPhysics as P,UsdLux,Gf
root=Path(__file__).resolve().parent
def cube(stage,path,center,size,color):
 c=G.Cube.Define(stage,path)
 c.CreateSizeAttr(1)
 c.AddTranslateOp().Set(Gf.Vec3d(*(x/1000 for x in center)))
 c.AddScaleOp().Set(Gf.Vec3f(*(x/1000 for x in size)))
 c.CreateDisplayColorAttr([color])
 P.CollisionAPI.Apply(c.GetPrim())
 return c.GetPrim()
def dynamic(prim,kg):
 P.RigidBodyAPI.Apply(prim)
 P.MassAPI.Apply(prim).CreateMassAttr(kg)
def make(target,spec=None):
 # Anonymous USD layers resolve ./ references relative to the working directory.
 cwd=Path.cwd()
 spec=Path(spec).resolve() if spec else None
 try:
  os.chdir(root)
  _make(target,spec)
 finally:
  os.chdir(cwd)

def _make(target,spec):
 s=Usd.Stage.CreateInMemory()
 s.SetDefaultPrim(G.Xform.Define(s,'/World').GetPrim())
 G.SetStageMetersPerUnit(s,1);G.SetStageUpAxis(s,G.Tokens.z)
 scene=P.Scene.Define(s,'/World/Physics')
 scene.CreateGravityDirectionAttr((0,0,-1));scene.CreateGravityMagnitudeAttr(9.81)
 UsdLux.DomeLight.Define(s,'/World/Light').CreateIntensityAttr(700)
 add_robot(s)
 gray=(.32,.43,.5)
 cube(s,'/World/Table',(300,0,-25),(1400,1000,50),(.77,.80,.81))
 if target!='D0':
  a=json.loads((root/'audit.json').read_text())[target]
  from selection import STAND_XY
  stand=add_stand(s)
  if target in STAND_XY:
   stand.GetPrim().GetAttribute("xformOp:translate").Set(Gf.Vec3d(*STAND_XY[target],0))
  if not (root/a['root']).exists():raise FileNotFoundError('Run python unpack.py '+target)
  s.DefinePrim('/World/Stand/Device','Xform').GetReferences().AddReference('./'+a['root'])
 else:
  # Two spring-return buttons in square recesses. Downward stroke 8 mm.
  pitch=48;w=12
  for i,(x0,x1) in enumerate([(-80,-30),(-18,18),(30,80)]):
   cube(s,f'/World/Wall{i}',(480+(x0+x1)/2,0,35),(x1-x0,100,70),gray)
  for i,y in enumerate([-28,28]):
   cube(s,f'/World/Side{i}',(480,y,35),(60,44,70),gray)
  for i,x in enumerate([480-pitch/2,480+pitch/2]):
   path=f'/World/Button{i}'
   b=G.Xform.Define(s,path);b.AddTranslateOp().Set((x/1000,0,.045))
   cube(s,path+'/Pad',(0,0,0),(10,10,6),(.05,.59,.55))
   dynamic(b.GetPrim(),.01)
   j=P.PrismaticJoint.Define(s,f'/World/Slide{i}')
   j.CreateBody1Rel().SetTargets([path]);j.CreateAxisAttr('Z')
   j.CreateLocalPos0Attr((x/1000,0,.045));j.CreateLocalPos1Attr((0,0,0))
   j.CreateLowerLimitAttr(-.008);j.CreateUpperLimitAttr(0)
   drive=P.DriveAPI.Apply(j.GetPrim(),'linear')
   drive.CreateTypeAttr('force');drive.CreateTargetPositionAttr(0)
   drive.CreateStiffnessAttr(400);drive.CreateDampingAttr(3)
  if spec:
   # Restricted baseline design family. One contiguous rigid body on the table.
   d=json.loads(Path(spec).read_text());a,t,h=[float(d[k]) for k in ('pitch','width','length')]
   if not (20<=a<=90 and 3<=t<=14 and 15<=h<=70):raise ValueError('tool dimensions')
   tool=G.Xform.Define(s,'/World/Tool')
   tool.AddTranslateOp().Set((.34,-.23,.0005))
   orange=(.98,.42,.07)
   cube(s,'/World/Tool/Bridge',(0,0,h+5),(a+t,24,10),orange)
   cube(s,'/World/Tool/Grip',(0,0,h+30),(36,24,40),orange)
   for i,x in enumerate([-a/2,a/2]):
    cube(s,f'/World/Tool/Tip{i}',(x,0,h/2),(t,t,h),orange)
   dynamic(tool.GetPrim(),((a+t)*24*10+36*24*40+2*t*t*h)*1.2e-6)
 file=root/(target+'.usda')
 # Viewer-only layer. The simulator mutes this layer before any physics step.
 tasks=json.loads((root/'tasks.json').read_text())
 for key in ('T1','T2','T3','T4','T5','T6'):
  if tasks[key][0]==target:
   layer=s.GetRootLayer()
   layer.subLayerPaths=['./guides/marks/'+key+'.usda']
   data=layer.customLayerData
   data['cameraSettings']['boundCamera']='/World/Guide/Detail'
   layer.customLayerData=data
   break
 s.GetRootLayer().Export(str(file))
 test=Usd.Stage.Open(str(file))
 assert test.GetPrimAtPath('/World/Table')
 if target!='D0':assert test.GetPrimAtPath('/World/Stand/Device/base').HasAPI(P.RigidBodyAPI)
 print(file)
if __name__=='__main__':
 if sys.argv[1:]==['--all']:
  for name in json.loads((root/'audit.json').read_text()):make(name)
  make('D0',root/'reference.json')
 else:make(*sys.argv[1:])
