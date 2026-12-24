"""Re-execute the archived commands on a new world. The published DB stays read-only."""
import json
from pathlib import Path
import sys

from measure import demand, read, save
from test_wardrobe import cli, inspect
from test_pattern import original_files
import wardrobe as w


def replay(ev, dest):
    data = [json.loads(row) for row in (ev/"requests.jsonl").read_text().splitlines()]
    offsets = {"stopped": "paused", "two-layers": "layered", "busy-washer": "washing", "no-cloth": "final"}
    db = dest/"replay.sqlite"
    cli(db, "init")
    checks = read(ev/"wardrobe.json")["T20"]
    restored = {}
    for frame in data:
        r = frame["request"]
        con = w.open_db(db)
        try:
            result = w.execute(con, r)
        finally:
            con.close()
        actual = inspect(db)
        demand(result == frame["result"] and w.c.action["digest"](actual) == frame["state"],
               f"diverged at {r['id']}")
        demand(actual["item"] == frame["items"] and actual["hold"] == frame["holds"]
               and actual["job"] == frame["jobs"] and actual["fabric"] == frame["fabric"]
               and actual["world"][0]["tick"] == frame["tick"], "projection mismatch")
        if r["id"] in offsets:
            point = offsets[r["id"]]
            saved = ev/(point+".sqlite")
            out = cli(saved, "verify")
            demand(actual == inspect(saved), point)
            demand(out["digest"] == frame["state"] and checks["logical_sha256"][point] ==
                   [frame["state"]]*2, point)
            restored[point] = out["digest"]
    demand(len(data) == checks["attempt_count"] == 73 and len(restored) == 4
           and len(actual["history"]) == checks["events"] == 71, "history incomplete")
    print("REPLAY", len(data), "requests and", len(actual["history"]), "unique events",
          len(restored), "reopened checkpoints", restored["final"])
    save(dest/"replay.json", restored)


def check_edits(ev, art, dest):
    original = original_files(ev/"final.sqlite")
    db = w.open_db(ev/"final.sqlite", readonly=True)
    plans = {r["command"]: json.loads(r["request"]) for r in db.execute("SELECT command,request FROM history")}
    db.close()
    obs = read(art/"reopened.json")
    rows = []
    for j, (label, axis, bound) in enumerate([("L-front", 0, 0), ("front", 2, 0), ("R-front", 0, 1)], 2):
        pair = []
        for version in (j-1, j):
            tag = f"G01-{version}"
            obj = obs[tag]["objects"][tag]
            pair.append(obj["panel_bounds_mm"][label][axis][bound])
        event_id = next(i["source"] for i in original if i["item"] == "G01" and i["edition"] == j)
        press = plans[plans[event_id]["draft"]]
        demand(pair[1]-pair[0] == press["delta"][axis], label)
        rows.append(dict(edition=j, command=event_id, anchor=press["anchor"], panel=label,
                         delta=press["delta"], edge_mm=pair))
    print("EDIT", len(rows), "committed displacements match physical mesh edges")
    save(dest/"edit-edges.json", rows)


if __name__ == "__main__":
    root, dest = map(Path, sys.argv[1:3])
    replay(root/"evidence", dest)
    check_edits(root/"evidence", root/"art", dest)
