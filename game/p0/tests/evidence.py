"""Audit submitted records independently of the game. Python 3, standard library."""
import json, hashlib, sys
from pathlib import Path

p0 = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(p0))
import build
proof = p0/"evidence"
for v in "AB":
    manifest = p0/"dist"/("LIVS-P0-"+v+".02.json")
    build.verify(manifest,manifest.with_suffix(".zip"))
groups = [["fixed-A","fixed-A-restart","fixed-B","fixed-B-restart"],
          ["baseline","damaged-retest","interrupted","unlaunchable"]]
save = hashlib.sha256((proof/"test-save.txt").read_bytes()).hexdigest()
for group in groups:
    links, paths = set(),set()
    for case in group:
        result = json.loads((proof/case/"result.json").read_text())
        events = [json.loads(line) for line in (proof/case/"run.jsonl").read_text().splitlines()]
        v = "B" if case.startswith("fixed-B") else "A"
        manifest = json.loads((p0/"dist"/("LIVS-P0-"+v+".02.json")).read_text())
        assert result["exit"]==0 and result["keys"][-1]=="escape"
        assert result["save_sha256"]==save
        assert result["read"]==(proof/"test-save.txt").read_text().strip()
        assert result["a_only"]==(v=="A")
        assert result["build"]==manifest["build"] and result["color"]==manifest["vase"]
        assert result["exe_sha256"]==manifest["files"]["LIVS.exe"]["sha256"]
        assert result["pck_sha256"]==manifest["files"]["LIVS.pck"]["sha256"]
        assert any(e["event"]=="draw" for e in events)
        assert result["keys"]==[e["event"] for e in events if e["event"]!="draw"]
        for e in events:
            assert e["build"]==result["build"] and e["pid"]==result["pid"]
            assert e["save"]==result["read"] and e["vase"]==result["color"]
            assert e["exe"]==result["exe"].replace(chr(92),"/")
        if case.startswith("fixed"):
            assert events[0]["exe"]=="D:/LIVS/Playtest/LIVS.exe"
            if not case.endswith("restart"):
                assert max(abs(e["yaw"]) for e in events)>.4
                assert max(abs(e["position"][2]-events[0]["position"][2]) for e in events)>1.4
        links.add(result["link_sha256"])
        paths.add(result["exe"])
        print(case,result["build"],result["startup_ms"],"ms",result["exe"])
    assert len(paths)==len(links)==1
assert json.loads((proof/"baseline/result.json").read_text())["link_sha256"] != json.loads((proof/"fixed-A/result.json").read_text())["link_sha256"]
for item in ("clip1","clip2"):
    log = (proof/(item+".log")).read_text()
    assert "FAIL" not in log and "SAMPLE pip" in log
    sample = log.split("SAMPLE bend")[1].split("start=")[1].strip()
    if item=="clip1":
        baseline = sample
    else:
        assert sample == baseline
print("PACKAGE AND WINDOWS RECORDS OK. Cloud execution and visual review are separate.")
