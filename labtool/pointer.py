"""Kinematic illustration in a USD session layer. No physics or robot commands."""
from pxr import Gf, Usd, UsdGeom as G, UsdShade as S, Sdf

V = Gf.Vec3d
DURATION = 8.0
# World metres. Desired touch locations are snapped to visual mesh vertices.
TOUCH = {
    "T1": (.471, 0, .095), "T2": (.596, -.099, .091),
    "T3": (.496, -.010, .409), "T4": (.511, 0, .205),
    "T5": (.542, -.003, .230), "T6": (.48, -.14, .2475),
}
# Joint frames transformed from the asset into workcell coordinates.
ROTATE = {
    "T2": ((.612, -.099, .081), (0, -1, 0), 90, .045),
    "T3": ((.518433, -.010472, .4085), (-.848048, -.529919, 0), -80, .030),
    "T5": ((.539, -.0031, .228), (0, 1, 0), -75, .014),
}


def smooth(t, a, b):
    u = min(1., max(0., (t-a)/(b-a)))
    return u*u*(3-2*u)


def shift(v):
    return Gf.Matrix4d(1).SetTranslate(v)


def finish(stage, name, color, glow):
    mat = S.Material.Define(stage, "/World/Guide/" + name)
    sh = S.Shader.Define(stage, mat.GetPath().AppendChild("Surface"))
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(color)
    sh.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(glow)
    sh.CreateOutput("surface", Sdf.ValueTypeNames.Token)
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return mat


def pointer(stage, size):
    # Extruded cursor with a tapered tip at its local origin. White face, slate sides.
    root = G.Xform.Define(stage, "/World/Guide/Pointer")
    mesh = G.Mesh.Define(stage, root.GetPath().AppendChild("Arrow"))
    outline = [(0,0),(-.34,-.63),(-.12,-.55),(-.12,-1),
               (.12,-1),(.12,-.55),(.34,-.63)]
    mesh.CreatePointsAttr([(size*x,size*y,size*(z if j else 0))
                           for z in (.07,.01) for j,(x,y) in enumerate(outline)])
    faces = [(0,1,2),(0,2,5),(0,5,6),(2,3,4,5)]
    faces += [tuple(i+7 for i in reversed(f)) for f in faces]
    faces += [(i,i+7,(i+1)%7+7,(i+1)%7) for i in range(7)]
    mesh.CreateSubdivisionSchemeAttr("none")
    mesh.CreateFaceVertexCountsAttr([len(f) for f in faces])
    mesh.CreateFaceVertexIndicesAttr([i for f in faces for i in f])
    mesh.CreateDoubleSidedAttr(True)
    mesh.CreateDisplayColorAttr([(.93,.95,1)])
    api = S.MaterialBindingAPI.Apply(mesh.GetPrim())
    api.Bind(finish(stage,"Slate",(.09,.12,.17),(.015,.02,.03)))
    face = api.CreateMaterialBindSubset("Front", [0,1,2,3])
    S.MaterialBindingAPI.Apply(face.GetPrim()).Bind(
        finish(stage,"Porcelain",(.91,.94,.99),(.32,.32,.34)))
    return root.AddTransformOp()


class Illustration:
    def __init__(self, stage, task, target):
        self.task = task
        stage.SetEditTarget(stage.GetSessionLayer())
        get = stage.GetPrimAtPath
        for p in get("/World/Guide").GetChildren():
            if p.IsA(G.Cone) or p.IsA(G.Cylinder):
                G.Imageable(p).MakeInvisible()
        self.body = get("/World/Stand/Device/"+target)
        now = Usd.TimeCode.Default()
        parent = G.Xformable(self.body.GetParent()).ComputeLocalToWorldTransform(now)
        self.inv = parent.GetInverse()
        self.start = G.Xformable(self.body).ComputeLocalToWorldTransform(now)
        visual = G.Mesh(self.body.GetChild("Visual"))
        matrix = visual.ComputeLocalToWorldTransform(now)
        self.vertices = [matrix.Transform(V(p)) for p in visual.GetPointsAttr().Get()]
        self.touch = min(self.vertices, key=lambda p:(p-V(*TOUCH[task])).GetLength())
        self.move = G.Xformable(self.body).MakeMatrixXform()
        cam = G.Camera(get("/World/Guide/Detail"))
        if task in ROTATE:
            center, axis, self.angle, self.size = ROTATE[task]
            self.center = V(*center)
            self.axis = V(*axis).GetNormalized()
            look = self.center
            if task == "T3":
                look += self.axis*.018
            eye = look + self.axis*(self.size*5.5) + V(0,0,self.size*.85)
            # A contrasting index makes even an untextured round knob readable.
            marker = G.Sphere.Define(stage,"/World/Guide/Index")
            marker.CreateRadiusAttr(self.size*.052)
            S.MaterialBindingAPI.Apply(marker.GetPrim()).Bind(
                finish(stage,"IndexInk",(.008,.018,.04),(0,0,0)))
            self.index = marker.AddTranslateOp()
        else:
            self.size = .104
            tray = G.Cube(get("/World/Guide/TrayMarker"))
            bounds = G.BBoxCache(now, ["default"]).ComputeWorldBound(tray.GetPrim()).ComputeAlignedRange()
            bottom = min(p[2] for p in self.vertices)
            self.delta = bounds.GetMidpoint() - (Gf.Range3d(
                V(*(min(c) for c in zip(*self.vertices))),
                V(*(max(c) for c in zip(*self.vertices)))).GetMidpoint())
            self.delta[2] = bounds.GetMax()[2] - bottom
            self.lift = {"T1":.145,"T4":.129,"T6":.19}[task]
            look, eye = V(.48,-.14,.19), V(-.19,-.99,1.13)
        self.cam = Gf.Matrix4d().SetLookAt(eye,look,V(0,0,1)).GetInverse()
        cam.GetPrim().GetAttribute("xformOp:transform").Set(self.cam)
        cam.GetFocalLengthAttr().Set({"T2": 15, "T3": 19, "T5": 23}.get(task, 17))
        self.cursor = pointer(stage,self.size)
        # Cursor points up and right, its tail tilted towards the viewer.
        self.orient = Gf.Matrix4d().SetRotate(Gf.Rotation(V(1,0,0),-27)) * (
            Gf.Matrix4d().SetRotate(Gf.Rotation(V(0,0,1),-34))) * Gf.Matrix4d(
                self.cam.ExtractRotationMatrix(), V(0))
        self.update(0)

    def update(self, t):
        if self.task in ROTATE:
            rot = Gf.Rotation(self.axis,self.angle*smooth(t,1.45,4.95))
            change = shift(-self.center)*Gf.Matrix4d().SetRotate(rot)*shift(self.center)
        else:
            up = smooth(t,1.45,2.55)
            across = smooth(t,2.55,3.85)
            down = smooth(t,3.85,4.95)
            change = shift(V(self.delta[0]*across,self.delta[1]*across,
                             self.lift*(up-down)+self.delta[2]*down))
        tip = change.Transform(self.touch)
        gap = 1-smooth(t,.18,1.22)+smooth(t,5.15,5.95)
        offset = self.cam.TransformDir(V(-.47,-.34,.69))*self.size*gap
        self.move.Set(self.start*change*self.inv)
        self.cursor.Set(self.orient*shift(tip+offset))
        if self.task in ROTATE:
            self.index.Set(tip)
        return ("Approach" if t<1.22 else "Contact" if t<1.45 else
                "Turn" if t<4.95 and self.task in ROTATE else
                "Lift" if t<2.55 else "Transfer" if t<3.85 else "Lower" if t<4.95
                else "Release" if t<5.95 else "Hold")


def closest_surface(mesh, hint):
    """Project a world-space contact onto a visible triangle or its boundary."""
    world = mesh.ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    points = [world.Transform(V(x)) for x in mesh.GetPointsAttr().Get()]
    indices = mesh.GetFaceVertexIndicesAttr().Get()
    best = min(points, key=lambda x: (x-hint).GetLength())
    start = 0
    for count in mesh.GetFaceVertexCountsAttr().Get():
        a = points[indices[start]]
        for j in range(start+1, start+count-1):
            b, c = points[indices[j]], points[indices[j+1]]
            u, v, w = b-a, c-a, hint-a
            det = (u*u)*(v*v)-(u*v)**2
            if det > 1e-22:
                x = ((w*u)*(v*v)-(w*v)*(u*v))/det
                y = ((w*v)*(u*u)-(w*u)*(u*v))/det
                if min(x, y, 1-x-y) >= 0:
                    projected = a+x*u+y*v
                    if (projected-hint).GetLength() < (best-hint).GetLength():
                        best = projected
                    continue
            for origin, d in ((a,u),(a,v),(b,c-b)):
                if d*d > 0:
                    edge = origin + d*max(0., min(1., ((hint-origin)*d)/(d*d)))
                    if (edge-hint).GetLength() < (best-hint).GetLength():
                        best = edge
        start += count
    return best


class AccessDemo:
    """Show access and return. Kinematic only, no observation or scoring."""
    def __init__(self, stage, task):
        from labtool.operations import MOTION
        target, hint, pivot, amount, look, offset = MOTION[task]
        stage.SetEditTarget(stage.GetSessionLayer())
        G.Xform.Define(stage, "/World/Guide")
        now = Usd.TimeCode.Default()
        if task == "CHEM-103":
            # The upstream shell has no articulation. A removable accessory
            # represents a port cover, not an electrical connection.
            cover = G.Cube.Define(stage, "/World/Guide/PortCover")
            cover.CreateSizeAttr(1)
            self.body = cover.GetPrim()
            self.start = Gf.Matrix4d().SetScale(V(.010,.052,.019))*shift(V(.337,0,.077))
            self.touch = V(*hint)
        else:
            self.body = stage.GetPrimAtPath("/World/Stand/Device/"+target)
            self.start = G.Xformable(self.body).ComputeLocalToWorldTransform(now)
            points = []
            for p in Usd.PrimRange(self.body):
                if p.IsA(G.Mesh) and p.GetName().startswith("Visual"):
                    mesh = G.Mesh(p)
                    points.append(closest_surface(mesh,V(*hint)))
            self.touch = min(points, key=lambda v: (v-V(*hint)).GetLength())
        S.MaterialBindingAPI.Apply(self.body).Bind(
            finish(stage,"GoalTeal",(.015,.52,.45),(0,.085,.08)), S.Tokens.strongerThanDescendants)
        self.inv = G.Xformable(self.body.GetParent()).ComputeLocalToWorldTransform(now).GetInverse()
        self.move = G.Xformable(self.body).MakeMatrixXform()
        self.pivot = V(*pivot) if pivot else None
        self.axis = V(0,0,1) if task == "CHEM-160" else V(0,1,0)
        self.amount = amount
        self.cam = Gf.Matrix4d().SetLookAt(V(*look)+V(*offset), V(*look), V(0,0,1)).GetInverse()
        camera = G.Camera.Define(stage,"/World/Guide/Detail")
        camera.AddTransformOp().Set(self.cam)
        camera.CreateClippingRangeAttr((.001,20))
        camera.CreateFocalLengthAttr(14 if task == "CHEM-067" else 16)
        self.size = V(*offset).GetLength()*.085
        self.cursor = pointer(stage,self.size)
        self.orient = (Gf.Matrix4d().SetRotate(Gf.Rotation(V(1,0,0),-27)) *
                       Gf.Matrix4d().SetRotate(Gf.Rotation(V(0,0,1),-34)) *
                       Gf.Matrix4d(self.cam.ExtractRotationMatrix(),V(0)))
        self.update(0)

    def update(self, t):
        u = smooth(t,1.45,2.95)-smooth(t,3.45,4.95)
        if self.pivot is None:
            change = shift(V(*self.amount)*u)
        else:
            rotation = Gf.Matrix4d().SetRotate(Gf.Rotation(self.axis,self.amount*u))
            change = shift(-self.pivot)*rotation*shift(self.pivot)
        gap = 1-smooth(t,.18,1.22)+smooth(t,5.15,5.95)
        tip = change.Transform(self.touch) + self.cam.TransformDir(V(-.47,-.34,.69))*self.size*gap
        self.move.Set(self.start*change*self.inv)
        self.cursor.Set(self.orient*shift(tip))
        return ("Approach" if t<1.22 else "Contact" if t<1.45 else "Open" if t<2.95
                else "Access" if t<3.45 else "Reseat" if t<4.95 else "Release" if t<5.95 else "Hold")
