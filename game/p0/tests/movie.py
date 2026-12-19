"""Encode only real Win64 viewport JPEGs, preserving elapsed times in each run."""
import json, subprocess, sys, tempfile
from pathlib import Path

runs, dest, ffmpeg = sys.argv[1:]
lines = []
for version in "AB":
    root = Path(runs).resolve()/("fixed-"+version)
    draws = [e for e in map(json.loads,(root/"run.jsonl").read_text().splitlines()) if e["event"]=="draw"]
    for i,e in enumerate(draws):
        image = root/("%04d.jpg"%e["frame"])
        dt = draws[i+1]["ms"]-e["ms"] if i+1<len(draws) else 67
        lines.extend(["file '"+image.as_posix()+"'","duration %.6f"%(dt/1000)])
with tempfile.TemporaryDirectory() as tmp:
    table = Path(tmp)/"frames.txt"
    table.write_text("\n".join(lines)+"\n")
    subprocess.run([ffmpeg,"-v","error","-f","concat","-safe","0","-i",str(table),
        "-an","-c:v","libx264","-threads","4","-crf","17","-pix_fmt","yuv420p",
        "-movflags","+faststart","-r","30",dest],check=True)
    subprocess.run([ffmpeg,"-v","error","-xerror","-i",dest,"-f","null","-"],check=True)
