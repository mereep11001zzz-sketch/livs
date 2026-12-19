"""Decode every submitted video frame. Compare the unedited stills to matching frames."""
import hashlib, json, sys, subprocess
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

root = Path(__file__).resolve().parent
ev = root/"evidence"
if not __debug__:
    raise RuntimeError("Assertions must be enabled")
ffmpeg = sys.argv[1] if len(sys.argv)>1 else "ffmpeg"
n = 0
targets = {}
for line in (ev/"movie.log").read_text().splitlines():
    if line.startswith("full "):
        n,extra,total=map(int,line.split()[1::2])
        break
    key,num = line.split()
    targets[key] = int(num)
assert n+extra==total
assert n==sum(json.loads(line)["event"]=="draw" for line in (ev/"05-run.jsonl").read_bytes().splitlines())
assert extra==sum(json.loads(line)["event"]=="draw" for line in (ev/"05-restore.jsonl").read_bytes().splitlines())
targets["restored"]+=n
mapping={num:key for key,num in targets.items()}
assert len(mapping)==len(targets)==len(list((ev/"views").glob("*.jpg")))
for path in ev.rglob("*"):
    if path.suffix in (".jpg",".png"):
        with Image.open(path) as im:
            im.load()
            if path.parent.name=="views":
                assert im.size==(1152,648)
video=ev/"P1-LAB.05.mp4"
assert hashlib.sha256(video.read_bytes()).hexdigest()=="dcee95e7119e79ab45f4c59865d816875ec38c888ff9ed45319a1415f486d550"
cmd=[ffmpeg,"-v","error","-xerror","-i",str(video),"-an","-f","rawvideo","-pix_fmt","gray","-"]
with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
    for i in range(total):
        plane = proc.stdout.read(1152*648)
        assert len(plane)==1152*648,i
        if i in mapping:
            name = mapping[i]
            with Image.open(ev/"views"/(name+".jpg")) as im:
                diff = ImageChops.difference(im.convert("L"),Image.frombytes("L",im.size,plane))
                mean = ImageStat.Stat(diff).mean[0]
                assert mean < 4,(name,mean)
                print(f"video {i:04d} {name} luma MAE {mean:.3f}")
    assert not proc.stdout.read(1)
    assert proc.wait()==0
print("PASS",total,"decoded frames,",len(mapping),"paired images")
