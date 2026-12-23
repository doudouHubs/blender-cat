#!/usr/bin/env python3
"""Clean cartoon cat + soft Geometry Nodes tuft fur (not needle particles)."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

OUT_BLEND = "/workspace/blender-cat/cat-fur.blend"
OUT_PNG = "/workspace/blender-cat/cat-fur.png"
OUT_GLB = "/workspace/blender-cat/cat-fur.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, color, rough=0.55, spec=0.25, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if sss > 0 and "Subsurface Weight" in b.inputs:
        b.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Radius" in b.inputs:
            b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.15)
        if "Subsurface Scale" in b.inputs:
            b.inputs["Subsurface Scale"].default_value = 0.1
    return m

ORANGE = mat("FurOrange", (0.95, 0.36, 0.05), rough=0.58, spec=0.22, coat=0.08, sss=0.12)
CREAM  = mat("Cream", (0.97, 0.90, 0.78), rough=0.62, spec=0.18, sss=0.15)
PINK   = mat("Pink", (0.93, 0.40, 0.50), rough=0.4)
NOSE   = mat("Nose", (0.90, 0.36, 0.45), rough=0.3, coat=0.15)
IRIS   = mat("Iris", (0.30, 0.68, 0.28), rough=0.15, coat=0.55)
PUPIL  = mat("Pupil", (0.01, 0.01, 0.012), rough=0.08, coat=1.0)
WHITE  = mat("White", (1, 1, 1), rough=0.1, coat=1.0)
WHISK  = mat("Whisker", (0.95, 0.95, 0.92), rough=0.4)
DARK   = mat("Mouth", (0.25, 0.10, 0.08), rough=0.5)
FLOOR  = mat("Floor", (0.86, 0.78, 0.70), rough=0.7)
HAIR_ORANGE = mat("HairOrange", (0.88, 0.30, 0.04), rough=0.82, spec=0.06)
HAIR_CREAM = mat("HairCream", (0.96, 0.90, 0.80), rough=0.78, spec=0.06)

def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True

def ellipsoid(name, loc, scale, material, rot=(0, 0, 0), seg=48, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    smooth(o)
    return o

parts = []

def fur_ellipsoid(*a, **k):
    o = ellipsoid(*a, **k)
    parts.append(o)
    return o

body = fur_ellipsoid("Body", (0, 0.15, 1.25), (1.05, 0.95, 1.25), ORANGE)
fur_ellipsoid("Chest", (0, -0.66, 1.25), (0.62, 0.36, 0.95), CREAM)
for s in (-1, 1):
    fur_ellipsoid(f"Haunch{s}", (s * 0.82, 0.25, 0.72), (0.50, 0.72, 0.70), ORANGE)
for s in (-1, 1):
    fur_ellipsoid(f"HindPaw{s}", (s * 0.78, -0.42, 0.20), (0.42, 0.55, 0.20), ORANGE)
for s in (-1, 1):
    o = ellipsoid(f"FrontLeg{s}", (s * 0.38, -0.62, 0.85), (0.28, 0.30, 0.85), CREAM)
    parts.append(o)
    fur_ellipsoid(f"FrontPaw{s}", (s * 0.40, -0.80, 0.18), (0.32, 0.42, 0.18), CREAM)

head_loc = Vector((0, -0.15, 2.85))
fur_ellipsoid("Head", head_loc, (1.15, 0.98, 1.00), ORANGE)
for s in (-1, 1):
    fur_ellipsoid(f"Cheek{s}", (s * 0.50, head_loc.y - 0.62, head_loc.z - 0.30), (0.55, 0.40, 0.40), CREAM)
ellipsoid("Muzzle", (0, head_loc.y - 0.92, head_loc.z - 0.28), (0.42, 0.22, 0.26), CREAM)

inner_ears = []

def ear(name, s, material, scale, offset):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1, radius2=0.02, depth=2, location=head_loc + offset)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.rotation_euler = (math.radians(-8), s * math.radians(22), s * math.radians(45))
    bev = o.modifiers.new("bev", "BEVEL")
    bev.width = 0.10
    bev.segments = 4
    sub = o.modifiers.new("sub", "SUBSURF")
    sub.levels = 2
    o.data.materials.append(material)
    smooth(o)
    return o

for s in (-1, 1):
    parts.append(ear(f"Ear{s}", s, ORANGE, (0.52, 0.30, 0.62), Vector((s * 0.62, 0.05, 0.85))))
for s in (-1, 1):
    inner_ears.append(ear(f"InnerEar{s}", s, PINK, (0.33, 0.16, 0.42), Vector((s * 0.60, -0.17, 0.80))))

eye_r = 0.33
for s in (-1, 1):
    c = head_loc + Vector((s * 0.43, -0.80, 0.10))
    ellipsoid(f"EyeWhite{s}", c, (eye_r, eye_r * 0.75, eye_r * 1.05), WHITE)
    n = Vector((s * 0.18, -1, 0)).normalized()
    ellipsoid(f"Iris{s}", c + n * eye_r * 0.42, (eye_r * 0.62, eye_r * 0.40, eye_r * 0.72), IRIS)
    ellipsoid(f"Pupil{s}", c + n * eye_r * 0.55, (eye_r * 0.22, eye_r * 0.36, eye_r * 0.60), PUPIL)
    ellipsoid(f"Highlight{s}", c + n * eye_r * 0.62 + Vector((-0.08, 0, 0.11)), (0.07, 0.05, 0.07), WHITE, seg=24, rings=12)

nz = head_loc + Vector((0, -1.14, -0.20))
ellipsoid("Nose", nz, (0.13, 0.08, 0.09), NOSE)
for s in (-1, 1):
    cu = bpy.data.curves.new(f"Mouth{s}", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.018
    cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = [nz + Vector((0, -0.02, -0.07)), nz + Vector((s * 0.10, -0.02, -0.20)), nz + Vector((s * 0.22, 0.0, -0.14))]
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(f"Mouth{s}", cu)
    scene.collection.objects.link(o)
    cu.materials.append(DARK)

for s in (-1, 1):
    for i, (dz, ang) in enumerate([(0.0, 12), (-0.08, -2), (-0.16, -16)]):
        cu = bpy.data.curves.new(f"Whisker{s}{i}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.012
        cu.bevel_resolution = 2
        cu.use_fill_caps = True
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(1)
        a = head_loc + Vector((s * 0.40, -0.92, -0.26 + dz))
        b = head_loc + Vector((s * 1.35, -1.05, -0.26 + dz + math.tan(math.radians(ang)) * 0.95))
        sp.bezier_points[0].co = a
        sp.bezier_points[1].co = b
        for bp in sp.bezier_points:
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        o = bpy.data.objects.new(f"Whisker{s}{i}", cu)
        scene.collection.objects.link(o)
        cu.materials.append(WHISK)
        o.visible_shadow = False

cu = bpy.data.curves.new("Tail", "CURVE")
cu.dimensions = "3D"
cu.bevel_depth = 0.18
cu.bevel_resolution = 6
cu.use_fill_caps = True
sp = cu.splines.new("BEZIER")
tail_pts = [
    (0.55, 0.95, 0.48),
    (1.30, 1.05, 0.24),
    (1.85, 0.28, 0.18),
    (1.72, -0.70, 0.20),
    (1.18, -1.10, 0.42),
    (1.05, -0.95, 0.95),
]
sp.bezier_points.add(len(tail_pts) - 1)
for i, (bp, p) in enumerate(zip(sp.bezier_points, tail_pts)):
    bp.co = p
    bp.handle_left_type = bp.handle_right_type = "AUTO"
    bp.radius = 1.0 - 0.38 * (i / (len(tail_pts) - 1))
tail = bpy.data.objects.new("Tail", cu)
scene.collection.objects.link(tail)
cu.materials.append(ORANGE)

bpy.ops.object.select_all(action="DESELECT")
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.convert(target="MESH")
for ie in inner_ears:
    bpy.ops.object.select_all(action="DESELECT")
    ie.select_set(True)
    bpy.context.view_layer.objects.active = ie
    bpy.ops.object.convert(target="MESH")
bpy.ops.object.select_all(action="DESELECT")
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
cat = bpy.context.object
cat.name = "CatBody"
rm = cat.modifiers.new("remesh", "REMESH")
rm.mode = "VOXEL"
rm.voxel_size = 0.035
rm.use_smooth_shade = True
sm = cat.modifiers.new("smooth", "SMOOTH")
sm.factor = 0.6
sm.iterations = 6
bpy.ops.object.convert(target="MESH")

regions = [
    ((0, -0.62, 1.20), (0.60, 0.62, 0.92)),
    ((-0.40, -0.80, 0.18), (0.40, 0.55, 0.22)),
    ((0.40, -0.80, 0.18), (0.40, 0.55, 0.22)),
    ((-0.38, -0.62, 0.75), (0.30, 0.40, 0.62)),
    ((0.38, -0.62, 0.75), (0.30, 0.40, 0.62)),
    ((-0.50, head_loc.y - 0.66, head_loc.z - 0.34), (0.50, 0.50, 0.34)),
    ((0.50, head_loc.y - 0.66, head_loc.z - 0.34), (0.50, 0.50, 0.34)),
]

def build_patch_shader():
    nt = ORANGE.node_tree
    nodes, links = nt.nodes, nt.links
    for n in list(nodes):
        if n.type not in {"BSDF_PRINCIPLED", "OUTPUT_MATERIAL"}:
            nodes.remove(n)
    bsdf = nodes["Principled BSDF"]
    geo = nodes.new("ShaderNodeNewGeometry")
    nsep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Normal"], nsep.inputs[0])

    def ell(c, r):
        v = nodes.new("ShaderNodeVectorMath")
        v.operation = "SUBTRACT"
        links.new(geo.outputs["Position"], v.inputs[0])
        v.inputs[1].default_value = c
        d = nodes.new("ShaderNodeVectorMath")
        d.operation = "DIVIDE"
        links.new(v.outputs[0], d.inputs[0])
        d.inputs[1].default_value = r
        l = nodes.new("ShaderNodeVectorMath")
        l.operation = "LENGTH"
        links.new(d.outputs[0], l.inputs[0])
        m = nodes.new("ShaderNodeMapRange")
        m.interpolation_type = "SMOOTHSTEP"
        m.inputs["From Min"].default_value = 0.92
        m.inputs["From Max"].default_value = 1.05
        m.inputs["To Min"].default_value = 1.0
        m.inputs["To Max"].default_value = 0.0
        links.new(l.outputs["Value"], m.inputs["Value"])
        return m.outputs["Result"]

    masks = [ell(a, b) for a, b in regions[:5]]
    mx = masks[0]
    for m in masks[1:]:
        n = nodes.new("ShaderNodeMath")
        n.operation = "MAXIMUM"
        links.new(mx, n.inputs[0])
        links.new(m, n.inputs[1])
        mx = n.outputs[0]
    g = nodes.new("ShaderNodeMapRange")
    g.interpolation_type = "SMOOTHSTEP"
    g.inputs["From Min"].default_value = 0.30
    g.inputs["From Max"].default_value = 0.05
    g.inputs["To Min"].default_value = 0.0
    g.inputs["To Max"].default_value = 1.0
    links.new(nsep.outputs["Y"], g.inputs["Value"])
    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    links.new(mx, mul.inputs[0])
    links.new(g.outputs["Result"], mul.inputs[1])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.95, 0.36, 0.05, 1)
    mix.inputs[7].default_value = (0.99, 0.92, 0.80, 1)
    links.new(mul.outputs[0], mix.inputs[0])
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])

build_patch_shader()
cat.data.materials.clear()
cat.data.materials.append(ORANGE)

bpy.ops.object.select_all(action="DESELECT")
tail.select_set(True)
bpy.context.view_layer.objects.active = tail
bpy.ops.object.convert(target="MESH")
tail = bpy.context.object
tail.name = "Tail"
smooth(tail)

# ---- Tuft instance object: short soft cone ----
def make_tuft(name, material, length=0.03, radius=0.01):
    """Soft capsule tuft: elongated sphere, base at origin, points +Z."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1, location=(0, 0, 0))
    o = bpy.context.object
    o.name = name
    o.scale = (radius, radius, length * 0.5)
    bpy.ops.object.transform_apply(scale=True)
    # move so bottom sits near origin (hair grows outward from surface)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.transform.translate(value=(0, 0, length * 0.45))
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data.materials.append(material)
    smooth(o)
    o.hide_render = False
    o.hide_viewport = True
    return o

tuft_orange = make_tuft("TuftOrange", HAIR_ORANGE, length=0.036, radius=0.010)
tuft_orange_long = make_tuft("TuftOrangeLong", HAIR_ORANGE, length=0.058, radius=0.012)
tuft_cream = make_tuft("TuftCream", HAIR_CREAM, length=0.028, radius=0.009)

def add_tuft_gn(obj, name, density, tuft_obj, scale_min=0.7, scale_max=1.2,
               dens_attr=None, material=None):
    """Geometry Nodes: distribute points, instance tufts along normals."""
    mod = obj.modifiers.new(name, "NODES")
    ng = bpy.data.node_groups.new(name + "_NG", "GeometryNodeTree")
    mod.node_group = ng

    # sockets
    if hasattr(ng, "interface"):
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    else:
        ng.inputs.new("NodeSocketGeometry", "Geometry")
        ng.outputs.new("NodeSocketGeometry", "Geometry")

    nodes = ng.nodes
    links = ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")
    n_in.location = (-800, 0)
    n_out.location = (800, 0)

    dist = nodes.new("GeometryNodeDistributePointsOnFaces")
    dist.location = (-500, 100)
    dist.inputs["Density"].default_value = density
    links.new(n_in.outputs[0], dist.inputs["Mesh"])

    # optional density density attribute via named attribute * multiply
    if dens_attr:
        attr = nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type = "FLOAT"
        attr.inputs["Name"].default_value = dens_attr
        attr.location = (-700, -120)
        # Use density factor: DistributePointsOnFaces has Density Factor in some versions
        # Safer: use Selection from attribute > 0.05 via Compare
        cmp = nodes.new("FunctionNodeCompare")
        cmp.data_type = "FLOAT"
        cmp.operation = "GREATER_THAN"
        cmp.inputs[1].default_value = 0.05
        cmp.location = (-500, -150)
        links.new(attr.outputs["Attribute"], cmp.inputs[0])
        links.new(cmp.outputs["Result"], dist.inputs["Selection"])
        # also scale density
        mul = nodes.new("ShaderNodeMath") if False else nodes.new("ShaderNodeMath")
        # Use Math node in GN
        nodes.remove(mul)
        mathn = nodes.new("ShaderNodeMath") if "ShaderNodeMath" in dir(bpy.types) else None
        # Geometry math:
        gmath = nodes.new("ShaderNodeMath")
        # In GN tree, use ShaderNodeMath may not work — use FunctionNode or Shader?
        # Correct: "ShaderNodeMath" is wrong for GN. Use:
        for n in list(nodes):
            if n.type == "MATH" or n.bl_idname == "ShaderNodeMath":
                nodes.remove(n)
        gmath = nodes.new("FunctionNodeFloatToInt")  # placeholder remove
        nodes.remove(gmath)
        gmath = nodes.new("ShaderNodeMath")
        # Actually Blender 4 GN uses:
        try:
            gmath = nodes.new("ShaderNodeMath")
        except Exception:
            gmath = nodes.new("FunctionNodeCompare")
        # Better approach: set density high and use selection only
        # Also multiply density by attribute via Density Factor if exists
        # skip Density Factor

    # Instance on points
    iop = nodes.new("GeometryNodeInstanceOnPoints")
    iop.location = (-100, 100)
    links.new(dist.outputs["Points"], iop.inputs["Points"])

    # Object info for tuft
    oi = nodes.new("GeometryNodeObjectInfo")
    oi.location = (-400, -200)
    oi.inputs["As Instance"].default_value = False
    oi.transform_space = "RELATIVE"
    # set object via driver later — use default; assign after
    # In API:
    oi.inputs[0].default_value = tuft_obj  # may need: oi.inputs['Object'].default_value
    try:
        oi.inputs["Object"].default_value = tuft_obj
    except Exception:
        pass

    links.new(oi.outputs["Geometry"], iop.inputs["Instance"])

    # Align to normal: rotation from Distribute points has Normal; use Align Euler / Axes
    # DistributePointsOnFaces outputs: Points, Normal, Rotation (in 4.x)
    if "Rotation" in dist.outputs:
        links.new(dist.outputs["Rotation"], iop.inputs["Rotation"])
    else:
        # build rotation from normal
        align = nodes.new("FunctionNodeAlignEulerToVector")
        align.location = (-250, -50)
        align.axis = "Z"
        if "Normal" in dist.outputs:
            links.new(dist.outputs["Normal"], align.inputs["Vector"])
        links.new(align.outputs["Rotation"], iop.inputs["Rotation"])

    # Random scale
    rand = nodes.new("FunctionNodeRandomValue")
    rand.data_type = "FLOAT"
    rand.location = (-250, -250)
    rand.inputs["Min"].default_value = scale_min
    rand.inputs["Max"].default_value = scale_max
    links.new(rand.outputs["Value"], iop.inputs["Scale"])

    # Realize instances so we can join/export
    realize = nodes.new("GeometryNodeRealizeInstances")
    realize.location = (200, 100)
    links.new(iop.outputs["Instances"], realize.inputs["Geometry"])

    # Join with original mesh
    join = nodes.new("GeometryNodeJoinGeometry")
    join.location = (450, 50)
    links.new(n_in.outputs[0], join.inputs[0])
    links.new(realize.outputs[0], join.inputs[0])  # JoinGeometry takes multi-input
    # In Blender 4, Join Geometry has one geometry socket that accepts multiple links
    links.new(join.outputs[0], n_out.inputs[0])

    # Ensure Object Info object is set
    for n in nodes:
        if n.bl_idname == "GeometryNodeObjectInfo":
            if "Object" in n.inputs:
                n.inputs["Object"].default_value = tuft_obj

    return mod, ng

# Vertex color / attribute density masks
def paint_density_attr(obj, attr_name, weight_fn):
    mesh = obj.data
    if attr_name in mesh.attributes:
        mesh.attributes.remove(mesh.attributes[attr_name])
    attr = mesh.attributes.new(attr_name, "FLOAT", "POINT")
    for i, v in enumerate(mesh.vertices):
        co = obj.matrix_world @ v.co
        attr.data[i].value = float(weight_fn(co))

paint_density_attr(cat, "dens_body", lambda co: (
    0.0 if (co.z > 2.25 and co.y < -0.40) else
    (0.2 if co.z < 0.3 else 1.0)
))
paint_density_attr(cat, "dens_back", lambda co: (
    min(1.0, max(0.0, co.y * 0.9) + (0.7 if (co.z > 2.55 and co.y > -0.2) else 0.0))
    if (co.y > 0.05 and co.z > 0.85) or (co.z > 2.55 and co.y > -0.2) else 0.0
))
paint_density_attr(cat, "dens_cheek", lambda co: (
    min(1.0, (abs(co.x) - 0.45) * 1.6)
    if abs(co.x) > 0.5 and 2.35 < co.z < 2.9 and -0.7 < co.y < -0.3 else 0.0
))
paint_density_attr(cat, "dens_ear", lambda co: (
    min(1.0, (co.z - 3.5) * 2.2) if co.z > 3.5 and abs(co.x) > 0.5 else 0.0
))

# Simpler reliable GN builder
def build_fur_modifier(obj, name, density, tuft_obj, attr_name=None, scale=(0.75, 1.15)):
    mod = obj.modifiers.new(name, "NODES")
    ng = bpy.data.node_groups.new(f"{name}_tree", "GeometryNodeTree")
    mod.node_group = ng
    nodes, links = ng.nodes, ng.links

    # Interface
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    gi = nodes.new("NodeGroupInput"); gi.location = (-1000, 0)
    go = nodes.new("NodeGroupOutput"); go.location = (600, 0)

    dist = nodes.new("GeometryNodeDistributePointsOnFaces")
    dist.location = (-700, 80)
    dist.inputs["Density"].default_value = density
    links.new(gi.outputs["Geometry"], dist.inputs["Mesh"])

    if attr_name:
        attr = nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type = "FLOAT"
        attr.location = (-950, -160)
        # Blender 4.3: Name is a socket or property
        if "Name" in attr.inputs:
            attr.inputs["Name"].default_value = attr_name
        else:
            attr.name_attr = attr_name  # older
            try:
                attr.inputs[0].default_value = attr_name
            except Exception:
                pass
        # try property
        try:
            attr.inputs["Name"].default_value = attr_name
        except Exception:
            pass
        # Actually in 4.x Named Attribute has .data_type and socket Name
        for item in dir(attr):
            pass
        attr = nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type = "FLOAT"
        attr.location = (-950, -160)
        # set name via rna
        if hasattr(attr, "inputs") and len(attr.inputs) and attr.inputs[0].type == "STRING":
            attr.inputs[0].default_value = attr_name
        # Blender 4.2+:
        try:
            from bpy.types import GeometryNodeInputNamedAttribute
            attr.inputs["Name"].default_value = attr_name
        except Exception as e:
            print("attr name set err", e)
        # Force via node properties used in 4.3 — 'Name' input
        for inp in attr.inputs:
            if inp.type == "STRING":
                inp.default_value = attr_name
        cmp = nodes.new("FunctionNodeCompare")
        cmp.data_type = "FLOAT"
        cmp.operation = "GREATER_THAN"
        cmp.location = (-700, -180)
        cmp.inputs["B"].default_value = 0.08
        links.new(attr.outputs["Attribute"], cmp.inputs["A"])
        links.new(cmp.outputs["Result"], dist.inputs["Selection"])
        # Density Factor can be mode-dependent; Selection is enough

    oi = nodes.new("GeometryNodeObjectInfo")
    oi.location = (-700, -320)
    oi.transform_space = "ORIGINAL"
    oi.inputs["As Instance"].default_value = True
    oi.inputs["Object"].default_value = tuft_obj

    iop = nodes.new("GeometryNodeInstanceOnPoints")
    iop.location = (-350, 40)
    links.new(dist.outputs["Points"], iop.inputs["Points"])
    links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    # rotation
    if "Rotation" in dist.outputs.keys():
        links.new(dist.outputs["Rotation"], iop.inputs["Rotation"])
    else:
        align = nodes.new("FunctionNodeAlignEulerToVector")
        align.axis = "Z"
        align.location = (-500, -40)
        links.new(dist.outputs["Normal"], align.inputs["Vector"])
        links.new(align.outputs[0], iop.inputs["Rotation"])

    rand = nodes.new("FunctionNodeRandomValue")
    rand.data_type = "FLOAT"
    rand.location = (-500, -280)
    # Min/Max sockets for FLOAT
    for sock_name, val in (("Min", scale[0]), ("Max", scale[1])):
        if sock_name in rand.inputs:
            rand.inputs[sock_name].default_value = val
    links.new(rand.outputs["Value"], iop.inputs["Scale"])

    realize = nodes.new("GeometryNodeRealizeInstances")
    realize.location = (-100, 40)
    links.new(iop.outputs["Instances"], realize.inputs["Geometry"])

    join = nodes.new("GeometryNodeJoinGeometry")
    join.location = (200, 20)
    # multi-input: link both
    links.new(gi.outputs["Geometry"], join.inputs["Geometry"])
    links.new(realize.outputs["Geometry"], join.inputs["Geometry"])
    links.new(join.outputs["Geometry"], go.inputs["Geometry"])
    return mod

# Apply fur layers
build_fur_modifier(cat, "BodyTufts", density=32.0, tuft_obj=tuft_orange, attr_name="dens_body", scale=(0.75, 1.1))
build_fur_modifier(cat, "BackTufts", density=48.0, tuft_obj=tuft_orange_long, attr_name="dens_back", scale=(0.9, 1.25))
build_fur_modifier(cat, "CheekTufts", density=30.0, tuft_obj=tuft_cream, attr_name="dens_cheek", scale=(0.7, 1.05))
build_fur_modifier(cat, "EarTufts", density=35.0, tuft_obj=tuft_orange, attr_name="dens_ear", scale=(0.65, 1.0))
build_fur_modifier(tail, "TailTufts", density=65.0, tuft_obj=tuft_orange_long, attr_name=None, scale=(0.95, 1.35))

# Floor lights camera
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Floor"
floor.data.materials.append(FLOOR)

def light(name, loc, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(o)
    o.location = loc
    d = Vector((0, 0, 2)) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o

light("Key", (4, -5, 7), 1000, 5, (1.0, 0.96, 0.9))
light("Fill", (-5, -3, 3.5), 500, 6, (0.9, 0.94, 1.0))
light("Rim", (-1, 5, 6), 900, 4)

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.95, 0.80, 0.70, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

cd = bpy.data.cameras.new("Cam")
cd.lens = 60
cam = bpy.data.objects.new("Cam", cd)
scene.collection.objects.link(cam)
cam.location = (4.6, -8.2, 3.6)
target = Vector((0.35, -0.1, 1.9))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1400
scene.render.resolution_y = 1400
scene.eevee.taa_render_samples = 64
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.render.filepath = OUT_PNG
scene.render.image_settings.file_format = "PNG"

# Unhide tufts for Object Info evaluation (hidden objects still work as instances usually)
for t in (tuft_orange, tuft_orange_long, tuft_cream):
    t.hide_render = False
    t.hide_viewport = True  # keep viewport clean; render needs them? Object Info uses data regardless

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("Saved blend")
bpy.ops.render.render(write_still=True)
print("Saved render", OUT_PNG)

# Apply modifiers to mesh for GLB
print("Applying GN fur for GLB...")
for obj in (cat, tail):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # apply all modifiers from first to last
    for m in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=m.name)
            print("  applied", obj.name, m.name)
        except Exception as e:
            print("  apply fail", obj.name, m.name, e)

# hide helper tufts from export
for t in (tuft_orange, tuft_orange_long, tuft_cream):
    t.hide_render = True

export_objs = [o for o in scene.objects if o.type in {"MESH", "CURVE"} and o.name not in {"Floor", "TuftOrange", "TuftOrangeLong", "TuftCream"}]
bpy.ops.object.select_all(action="DESELECT")
for o in export_objs:
    o.select_set(True)
try:
    bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True, export_apply=True)
    print("GLB_OK", OUT_GLB, os.path.getsize(OUT_GLB))
except Exception as e:
    print("GLB_FAIL", e)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("DONE")
