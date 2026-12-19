"""Export an isolated P1 Win64 archive, never update the user's install."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent

def run(args):
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = result.stdout + result.stderr
    print(out, flush=True)
    if result.returncode or any(line.startswith(("ERROR:", "SCRIPT ERROR:")) for line in out.splitlines()):
        raise RuntimeError(args)
    return out

def digest(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--godot",default="godot")
    parser.add_argument("--dist",type=Path,required=True)
    parser.add_argument("--source",required=True,help="The Git commit of the tested sources.")
    args = parser.parse_args()
    version = run([args.godot,"--version"]).strip()
    if not version.startswith("4.5.1.stable"):
        parser.error("Use the matching Godot 4.5.1 stable editor and export template")
    p0 = ROOT.parent/"p0"
    args.dist.mkdir(parents=True,exist_ok=True)
    archive = args.dist/"LIVS-P1-LAB.03-Win64.zip"
    manifest = archive.with_suffix(".json")
    if archive.exists() or manifest.exists():
        parser.error("Use an unused distribution directory")
    with tempfile.TemporaryDirectory(dir=args.dist) as location:
        work = Path(location).resolve()
        project = work/"project"
        run([sys.executable,str(ROOT/"assemble.py"),str(p0/"project"),str(project)])
        shutil.copyfile(p0/"project/export_presets.cfg",project/"export_presets.cfg")
        original = (project/"export_presets.cfg").read_text()
        # Review tools must not be shipped inside the candidate.
        (project/"export_presets.cfg").write_text(original.replace('exclude_filter="bend.glb"','exclude_filter="bend.glb,test_*.gd"'))
        base = [args.godot,"--headless","--path",str(project)]
        run(base+["--import"])
        for script in ("test_compare.gd","test_actions.gd"):
            run(base+["--script",script,"--fixed-fps","60","--quit-after","1800"])
        out = work/"win64"
        out.mkdir()
        run(base+["--export-release","Windows Desktop",str(out/"LIVS.exe")])
        for name in ("LICENSE-Godot.txt","COPYRIGHT-Godot.txt","CREDITS.txt"):
            shutil.copyfile(p0/name,out/name)
        if not all((out/f).is_file() for f in ("LIVS.exe","LIVS.pck")):
            raise RuntimeError("Exe and PCK must be included")
        files = {p.name: digest(p.read_bytes()) for p in sorted(out.iterdir()) if p.is_file()}
        candidate = work/"candidate.zip"
        with zipfile.ZipFile(candidate,"w",zipfile.ZIP_DEFLATED,compresslevel=7) as z:
            for name in files:
                info = zipfile.ZipInfo(name,(2025,10,15,0,0,0))
                info.external_attr = 0o100644 << 16
                z.writestr(info,(out/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
        with zipfile.ZipFile(candidate) as z:
            if {name:digest(z.read(name)) for name in z.namelist()} != files:
                raise RuntimeError("Archive readback mismatch")
        info = {"build":"P1-LAB.03","source":args.source,"godot":version,"files":files,"zip":digest(candidate.read_bytes())}
        shutil.move(candidate,archive)
        manifest.write_text(json.dumps(info,indent=2)+"\n")
        print("WIN64_EXPORT_ONLY",archive)

if __name__=="__main__":
    main()
