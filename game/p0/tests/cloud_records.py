"""Cross-check the downloaded Cloud evidence against the tested Win64 ZIPs."""
from hashlib import sha256
import json
from pathlib import Path
import struct
from zipfile import ZipFile

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build

p0 = Path(__file__).resolve().parents[1]
archive = p0/"evidence"/"LIVS-P0-01-Logs.zip"
if not __debug__:
    raise RuntimeError("Run without -O")
assert sha256(archive.read_bytes()).hexdigest()=="eed6d1e0397de01e325f53ff65b90b0e923957aabc0313b1532518a463d13e33"
with ZipFile(archive) as logs:
    checks = dict(line.split("  ",1)[::-1] for line in logs.read("SHA256SUMS.txt").decode().splitlines())
    assert sorted(logs.namelist())==sorted([*checks,"SHA256SUMS.txt"])
    for path,digest in checks.items():
        assert sha256(logs.read(path)).hexdigest()==digest
    print("Cloud log archive OK",len(checks),"checked members")
    results = logs.read("results.txt").decode()
    post = logs.read("postflight.log").decode()
    pre = logs.read("preflight.log").decode()
    assert pre.count("73433a3ff07abe9d072f8de7ab4ccd8d4f3d8567")>=2
    assert "DIST_UNCHANGED" in post
    for marker in ["LIVS_CHECKOUT_PASS","LIVS_FIXTURE_PASS","CLOUD_BLENDER_STAGE_OK",
                   "4.5.1.stable.official.f62fdbde1","REIMPORT_OK","WIN64_EXPORT_ONLY"]:
        assert marker in results,marker
    assert "BLENDER_READBACK_PASS" in logs.read("readback.log").decode()
    for rev in "12":
        name = f"clip{rev}.log"
        for line in (p0/"evidence"/name).read_text().splitlines():
            if line.startswith("SAMPLE "):
                assert line in logs.read(name).decode()
    for v in "AB":
        filename = f"LIVS-P0-{v}.02.json"
        manifest = p0/"dist"/filename
        win = json.loads(manifest.read_bytes())
        assert win==json.loads(logs.read("reference/"+filename))
        path = manifest.with_suffix(".zip")
        build.verify(manifest,archive=path)
        # Independently predict the Linux archive digest from Windows bytes.
        # Change only the ZIP central directory 'version made by' OS byte in RAM.
        predicted = bytearray(path.read_bytes())
        with ZipFile(path) as z:
            pos = z.start_dir
            for member in z.infolist():
                assert predicted[pos:pos+4]==b"PK\x01\x02" and predicted[pos+5]==0
                predicted[pos+5]=3
                pos += 46+sum(struct.unpack_from("<HHH",predicted,pos+28))
        for route in ("regenerated","submitted"):
            cloud = json.loads(logs.read(route+"/"+filename))
            assert cloud["files"]==win["files"]
            assert build.entry(predicted)==cloud["zip"]
            print(v,route,"all files identical; archive OS-byte difference verified",cloud["zip"]["sha256"])
