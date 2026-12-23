import bpy,json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/"surface-fixture.blend"))
obs=[bpy.data.objects[x] for x in ["reference","deformed","low tessellation"]]
mat=obs[0].data.materials[0]
checks={"three_objects":len(obs)==3,"same_material":all(o.data.materials[0]==mat for o in obs),"uv_names":all(o.data.uv_layers.get("PermanentSurface") is not None for o in obs),"six_named_masks":sum(1 for n in mat.node_tree.nodes if n.bl_idname=="ShaderNodeMixRGB")==6,"bump_connected":mat.node_tree.nodes.get("Principled BSDF").inputs["Normal"].is_linked,"color_connected":mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].is_linked,"all_faces": [len(o.data.polygons) for o in obs]==[8192,8192,288]}
assert all(checks.values()),checks
(p/"reopen.json").write_text(json.dumps({"checks":checks,"blend_sha256":hashlib.sha256((p/"surface-fixture.blend").read_bytes()).hexdigest()},indent=2))
