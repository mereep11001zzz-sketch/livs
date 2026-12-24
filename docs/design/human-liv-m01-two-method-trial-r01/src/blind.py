"""Give a reviewer only lossless, stripped RGB plates in a fixed anonymous order."""
import sys, json, hashlib, secrets
from pathlib import Path
from PIL import Image

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def blind(folder, out, journal, previous=None):
    order = list("ABC")
    old = json.loads(previous.read_text())["order"] if previous else None
    while True:
        secrets.SystemRandom().shuffle(order)
        if not old or all(a!=b for a,b in zip(old,order)):
            break
    out.mkdir(exist_ok=False,parents=True)
    manifest = {"order":order,"sha256":{}}
    for name in sorted(p.name for p in (folder / "A").glob("*.png")):
        inputs = [folder / s / name for s in order]
        frames = [Image.open(p).convert("RGB") for p in inputs]
        w,h = frames[0].size
        panel = Image.new("RGB",(w*3,h))
        for i,im in enumerate(frames):
            assert im.size == (w,h)
            panel.paste(im,(w*i,0))
        panel.save(out / name, compress_level=2)
        manifest["sha256"][name] = [digest(p) for p in [*inputs, out/name]]
    assert len(manifest["sha256"]) == 13
    journal.write_text(json.dumps(manifest,indent=2)+"\n")
if __name__ == "__main__":
    blind(*map(Path,sys.argv[1:]))
