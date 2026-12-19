"""Run in a clean Codex Cloud checkout. Emit new artifacts outside the release directory."""
from pathlib import Path
import os, platform, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[3]
P0 = ROOT/"game/p0"
target = Path(sys.argv[1]).resolve()
target.mkdir(parents=True,exist_ok=False)
godot = os.environ.get("GODOT","godot")

def run(*cmd):
    print("+",*cmd,flush=True)
    proc = subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    text = proc.stdout.decode("utf8","replace")
    print(text,flush=True)
    if proc.returncode or "SCRIPT ERROR:" in text:
        raise SystemExit(proc.returncode or 1)
    return text

print(platform.platform(),flush=True)
head = run("git","rev-parse","HEAD").strip()
run("git","branch","--show-current")
if head != sys.argv[2] or run("git","status","--porcelain").strip():
    raise SystemExit("Expected a pinned, clean checkout")
run("python3","--version")
run("blender","--version")
smoke = run("python3","tools/p0_cloud_smoke.py","--require-blender")
for token in ["LIVS_CHECKOUT_PASS","LIVS_FIXTURE_PASS"]:
    if token not in smoke:
        raise SystemExit("missing "+token)
print("CLOUD_BLENDER_STAGE_OK",flush=True)
run(godot,"--headless","--version")
work = target/"source"
shutil.copytree(P0,work,ignore=shutil.ignore_patterns(".godot","dist","evidence","__pycache__"))
project = work/"project"
for rev in ["1","2"]:
    run("blender","--background","--factory-startup","--disable-autoexec",
        "--python-exit-code","1","--python",work/"make.py","--",project,rev)
    run(godot,"--headless","--path",project,"--import")
    log = run(godot,"--headless","--path",project,"--script",work/"tests/check.gd","--quit-after","300")
    (target/f"clip{rev}.log").write_text(log)
    line = next(row for row in log.splitlines() if row.startswith("SAMPLE bend"))
    if "SAMPLE pip" not in log or "FAIL" in log:
        raise SystemExit("rig failure")
    if rev=="1":
        first = line
    elif first.split("start=")[1]!=line.split("start=")[1] or first==line:
        raise SystemExit("midpoint changed or mesh was not rebuilt")
print("REIMPORT_OK",flush=True)
for v in "AB":
    run("python3",work/"build.py",v,"--godot",godot,"--dist",target/"candidate")
print("WIN64_EXPORT_ONLY",flush=True)
