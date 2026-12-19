"""Build a disposable P1 project using unmodified P0 sources and generated assets."""
import argparse
from pathlib import Path
import shutil

ap = argparse.ArgumentParser()
ap.add_argument("p0_project", type=Path)
ap.add_argument("work", type=Path)
args = ap.parse_args()
if args.work.exists():
    ap.error("Output must be a fresh path")
source = args.p0_project.resolve()
for name in ("project.godot","room.gd","space.gd","room.tscn","pip.glb","vase.glb","build.gd"):
    if not (source/name).is_file():
        ap.error("Missing P0 file: " + name)
args.work.mkdir(parents=True)
for name in ("project.godot","room.gd","space.gd","room.tscn","pip.glb","vase.glb","build.gd"):
    shutil.copy2(source/name,args.work/name)
for name in ("compare.gd","actions.gd","test_compare.gd","test_actions.gd"):
    shutil.copy2(Path(__file__).parent/name,args.work/name)
scene = args.work/"room.tscn"
scene.write_text(scene.read_text().replace('res://room.gd','res://compare.gd'))
project = args.work/"project.godot"
project.write_text(project.read_text().replace("msaa_3d=2","msaa_3d=0").replace("directional_shadow/size=4096","directional_shadow/size=1024").replace('config/name="LIVS P0"','config/name="LIVS P1 Lab"'))
build = args.work/"build.gd"
build.write_text('extends RefCounted\nconst ID = "P1-LAB.03"\nconst COLOR = "3075ff"\n')
