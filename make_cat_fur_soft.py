#!/usr/bin/env python3
"""Add short soft dense cartoon fur to the original cat."""
import bpy, bmesh, math, random, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT_BLEND = "/workspace/blender-cat/cat-fur.blend"
OUT_PNG = "/workspace/blender-cat/cat-fur.png"
SRC = "/workspace/blender-cat/cat.blend"

random.seed(7)
bpy.ops.wm.open_mainfile(filepath=SRC)
scene = bpy.context.scene

cat = bpy.data.objects["CatBody"]
tail = bpy.data.objects["Tail"]

# Convert tail curve to mesh
bpy.ops.object.select_all(action="DESELECT")
tail.select_set(True)
bpy.context.view_layer.objects.active = tail
bpy.ops.object.convert(target="MESH")
tail = bpy.context.object
tail.name = "Tail"
for p in tail.data.polygons:
    p.use_smooth = True

# ---- materials for fur strands ----
def solid_mat(name, color, rough=0.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.15
    return m

HAIR_O = solid_mat("FurStrandOrange", (0.93, 0.34, 0.05), 0.72)
HAIR_C = solid_mat("FurStrandCream", (0.97, 0.91, 0.80), 0.75)

# Cream mask matching original shader regions
regions = [
    ((0, -0.62, 1.20), (0.60, 0.62, 0.92)),
    ((-0.40, -0.80, 0.18), (0.40, 0.55, 0.22)),
    ((0.40, -0.80, 0.18), (0.40, 0.55, 0.22)),
    ((-0.38, -0.62, 0.75), (0.30, 0.40, 0.62)),
    ((0.38, -0.62, 0.75), (0.30, 0.40, 0.62)),
]

def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)

def cream_amount(p, n):
    mx = 0.0
    for c, r in regions:
        d = math.sqrt(sum(((p[i] - c[i]) / r[i]) ** 2 for i in range(3)))
        m = 1.0 - smoothstep(0.92, 1.05, d)
        if m > mx:
            mx = m
    gate = 1.0 - smoothstep(0.05, 0.30, n.y)  # from 0.30 -> 0, to 0 -> 1
    # original: From Min 0.30 To Min 0.0, From Max 0.05 To Max 1.0
    return mx * gate

def in_face_clear(p):
    # keep eyes, nose, muzzle front clear of fur
    # head center ~ (0, -0.15, 2.85)
    if p.z > 2.15 and p.y < -0.55 and abs(p.x) < 0.85:
        return True
    if p.z > 2.35 and p.y < -0.35 and abs(p.x) < 0.55:
        return True
    return False

def sample_faces(obj, density, accept):
    """Return list of (pos, normal) sampled on surface."""
    mesh = obj.data
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted().transposed()
    samples = []
    for poly in mesh.polygons:
        verts = [mw @ mesh.vertices[i].co for i in poly.vertices]
        # triangulate fan
        for k in range(1, len(verts) - 1):
            a, b, c = verts[0], verts[k], verts[k + 1]
            area = (b - a).cross(c - a).length * 0.5
            n = (b - a).cross(c - a)
            if n.length < 1e-9:
                continue
            n.normalize()
            count_f = area * density
            count = int(count_f) + (1 if random.random() < (count_f - int(count_f)) else 0)
            for _ in range(count):
                r1 = math.sqrt(random.random())
                r2 = random.random()
                p = a * (1 - r1) + b * (r1 * (1 - r2)) + c * (r1 * r2)
                if accept(p, n):
                    samples.append((p, n.copy()))
    return samples

def body_density_weight(p, n):
    if in_face_clear(p):
        return 0.0
    # underside less
    if p.z < 0.12:
        return 0.15
    return 1.0

# Build strands
def add_strand(bm, root, normal, length, radius, flow, mat_index, bend=0.55, sides=3):
    """Short soft strand: leaves surface at an angle and curves along flow."""
    n = normal.normalized()
    f = flow - n * flow.dot(n)
    if f.length < 1e-5:
        f = Vector((0, 0, -1)) - n * n.z * -1
        f = Vector((0, 1, -0.4))
        f = f - n * f.dot(n)
    if f.length < 1e-5:
        f = n.orthogonal()
    f.normalize()

    # slight random tilt
    side = n.cross(f)
    if side.length < 1e-5:
        side = n.orthogonal()
    side.normalize()

    # points along strand
    segs = 4
    pts = []
    for i in range(segs + 1):
        t = i / segs
        # start outward, then bend toward flow
        outward = (1.0 - bend) * 0.55 + 0.15
        # position
        along_n = length * (outward * t + 0.25 * t * (1 - t))
        along_f = length * bend * (t ** 1.35)
        p = root + n * along_n + f * along_f
        # tiny lift so root is slightly inside? keep on surface
        pts.append(p)

    # build tube
    rings = []
    for i, p in enumerate(pts):
        t = i / segs
        if i < segs:
            tang = (pts[i + 1] - p)
        else:
            tang = (p - pts[i - 1])
        if tang.length < 1e-8:
            tang = n
        tang.normalize()
        # frame
        ref = side if abs(tang.dot(side)) < 0.9 else n
        u = tang.cross(ref)
        if u.length < 1e-6:
            u = tang.orthogonal()
        u.normalize()
        v = tang.cross(u).normalized()
        rad = radius * (1.0 - 0.82 * t)  # taper, not to zero so tip stays soft
        if i == segs:
            rad = radius * 0.22
        ring = []
        for s in range(sides):
            ang = 2 * math.pi * s / sides
            ring.append(bm.verts.new(p + (u * math.cos(ang) + v * math.sin(ang)) * rad))
        rings.append(ring)
    for i in range(segs):
        for s in range(sides):
            s2 = (s + 1) % sides
            try:
                face = bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
                face.material_index = mat_index
                face.smooth = True
            except ValueError:
                pass
    # tip cap
    try:
        tip = bm.faces.new(rings[-1])
        tip.material_index = mat_index
        tip.smooth = True
    except ValueError:
        pass

def flow_for(p, n, kind="body"):
    # default flow: downward, slightly back
    base = Vector((0.0, 0.25, -1.0))
    if kind == "tail":
        # along tail is hard; use downward + away
        base = Vector((0.15, 0.1, -0.85))
    if kind == "head":
        # flow back/down from crown
        base = Vector((0.0, 0.6, -0.5))
    # ears: outward/up a bit
    if kind == "ear":
        base = Vector((0.0, 0.2, 0.6))
    return base

def build_fur(name, samples, length, radius, kind, cream_fn=None, length_var=0.25):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for p, n in samples:
        L = length * (1.0 + random.uniform(-length_var, length_var))
        R = radius * (1.0 + random.uniform(-0.15, 0.2))
        fl = flow_for(p, n, kind)
        # randomize flow a little
        fl = fl + Vector((random.uniform(-0.25, 0.25), random.uniform(-0.2, 0.2), random.uniform(-0.15, 0.15)))
        mi = 0
        if cream_fn and cream_fn(p, n) > 0.55:
            mi = 1
        add_strand(bm, p + n * 0.002, n, L, R, fl, mi, bend=0.62, sides=3)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(HAIR_O)
    mesh.materials.append(HAIR_C)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return obj

# Sample body
body_samples = sample_faces(cat, density=780.0, accept=lambda p, n: body_density_weight(p, n) > 0.5 or (body_density_weight(p, n) > 0 and random.random() < body_density_weight(p, n)))
print("body samples", len(body_samples))

# back extra
back_samples = sample_faces(cat, density=420.0, accept=lambda p, n: (p.y > 0.05 and p.z > 0.7 and not in_face_clear(p)) or (p.z > 3.15 and p.y > -0.15 and abs(p.x) < 0.9))
print("back samples", len(back_samples))

# cheek subtle: side cheeks, not front muzzle
cheek_samples = sample_faces(cat, density=140.0, accept=lambda p, n: abs(p.x) > 0.55 and 2.25 < p.z < 2.85 and -0.85 < p.y < -0.15)
print("cheek samples", len(cheek_samples))

# ears subtle outer
ear_samples = sample_faces(cat, density=120.0, accept=lambda p, n: p.z > 3.45 and abs(p.x) > 0.35)
print("ear samples", len(ear_samples))

tail_samples = sample_faces(tail, density=700.0, accept=lambda p, n: True)
print("tail samples", len(tail_samples))

fur_body = build_fur("FurBody", body_samples, length=0.058, radius=0.0080, kind="body", cream_fn=cream_amount, length_var=0.22)
fur_back = build_fur("FurBack", back_samples, length=0.080, radius=0.0085, kind="body", cream_fn=cream_amount, length_var=0.25)
fur_cheek = build_fur("FurCheek", cheek_samples, length=0.040, radius=0.0055, kind="head", cream_fn=cream_amount, length_var=0.2)
fur_ear = build_fur("FurEar", ear_samples, length=0.038, radius=0.0050, kind="ear", length_var=0.2)
fur_tail = build_fur("FurTail", tail_samples, length=0.085, radius=0.0085, kind="tail", length_var=0.28)

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1400
scene.render.resolution_y = 1400
scene.eevee.taa_render_samples = 64
scene.render.filepath = "/workspace/blender-cat/cat-fur.png"
scene.render.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)
print("TEST_RENDERED")
# don't overwrite delivery yet
pass
print("DONE")


# ---- Bake orange/cream into vertex colors so GLB stores the body color ----
def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

def set_vertex_color_material(mat, attr_name="FurColor"):
    nt = mat.node_tree
    bsdf = principled(mat)
    for l in list(nt.links):
        if l.to_socket == bsdf.inputs["Base Color"]:
            nt.links.remove(l)
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = attr_name
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Base Color"].default_value = (0.95, 0.36, 0.05, 1)

def paint_body_colors(obj, attr_name="FurColor", force_orange=False):
    mesh = obj.data
    if attr_name in mesh.color_attributes:
        mesh.color_attributes.remove(mesh.color_attributes[attr_name])
    ca = mesh.color_attributes.new(name=attr_name, type="FLOAT_COLOR", domain="POINT")
    mw = obj.matrix_world
    nmat = mw.to_3x3().inverted().transposed()
    orange = (0.95, 0.36, 0.05)
    cream = (0.99, 0.92, 0.80)
    for i, v in enumerate(mesh.vertices):
        p = mw @ v.co
        n = (nmat @ v.normal).normalized()
        t = 0.0 if force_orange else cream_amount(p, n)
        col = tuple(orange[k] * (1 - t) + cream[k] * t for k in range(3))
        ca.data[i].color = (*col, 1.0)
    mesh.color_attributes.active_color = ca

orange_mat = bpy.data.materials.get("FurOrange")
paint_body_colors(cat, force_orange=False)
paint_body_colors(tail, force_orange=True)
if orange_mat:
    set_vertex_color_material(orange_mat, "FurColor")

scene.render.filepath = "/workspace/blender-cat/cat-fur.png"
bpy.ops.render.render(write_still=True)
print("FINAL_RENDERED")

bpy.ops.wm.save_as_mainfile(filepath="/workspace/blender-cat/cat-fur.blend")

bpy.ops.object.select_all(action="DESELECT")
for o in scene.objects:
    if o.type in {"MESH", "CURVE"} and o.name != "Floor":
        o.select_set(True)

try:
    bpy.ops.export_scene.gltf(
        filepath="/workspace/blender-cat/cat-fur.glb",
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_vertex_color="ACTIVE",
    )
except TypeError as e:
    print("export kwargs fallback", e)
    bpy.ops.export_scene.gltf(
        filepath="/workspace/blender-cat/cat-fur.glb",
        export_format="GLB",
        use_selection=True,
        export_apply=True,
    )
print("GLB_SIZE", os.path.getsize("/workspace/blender-cat/cat-fur.glb"))
bpy.ops.wm.save_as_mainfile(filepath="/workspace/blender-cat/cat-fur.blend")
print("DONE")
