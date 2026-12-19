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
for name in ("compare.gd","actions.gd","panel.gd","capture.gd","test_compare.gd","test_actions.gd"):
    shutil.copy2(Path(__file__).parent/name,args.work/name)
scene = args.work/"room.tscn"
scene.write_text(scene.read_text().replace('res://room.gd','res://compare.gd'))
project = args.work/"project.godot"
project.write_text(project.read_text().replace("msaa_3d=2","msaa_3d=2").replace("directional_shadow/size=4096","directional_shadow/size=2048").replace('config/name="LIVS P0"','config/name="LIVS P1 Lab 04"'))
build = args.work/"build.gd"
build.write_text('extends RefCounted\nconst ID = "P1-LAB.04"\nconst COLOR = "3075ff"\n')
# Keep the P0 actor, collision world and movement in the staging directory.
# Its HUD and capture hook must never run in the P1 profile.
room = args.work/"room.gd"
text = room.read_text().replace('space.furnish(Build.COLOR)', '''space.collider(Vector3(0,-.1,0),Vector3(24,.2,24))
    for sign_axis in [-1,1]:
        space.collider(Vector3(sign_axis*7,1,0),Vector3(.1,2,14))
        space.collider(Vector3(0,1,sign_axis*7),Vector3(14,2,.1))''')
text = text[:text.index("    var ui = CanvasLayer")] + "\n" + text[text.index("func _notification"):]
text = "\n".join(line for line in text.splitlines() if not line.strip().startswith("log_event("))
room.write_text(text, newline="\n")
for name in ("pip.glb.import","vase.glb.import","room.gd.uid","space.gd.uid","build.gd.uid"):
    shutil.copyfile(source/name,args.work/name)
for name in ('compare.gd','actions.gd','panel.gd','capture.gd'):
    uid = Path(__file__).with_name(name+'.uid')
    if uid.exists():
        shutil.copyfile(uid,args.work/uid.name)
for f in args.work.glob("*.gd"):
    f.write_text(f.read_text().rstrip()+"\n",newline="\n")
project.write_text(project.read_text().replace('window/stretch/mode="canvas_items"', 'window/stretch/mode="canvas_items"\nwindow/stretch/aspect="keep"'),newline="\n")
