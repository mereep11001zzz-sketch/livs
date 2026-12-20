"""Emit the Godot 4.5.1 settings for the two private glTF scenes."""
from pathlib import Path
import hashlib

def configure(root):
    target=root/'assets'
    for name in ('M01','F01'):
        p=target/(name+'.glb')
        if not p.is_file():raise SystemExit('Missing private source '+p.name)
        uri='res://assets/'+p.name
        dst='res://.godot/imported/'+p.name+'-'+hashlib.md5(uri.encode()).hexdigest()+'.scn'
        # Preserve the original topology at walking distance. Clothes already carry
        # the UVs needed for normal maps. Do not request extra tangent generation
        # on the vertex-painted eyelid shape keys, which have no UV layer.
        opts=f'''[remap]

importer="scene"
importer_version=1
type="PackedScene"
path="{dst}"

[deps]

source_file="{uri}"
dest_files=["{dst}"]

[params]

nodes/root_type=""
nodes/root_name=""
nodes/apply_root_scale=true
nodes/root_scale=1.0
meshes/ensure_tangents=false
meshes/generate_lods=false
meshes/create_shadow_meshes=false
meshes/light_baking=0
meshes/force_disable_compression=true
skins/use_named_skins=true
animation/import=false
import_script/path=""
materials/extract=0
_subresources={{}}
gltf/naming_version=2
gltf/embedded_image_handling=1
'''
        p.with_suffix('.glb.import').write_text(opts,encoding='utf8',newline='\n')

if __name__=='__main__':
    configure(Path(__file__).resolve().parents[1])
