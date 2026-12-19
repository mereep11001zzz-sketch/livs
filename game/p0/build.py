"""Build or independently verify one Windows ZIP. Does not touch the installation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copytree, ignore_patterns, copyfile
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parent
COLORS = {"A":"ff5935","B":"3075ff"}

def entry(data):
    return dict(size=len(data),sha256=sha256(data).hexdigest())

def verify(manifest, archive=None, directory=None):
    data = json.loads(manifest.read_text())
    expected = data["files"]
    if archive:
        if entry(archive.read_bytes()) != data["zip"]:
            raise ValueError("archive size or SHA-256 mismatch")
        with ZipFile(archive) as z:
            if sorted(z.namelist())!=sorted(expected):
                raise ValueError("archive file list mismatch")
            files = {name:entry(z.read(name)) for name in expected}
    else:
        files = {p.relative_to(directory).as_posix():entry(p.read_bytes())
                 for p in directory.rglob("*") if p.is_file()}
    if expected!=files:
        raise ValueError("unexpected, missing or modified file(s)")
    print("VERIFIED",data["build"],archive or directory,sum(e["size"] for e in files.values()))

def run(args):
    result = subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    output = result.stdout.decode("utf8","replace")
    print(output,flush=True)
    if result.returncode or "ERROR:" in output:
        raise RuntimeError(str(args))

def build(godot, v, dist):
    version = "P0-"+v+".02"
    dist.mkdir(exist_ok=True,parents=True)
    out = dist/("LIVS-"+version+".zip")
    manifest = out.with_suffix(".json")
    with tempfile.TemporaryDirectory(dir=dist) as tmp:
        work = Path(tmp).resolve()
        project = work/"project"
        copytree(ROOT/"project",project,ignore=ignore_patterns(".godot"))
        (project/"build.gd").write_text('extends RefCounted\nconst ID = "'+version+'"\nconst COLOR = "'+COLORS[v]+'"\n')
        args = [godot,"--headless","--path",str(project)]
        run(args+["--import"])
        run(args+["--script",str(ROOT/"tests/check.gd")])
        bundle = work/"win64"
        bundle.mkdir()
        run(args+["--export-release","Windows Desktop",str(bundle/"LIVS.exe")])
        for f in ["LICENSE-Godot.txt","COPYRIGHT-Godot.txt","CREDITS.txt"]:
            copyfile(ROOT/f,bundle/f)
        if v == "A":
            (bundle/"A-only.txt").write_bytes(b"P0-A only. Must disappear on replacement.\n")
        entries = {}
        with ZipFile(out,"w") as z:
            for path in sorted(bundle.iterdir()):
                content = path.read_bytes()
                entries[path.name] = entry(content)
                info = ZipInfo(path.name,(2025,10,15,0,0,0))
                info.external_attr = 0o100644<<16
                z.writestr(info,content,compress_type=ZIP_DEFLATED,compresslevel=7)
        if not {"LIVS.exe","LIVS.pck"} <= set(entries):
            raise ValueError("incomplete export")
        manifest.write_text(json.dumps(dict(build=version,vase=COLORS[v],files=entries,
            zip=entry(out.read_bytes())),indent=2)+"\n")
        verify(manifest,archive=out)

if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("version",choices=COLORS)
    p.add_argument("--godot",default="godot")
    p.add_argument("--dist",type=Path,default=ROOT/"dist")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--folder",type=Path)
    mode.add_argument("--archive",type=Path)
    a = p.parse_args()
    if a.folder or a.archive:
        verify(a.dist/("LIVS-P0-"+a.version+".02.json"),a.archive,a.folder)
    else:
        build(a.godot,a.version,a.dist)
