"""Download the exact external RFMIP research data; never embed in the product."""
from pathlib import Path
import urllib.request, hashlib, json, subprocess
root=Path(__file__).resolve().parent
data=json.loads((root/'REFERENCE-INPUTS.json').read_text())
for obj in data['reference_files']:
    f=root/obj['path'];f.parent.mkdir(exist_ok=True)
    if not f.exists():
        subprocess.run(['curl','--fail','--location','--silent','--show-error','--max-time','120',obj['url'],'-o',str(f)],check=True)
    if f.stat().st_size!=obj['bytes'] or hashlib.sha256(f.read_bytes()).hexdigest()!=obj['sha256']:
        raise RuntimeError(f"Reference hash mismatch: {f}")
    print(f.name,'OK')
