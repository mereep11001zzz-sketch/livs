"""Compare a fresh run.sh all directory to this archived experiment."""
from hashlib import sha256
from pathlib import Path
import sys

from PIL import Image

from measure import demand, save, read

here = Path(__file__).resolve().parent
other = Path(sys.argv[1])
fields = {}
for path in ("art/built.json", "art/reopened.json", "evidence/section.json",
             "evidence/rewear/cuff-section.json", "evidence/pattern-book.json",
             "evidence/patterns.json", "evidence/after-fit.json", "evidence/requests.jsonl",
             "evidence/results.csv"):
    a = (here/path).read_bytes()
    b = (other/path).read_bytes()
    demand(a == b, path)
    fields[path] = sha256(a).hexdigest()
old, new = (read(p/"evidence/wardrobe.json") for p in (here,other))
demand(old["T20"]["logical_sha256"] == new["T20"]["logical_sha256"], "logical state")
pictures = sorted((here/"renders").glob("*.png"))+sorted((here/"evidence").rglob("*.png"))
demand(len(pictures) == 28, "image inventory")


def pixels(path):
    with Image.open(path) as photo:
        return sha256(photo.convert("RGBA").tobytes()).hexdigest()


images = {str(p.relative_to(here)): [pixels(p), pixels(other/p.relative_to(here))] for p in pictures}
same = sum(x == y for x, y in images.values())
result = dict(equal_files=fields, equal_logical_checkpoints=old["T20"]["logical_sha256"],
              image_sha256_rgba=images, same_pixels=same, total_images=len(images),
              races_first=old["T16"]["winners"], races_repeat=new["T16"]["winners"])
save(Path(sys.argv[2]), result)
print("identical RGBA", same, "/", len(images), "logical checkpoints", len(result["equal_logical_checkpoints"]))
