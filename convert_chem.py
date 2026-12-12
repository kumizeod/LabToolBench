"""Offline conversion of the six ChemLab Z-up assets. Requires NumPy, SciPy and OpenUSD.
Inputs: folder/<asset slug>/{model.glb,model.urdf,geometry_manifest.json}.
The distributed USDs require no converter or network access.
"""

import hashlib, json, struct, sys, tempfile, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from pxr import Usd, UsdGeom as G, UsdPhysics as P, UsdShade as S, Gf, Sdf, Vt, Tf
from selection import INSPECTION

ROOT = Path(__file__).resolve().parent
REV = "3b67020dcccb22e60be3235f32b39d03da5959ab"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def xyz(v):
    return np.fromstring(v, sep=" ")


def origin(element):
    a = element.find("origin")
    if a is None:
        return np.zeros(3), np.zeros(3)
    return xyz(a.get("xyz", "0 0 0")), xyz(a.get("rpy", "0 0 0"))


def read_glb(path):
    raw = path.read_bytes()
    assert raw[:4] == b"glTF"
    n = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + n])
    buf = raw[28 + n :]

    def view(i):
        d = doc["bufferViews"][i]
        assert not d.get("byteStride") and d.get("buffer", 0) == 0
        off = d.get("byteOffset", 0)
        return buf[off : off + d["byteLength"]]

    def array(i):
        d = doc["accessors"][i]
        size = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[d["type"]]
        data = np.frombuffer(
            view(d["bufferView"]),
            {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[d["componentType"]],
            count=d["count"] * size,
            offset=d.get("byteOffset", 0),
        )
        return data.reshape(-1, size)

    return doc, view, array


def paint(stage, doc, view, tmp, index):
    path = f"/Root/Looks/M{index}"
    mat = S.Material.Define(stage, path)
    shader = S.Shader.Define(stage, path + "/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    ty = Sdf.ValueTypeNames
    src = doc["materials"][index]
    pbr = src.get("pbrMetallicRoughness", {})
    color = pbr.get("baseColorFactor", [1, 1, 1, 1])
    base = shader.CreateInput("diffuseColor", ty.Color3f)
    base.Set(Gf.Vec3f(*color[:3]))
    shader.CreateInput("metallic", ty.Float).Set(pbr.get("metallicFactor", 1))
    shader.CreateInput("roughness", ty.Float).Set(pbr.get("roughnessFactor", 1))
    if src.get("alphaMode") == "BLEND":
        shader.CreateInput("opacity", ty.Float).Set(color[3])
    if "baseColorTexture" in pbr:
        img = doc["images"][doc["textures"][pbr["baseColorTexture"]["index"]]["source"]]
        assert img["mimeType"] == "image/png"
        name = f"label{img['bufferView']}.png"
        (tmp / name).write_bytes(view(img["bufferView"]))
        tex = S.Shader.Define(stage, path + "/Texture")
        tex.CreateIdAttr("UsdUVTexture")
        tex.CreateInput("file", ty.Asset).Set(Sdf.AssetPath("./" + name))
        tex.CreateInput("sourceColorSpace", ty.Token).Set("sRGB")
        uv = S.Shader.Define(stage, path + "/UV")
        uv.CreateIdAttr("UsdPrimvarReader_float2")
        uv.CreateInput("varname", ty.String).Set("st")
        tex.CreateInput("st", ty.Float2).ConnectToSource(uv.CreateOutput("result", ty.Float2))
        base.ConnectToSource(tex.CreateOutput("rgb", ty.Float3))
    mat.CreateSurfaceOutput().ConnectToSource(shader.CreateOutput("surface", ty.Token))
    return mat, color


def convert(item, src, tmp):
    slug = src.name
    ident = "lab_" + slug
    meta = json.loads((src / "geometry_manifest.json").read_text())
    assert (
        meta["catalog_id"] == item["id"]
        and meta["coordinate_system"]["up_axis"] == "+Z"
        and meta["coordinate_system"]["back_axis"] == "+Y"
    )
    robot = ET.parse(src / "model.urdf")
    links = {l.get("name"): l for l in robot.findall("link")}
    parents = {j.find("child").get("link"): j for j in robot.findall("joint")}
    stage = Usd.Stage.CreateInMemory()
    G.SetStageUpAxis(stage, "Z")
    G.SetStageMetersPerUnit(stage, 1.0)
    stage.SetDefaultPrim(G.Xform.Define(stage, "/Root").GetPrim())
    # Collapse fixed subtrees into one kinematic body per URDF motion group.
    state = {}

    def resolve(name):
        if name in state:
            return state[name]
        if name not in parents:
            anchor = np.zeros(3)
            owner = "base"
            pos = anchor
        else:
            j = parents[name]
            owner, anchor, pos = resolve(j.find("parent").get("link"))
            offset, rpy = origin(j)
            assert np.allclose(rpy, 0)
            pos = pos + offset
            if j.get("type") != "fixed":
                owner = name
                anchor = pos
        state[name] = (owner, anchor, pos)
        return state[name]

    for k in links:
        resolve(k)
    bodies = {}
    for name, (owner, anchor, pos) in state.items():
        if owner not in bodies:
            path = "/Root/" + owner
            b = G.Xform.Define(stage, path)
            b.AddTranslateOp().Set(Gf.Vec3d(*anchor))
            P.RigidBodyAPI.Apply(b.GetPrim()).CreateKinematicEnabledAttr(True)
            bodies[owner] = path
        for i, c in enumerate(links[name].findall("collision")):
            loc, angles = origin(c)
            prim = c.find("geometry")[0]
            path = bodies[owner] + f"/Proxy_{name}_{i}"
            obj = {"box": G.Cube, "sphere": G.Sphere, "cylinder": G.Cylinder}[prim.tag].Define(
                stage, path
            )
            obj.AddTranslateOp().Set(Gf.Vec3d(*(pos - anchor + loc)))
            obj.AddRotateXYZOp().Set(Gf.Vec3f(*np.degrees(angles)))
            if prim.tag == "box":
                obj.CreateSizeAttr(1)
                obj.AddScaleOp().Set(Gf.Vec3f(*xyz(prim.get("size"))))
            else:
                obj.CreateRadiusAttr(float(prim.get("radius")))
                if prim.tag == "cylinder":
                    obj.CreateHeightAttr(float(prim.get("length")))
            obj.CreatePurposeAttr("guide")
            obj.CreateVisibilityAttr("invisible")
            P.CollisionAPI.Apply(obj.GetPrim())
    for name, j in parents.items():
        kind = j.get("type")
        if kind == "fixed":
            continue
        child, anchor, _ = state[name]
        parent, ref, _ = state[j.find("parent").get("link")]
        schema = P.PrismaticJoint if kind == "prismatic" else P.RevoluteJoint
        joint = schema.Define(stage, "/Root/Joints/" + j.get("name"))
        joint.CreateBody0Rel().SetTargets([bodies[parent]])
        joint.CreateBody1Rel().SetTargets([bodies[child]])
        joint.CreateLocalPos0Attr(Gf.Vec3f(*(anchor - ref)))
        joint.CreateLocalPos1Attr((0, 0, 0))
        vec = xyz(j.find("axis").get("xyz"))
        axis = int(np.argmax(abs(vec)))
        assert np.isclose(abs(vec[axis]), 1)
        joint.CreateAxisAttr("XYZ"[axis])
        if kind == "continuous":
            limits = meta["joints"][j.get("name")]["limits_rad"]
        else:
            limits = [float(j.find("limit").get(k)) for k in ("lower", "upper")]
        limits = np.array(limits) * vec[axis]
        if kind != "prismatic":
            limits = np.degrees(limits)
        joint.CreateLowerLimitAttr(float(min(limits)))
        joint.CreateUpperLimitAttr(float(max(limits)))
        # Avoid uncalibrated masses, forces and constraints between kinematic bodies.
        joint.CreateJointEnabledAttr(False)
    doc, view, array = read_glb(src / "model.glb")
    materials = [paint(stage, doc, view, tmp, i) for i in range(len(doc["materials"]))]
    seen = set()

    def visit(index, world, link):
        node = doc["nodes"][index]
        name = node.get("name", "node").removeprefix(slug + "__")
        if name in links:
            link = name
        if "matrix" in node:
            local = np.array(node["matrix"]).reshape(4, 4).T
        else:
            local = np.eye(4)
            local[:3, 3] = node.get("translation", [0, 0, 0])
            local[:3, :3] = Rotation.from_quat(
                node.get("rotation", [0, 0, 0, 1])
            ).as_matrix() @ np.diag(node.get("scale", [1] * 3))
        world = world @ local
        for sub in node.get("children", []):
            visit(sub, world, link)
        if "mesh" not in node:
            return
        seen.add(index)
        if abs(np.linalg.det(world[:3, :3])) < 1e-20:
            print("Hidden zero-scale node", name)
            return
        owner, anchor, _ = state[link] if link else ("base", np.zeros(3), None)
        for k, part in enumerate(doc["meshes"][node["mesh"]]["primitives"]):
            assert part.get("mode", 4) == 4
            attrs = part["attributes"]
            v = array(attrs["POSITION"]) @ world[:3, :3].T + world[:3, 3] - anchor
            f = array(part["indices"]).reshape(-1, 3)
            if np.linalg.det(world[:3, :3]) < 0:
                f = f[:, ::-1]
            mesh = G.Mesh.Define(
                stage, bodies[owner] + "/Visual_" + Tf.MakeValidIdentifier(name) + f"_{index}_{k}"
            )
            mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(v.astype("f")))
            mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f.flatten().astype("i")))
            mesh.CreateFaceVertexCountsAttr(Vt.IntArray(len(f), 3))
            mesh.CreateSubdivisionSchemeAttr("none")
            mesh.CreateDoubleSidedAttr(True)
            if "NORMAL" in attrs:
                normals = array(attrs["NORMAL"]) @ np.linalg.inv(world[:3, :3])
                normals /= np.maximum(1e-9, np.linalg.norm(normals, axis=1, keepdims=True))
                mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normals.astype("f")))
                mesh.SetNormalsInterpolation("vertex")
            if "TEXCOORD_0" in attrs:
                uv = array(attrs["TEXCOORD_0"]).copy()
                uv[:, 1] = 1 - uv[:, 1]
                G.PrimvarsAPI(mesh).CreatePrimvar(
                    "st", Sdf.ValueTypeNames.TexCoord2fArray, "vertex"
                ).Set(Vt.Vec2fArray.FromNumpy(uv))
            mat, color = materials[part["material"]]
            mesh.CreateDisplayColorAttr([tuple(color[:3])])
            S.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)

    basis = np.eye(4)
    if "export_yup=True" in meta.get("glb_coordinate_conversion", ""):
        basis[:3, :3] = Rotation.from_euler("x", 90, degrees=True).as_matrix()
    for node in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(node, basis, None)
    assert len(seen) == sum("mesh" in n for n in doc["nodes"])
    assert len(bodies) == 1 + item["j"]
    stage.GetRootLayer().Export(str(tmp / (ident + ".usdc")))
    archive = ROOT / "packages" / (slug + ".zip")
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for file in sorted(tmp.iterdir()):
            z.writestr(
                zipfile.ZipInfo(file.name), file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED
            )
    print(ident, len(seen), len(bodies) - 1, archive.stat().st_size)
    return dict(
        item,
        id=ident,
        source_id=item["id"],
        url=ident + ".usda",
        source_url=item["url"].replace("/main/", "/" + REV + "/"),
        path=f"assets/{slug}/{ident}.usdc",
        sha256=digest(archive),
        source_sha256={
            k: digest(src / k) for k in ("model.glb", "model.urdf", "geometry_manifest.json")
        },
        note="结构检查，关节锁定，未准入",
        components=list(links),
    )


if __name__ == "__main__":

    def load(path):
        return json.loads((ROOT / path).read_text(encoding="utf8"))

    original = {e["id"]: e for e in load("docs/chemlab-sources.json")}
    catalog = [e for e in load("catalog.json") if e["src"] != "ChemLab"]
    for key, ident in INSPECTION.items():
        with tempfile.TemporaryDirectory() as work:
            catalog.append(convert(original[key], Path(sys.argv[1]) / ident[4:], Path(work)))
    data = json.dumps(catalog, ensure_ascii=False, indent=2)
    (ROOT / "catalog.json").write_text(data + "\n", encoding="utf8")
    p = ROOT / "LabAssets.html"
    s = p.read_text(encoding="utf8")
    p.write_text(
        s[: s.index("const data=") + 11] + data + s[s.index(", $=id=>") :], encoding="utf8"
    )
