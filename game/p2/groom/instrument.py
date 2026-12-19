"""Work only on a scratch copy. Godot 4.5.1's dummy renderer cannot read back morph targets."""
from pathlib import Path
import sys
actor=Path(sys.argv[1])/'actor.gd'
assert (actor.parent/'M.bin').is_file()
assert actor.resolve().parent!=Path(__file__).resolve().parents[1]/'app'
src=actor.read_text('utf8')
marker='    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,targets)'
assert src.count(marker)==1 and 'groom_probe' not in src
src=src.replace('func hair_mesh(', 'var groom_probe=[]\nfunc hair_mesh(')
src=src.replace(marker,'    groom_probe=targets\n'+marker)
actor.write_text(src,encoding='utf8')
