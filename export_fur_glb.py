#!/usr/bin/env python3
import bpy, os
OUT_GLB = "/workspace/blender-cat/cat-fur.glb"
OUT_BLEND = "/workspace/blender-cat/cat-fur.blend"
bpy.ops.wm.open_mainfile(filepath=OUT_BLEND)
scene = bpy.context.scene
# Apply GN modifiers on CatBody and Tail
for name in ("CatBody", "Tail"):
    obj = bpy.data.objects.get(name)
    if not obj:
        print("missing", name)
        continue
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for m in list(obj.modifiers):
        mname = m.name
        try:
            bpy.ops.object.modifier_apply(modifier=mname)
            print("applied", name, repr(mname))
        except Exception as e:
            print("fail", name, repr(mname), type(e).__name__, e)

# Hide helpers
for tname in ("TuftOrange", "TuftOrangeLong", "TuftCream"):
    t = bpy.data.objects.get(tname)
    if t:
        t.hide_render = True
        t.hide_viewport = True

export_objs = []
for o in scene.objects:
    if o.name in ("Floor", "TuftOrange", "TuftOrangeLong", "TuftCream"):
        continue
    if o.type in {"MESH", "CURVE"}:
        export_objs.append(o)

bpy.ops.object.select_all(action="DESELECT")
for o in export_objs:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True, export_apply=True)
print("GLB_OK", OUT_GLB, os.path.getsize(OUT_GLB))
# Keep blend with GN live (re-open original? already applied in memory)
# Re-save as applied mesh version is fine for delivery
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("DONE")
