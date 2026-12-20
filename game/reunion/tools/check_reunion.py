"""Link a UI recording and its restart to a verified host scenario."""
from __future__ import annotations
import argparse
from pathlib import Path
import json
import hashlib


def check(resident, ui, slot, report):
    result = {"id": resident, "sha256": {}, "checks": {}}

    def read(file):
        data = file.read_bytes()
        result["sha256"][file.name] = hashlib.sha256(data).hexdigest()
        return json.loads(data)

    meet = read(ui / f"ui-meet-{resident}.json")
    reload = read(ui / "ui-reload.json")
    reference = read(slot / "trace.json")
    restore = read(slot / "restore.json")
    checked = read(report)
    compare = checked["summary"]["host_comparison"]
    evidence = checked["provenance"]["sha256"]
    observations = meet["observations"]
    checks = result["checks"]
    result["build"] = meet["build"]
    checks["one_build"] = all(item["build"] == meet["build"]
                              for item in (reference, restore, reload, compare))
    checks["verified_scenario"] = (checked["summary"]["pass"] and compare["pass"]
                                   and compare["dummy"] is False and compare["primary_file_matches"]
                                   and all(evidence[k] == result["sha256"][k]
                                           for k in ["trace.json", "restore.json"]))
    checks["same_selection"] = meet["selected_start"]["active"] == resident == reload["initial"]["active"]
    checks["same_initial"] = meet["selected_start"] == reference["initial"]
    checks["same_commands"] = meet["commands"] == reference["commands"] and len(meet["commands"]) == 2190
    checks["same_result"] = meet["final"] == reference["world"] == restore["world"]
    checks["ui_restore"] = meet["final"] == reload["initial"]
    checks["menu_is_stationary"] = all(s["world"] == reload["initial"] for s in reload["snapshots"]
                                       if s["frame"] < 157)
    checks["visible_journal"] = (any(s["history"] and s["frame"] < 157 for s in reload["snapshots"])
                                 and any(s["history"] and len(s["world"]["events"]) == 5
                                         for s in meet["snapshots"]))
    checks["unbroken_history"] = (meet["final"]["events"] == reload["final"]["events"]
                                   == [o["event"] for o in observations])
    kinds = [o["event"]["kind"] for o in observations]
    checks["sequence"] = kinds == ["meet", "part", "depart", "arrive", "reunite"]
    checks["visibility"] = bool(checks["sequence"] and observations[0]["sight"]["visible"]
                                 and observations[-1]["sight"]["visible"]
                                 and all(o["sight"] == {"hidden": True, "visible": False, "wall": True}
                                         for o in observations[2:4]))
    other = "M01" if resident == "F01" else "F01"
    checks["same_residents"] = (all(meet["final"]["livs"][who]["id"] == who
                                    for who in [resident, other])
                               and all(o["event"]["actor"] == other for o in observations[2:4])
                               and reload["initial"]["livs"][other]["plan"] == "arrived")
    result["observations"] = observations
    result["restored_tick"] = reload["initial"]["tick"]
    result["pass"] = all(checks.values())
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("id", choices=("M01", "F01"))
    p.add_argument("ui", type=Path)
    p.add_argument("slot", type=Path)
    p.add_argument("verified", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    report = check(args.id, args.ui, args.slot, args.verified)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(args.id, report["build"], "unmet", [k for k, v in report["checks"].items() if not v])
    if not report["pass"]:
        raise SystemExit(1)
