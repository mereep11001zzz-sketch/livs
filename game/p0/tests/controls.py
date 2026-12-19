"""Khronos control models. Run only in a disposable test project."""
import json, sys, hashlib
from urllib.request import urlopen
from pathlib import Path
REV = "6927e3f720516e33929f0361d564a2c075f4b3d2"
out = Path(sys.argv[1])
out.mkdir(exist_ok=False)
(out/"project.godot").write_text('config_version=5\n[application]\nconfig/name="P0Controls"\n')
for model in ["SimpleSkin","AnimatedTriangle"]:
    base = f"https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/{REV}/Models/{model}/glTF/"
    def get(name):
        assert Path(name).name==name and name.startswith(model)
        with urlopen(base+name,timeout=25) as f:
            data = f.read()
        print(name,len(data),hashlib.sha256(data).hexdigest())
        (out/name).write_bytes(data)
        return data
    doc = json.loads(get(model+".gltf"))
    for buf in doc["buffers"]:
        assert len(get(buf["uri"]))==buf["byteLength"]
    assert bool(doc.get("skins"))==(model=="SimpleSkin")
    assert doc["animations"][0]["channels"][0]["target"]["path"]=="rotation"
