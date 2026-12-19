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
for name in ("compare.gd","test_compare.gd"):
    shutil.copy2(Path(__file__).parent/name,args.work/name)
scene = args.work/"room.tscn"
scene.write_text(scene.read_text().replace('res://room.gd','res://compare.gd'))
project = args.work/"project.godot"
project.write_text(project.read_text().replace('config/name="LIVS P0"','config/name="LIVS P1 Lab"'))
build = args.work/"build.gd"
build.write_text('extends RefCounted\nconst ID = "P1-LAB.01"\nconst COLOR = "3075ff"\n')
