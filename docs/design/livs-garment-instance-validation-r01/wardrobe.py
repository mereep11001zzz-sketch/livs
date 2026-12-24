"""One synthetic world. CLI input is a JSON request, with a single SQLite commit."""
import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

import contracts as c
import pattern as p
from pattern import require

HERE = Path(__file__).resolve().parent


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def one(db, stmt, *params):
    row = db.execute(stmt, params).fetchone()
    require(row is not None, "not-found")
    return dict(row)


def snapshot(db, audit=True):
    # Order by *all* columns; every table here has a primary key.
    tables = db.execute("SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name")
    data = {}
    for name, in tables:
        if name == "history" and not audit:
            continue
        rows = [dict(x) for x in db.execute(f'SELECT * FROM "{name}"')]
        data[name] = sorted(rows, key=wire)
    return data


def digest(db, audit=False):
    return c.action["digest"](snapshot(db, audit))


def open_db(path, readonly=False):
    mode = "ro" if readonly else "rw"
    db = sqlite3.connect(Path(path).resolve().as_uri()+"?mode="+mode, uri=True,
                         timeout=8, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    if db.execute("PRAGMA user_version").fetchone()[0] != 1:
        raise RuntimeError("unsupported schema")
    if not readonly:
        db.execute("PRAGMA synchronous=FULL")
    return db


def add_design(db, name, old, maker, spec):
    p.check_net(p.net(spec))
    db.execute("INSERT INTO design VALUES(?,?,?,?,?,?)",
               (name, old, maker, wire(spec), p.area(spec), p.mass_mg(spec)))


def create_item(db, item, design, owner, location, maker, cmd):
    db.execute("INSERT INTO item(id,owner,place) VALUES(?,?,?)", (item, owner, location))
    db.execute("INSERT INTO version VALUES(?,1,?,?,'create',?)", (item, design, maker, cmd))


def seed(path):
    # Never replace an existing file.
    Path(path).touch(exist_ok=False)
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.executescript(c.LEDGER_SQL + (HERE / "schema.sql").read_text())
    db.execute("BEGIN IMMEDIATE")
    add_design(db, "D.1", None, "M", p.BASE)
    add_design(db, "O.1", None, "M", p.OUTER)
    for item in ("G01", "G02"):
        create_item(db, item, "D.1", "S", "shelf", "M", "origin")
        db.execute("INSERT INTO stock VALUES(?,60)", (item,))
    create_item(db, "G03", "O.1", "A", "folded", "M", "origin")
    db.commit()
    db.close()


def get(db, item):
    x = one(db, "SELECT * FROM garment WHERE id=?", item)
    x["spec"] = json.loads(x["spec"])
    return x


def selection(db, item=None):
    if item is not None:
        rows = db.execute("SELECT * FROM selectable WHERE id=?", (item,))
    else:
        rows = db.execute("SELECT * FROM selectable ORDER BY id")
    return [dict(row) for row in rows]


def verify(db):
    # Called after each request and again on reopened snapshots.
    if not c.ledger["invariant"](db):
        raise RuntimeError("unbalanced or corrupt")
    for label, query in {
        "counterparty": """SELECT 1 FROM sale s JOIN event e ON s.payment=e.id
         WHERE e.actor_id<>s.buyer OR e.amount<>s.amount OR e.src<>s.buyer||'-Y'
         OR e.dst<>s.old_owner||'-Y' OR
         (SELECT delta FROM posting WHERE event_id=e.id AND account_id=e.src)<>-e.amount""",
        "missing-sale": "SELECT 1 FROM event e LEFT JOIN sale s ON s.payment=e.id WHERE s.item IS NULL",
        "location": """SELECT 1 FROM item i LEFT JOIN stock s ON s.item=i.id
          LEFT JOIN hold h ON h.item=i.id LEFT JOIN job j ON j.item=i.id
          LEFT JOIN sale t ON t.item=i.id
          WHERE ((i.place IN ('shelf','trial'))<>(s.item IS NOT NULL))
          OR ((s.item IS NOT NULL)<>(i.owner='S')) OR (t.item IS NOT NULL AND t.buyer<>i.owner)
          OR ((i.place='trial')<>(coalesce(h.stage,'')='trial'))
          OR ((i.place IN ('wash','repair'))<>(j.item IS NOT NULL))
          OR (j.item IS NOT NULL AND (j.tool<>i.place OR j.operator<>i.owner))""",
        "history of construction": """SELECT 1 FROM item i WHERE
           (SELECT count(*) FROM version WHERE item=i.id)<>i.edition OR
           (SELECT max(edition) FROM version WHERE item=i.id)<>i.edition""",
        "layer": """SELECT 1 FROM item o WHERE layer=1 AND NOT EXISTS
         (SELECT 1 FROM item WHERE wearer=o.wearer AND layer=0)""",
        "clock": """SELECT 1 FROM hold WHERE until_tick<=(SELECT tick FROM world)
                  UNION ALL SELECT 1 FROM job WHERE due<=(SELECT tick FROM world)""",
    }.items():
        if db.execute(query).fetchone():
            raise RuntimeError("invariant: "+label)
    for r in db.execute("SELECT * FROM design"):
        spec = json.loads(r["spec"])
        if r["area_mm2"] != p.area(spec) or r["mass_mg"] != p.mass_mg(spec):
            raise RuntimeError("area or mass")
    totals = {}
    for lot in db.execute("SELECT * FROM fabric ORDER BY lot"):
        opening = db.execute("""SELECT sum(d.area_mm2) FROM version v JOIN design d ON v.design=d.id
            WHERE v.command='origin' AND json_extract(d.spec,'$.cloth')=?""",
                             (lot["cloth"],)).fetchone()[0] or 0
        now = db.execute("SELECT sum(area_mm2) FROM garment WHERE json_extract(spec,'$.cloth')=?",
                         (lot["cloth"],)).fetchone()[0] or 0
        used, scrap = db.execute("""SELECT coalesce(sum(used_mm2),0),coalesce(sum(returned_mm2),0)
                                   FROM cut WHERE lot=?""", (lot["lot"],)).fetchone()
        total = lot["opening_mm2"]+opening
        if (total != now + lot["unused_mm2"] + lot["offcut_mm2"]
                or lot["unused_mm2"] + used != lot["opening_mm2"] or scrap != lot["offcut_mm2"]):
            raise RuntimeError("cut balance")
        totals[lot["lot"]] = dict(total_mm2=total, in_items_mm2=now,
                                 unused_mm2=lot["unused_mm2"], recovered_mm2=scrap)
    return totals


def fault(selected, name, status):
    if selected == name:
        print(name, file=sys.stderr, flush=True)
        os._exit(status)  # Real unclean child exit. Only the fault tests opt in.


def release(db, item):
    db.execute("DELETE FROM hold WHERE item=?", (item,))
    db.execute("UPDATE item SET place='shelf',rev=rev+1 WHERE id=?", (item,))


def advance(db, minutes):
    require(type(minutes) is int and 1 <= minutes <= 2880, "duration")
    w = one(db, "SELECT * FROM world")
    tick, seconds = c.advance(w, minutes)
    db.execute("UPDATE world SET tick=?,motion_s=?", (tick, seconds))
    # Synthetic exposure counters. Change only the actual objects in use.
    db.execute("""UPDATE item SET soil=soil+?,abrasion=abrasion+?,worn_min=worn_min+?,rev=rev+1
                 WHERE place='worn'""", (minutes, minutes, minutes))
    db.execute("""UPDATE item SET wet=max(0,wet-?),rev=rev+1
                 WHERE wet>0 AND place='folded'""", (minutes,))
    done = []
    for item, in db.execute("SELECT item FROM hold WHERE until_tick<=? ORDER BY item", (tick,)).fetchall():
        release(db, item)
        done.append(["expired", item])
    for j in db.execute("SELECT * FROM job WHERE due<=? ORDER BY item", (tick,)).fetchall():
        if j["tool"] == "wash":
            db.execute("UPDATE item SET soil=0,wet=? WHERE id=?",
                       (max(0, 10-(tick-j["due"])), j["item"]))
        else:
            db.execute("UPDATE item SET damage=0 WHERE id=?", (j["item"],))
        db.execute("UPDATE item SET place='folded',rev=rev+1 WHERE id=?", (j["item"],))
        db.execute("DELETE FROM job WHERE item=?", (j["item"],))
        done.append([j["tool"], j["item"]])
    return dict(tick=tick, completed=done)


def acquire(db, r, g, tick, crash):
    who, key, kind = r["actor"], g["id"], r["op"]
    hold = db.execute("SELECT * FROM hold WHERE item=?", (key,)).fetchone()
    require(g["owner"] == "S", "gone")
    require(not hold or hold["who"] == who, "reserved")
    if kind == "release":
        require(hold, "not-held")
        release(db, key)
        return {"place": "shelf"}
    require(r["path"] in ("direct", "list"), "path")
    if not hold:
        rows = selection(db, key if r["path"] == "direct" else None)
        require(any(x["id"] == key for x in rows), "not-selectable")
    if kind == "reserve":
        require(not hold and not db.execute("SELECT 1 FROM hold WHERE who=?", (who,)).fetchone(), "busy")
        db.execute("INSERT INTO hold VALUES(?,?,'reserve',?)", (key, who, tick+5))
        db.execute("UPDATE item SET rev=rev+1 WHERE id=?", (key,))
        return {"until": tick+5}
    if kind == "try":
        require(hold and hold["stage"] == "reserve", "not-reserved")
        require(not db.execute("SELECT 1 FROM item WHERE wearer=?", (who,)).fetchone(), "occupied")
        require(p.block(g["spec"])["result"] == "clear", "clearance")
        db.execute("UPDATE hold SET stage='trial' WHERE item=?", (key,))
        db.execute("UPDATE item SET place='trial',rev=rev+1 WHERE id=?", (key,))
        return {"trial": key, "owner": g["owner"]}
    require(r["consent"] is True, "consent")
    amount = one(db, "SELECT amount FROM stock WHERE item=?", key)["amount"]
    require(type(r["amount"]) is int and amount == r["amount"], "price")
    src, dst = r["wallet"], "S-Y"
    require(src in c.ledger["visible_accounts"](db, who), "permission")
    a, b = (one(db, "SELECT * FROM account WHERE id=?", i) for i in (src, dst))
    require(a["owner"] == who and a["world"] == b["world"] == "W", "permission")
    status, pair = c.quote_payment(who, dict(owner=a["owner"], active=not a["frozen"]),
                                   dict(accepts=not b["frozen"], online=True),
                                   a["balance"], b["balance"], amount, r["id"])
    require(status == "applied", status)
    db.execute("INSERT INTO event VALUES(?,?,?,?,?,?,?)",
               (r["id"], who, src, dst, amount, g["rev"], tick))
    db.execute("UPDATE account SET balance=? WHERE id=?", (pair[0], src))
    fault(crash, "debit", 71)
    db.execute("UPDATE account SET balance=? WHERE id=?", (pair[1], dst))
    db.executemany("INSERT INTO posting VALUES(?,?,?)",
                   [(r["id"], src, -amount), (r["id"], dst, amount)])
    db.execute("DELETE FROM hold WHERE item=?", (key,))
    db.execute("DELETE FROM stock WHERE item=?", (key,))
    db.execute("UPDATE item SET owner=?,place='hand',rev=rev+1 WHERE id=?", (who, key))
    fault(crash, "owner", 72)
    db.execute("INSERT INTO sale VALUES(?,?,?,?,?,'S','hand')", (key, r["id"], who, amount, r["path"]))
    return dict(received=key, delivered="hand", paid_Y=amount, owner=who)


def change(db, r, g):
    kind, key, who = r["op"], g["id"], r["actor"]
    layers = {v["layer"]: v["id"] for v in db.execute("SELECT * FROM item WHERE wearer=?", (who,))}
    if kind == "doff":
        require(g["place"] == "worn", "not-worn")
        require(g["layer"] == max(layers), "outer-first")
        db.execute("""UPDATE item SET wearer=NULL,layer=NULL,place='folded',rev=rev+1
                     WHERE id=?""", (key,))
        return {"folded": key}
    layer = r["layer"]
    require(type(layer) is int and layer in (0, 1), "layer")
    require(g["place"] in ("hand", "folded"), "unavailable")
    require(not g["wet"] and not g["damage"], "needs-care")
    require(not db.execute("SELECT 1 FROM hold WHERE who=? AND stage='trial'", (who,)).fetchone(),
            "trial-occupied")
    if layer == 0:
        require(1 not in layers, "outer-first")
        require(p.block(g["spec"])["result"] == "clear", "clearance")
    else:
        require(0 in layers, "inner-first")
        fit = p.layering(get(db, layers[0])["spec"], g["spec"])
        require(fit["fits"], "layer-collision")
    if kind == "switch":
        require(layer in layers and layers[layer] == r["from_item"], "stale-layer")
        old = get(db, layers[layer])
        require(r["from_rev"] == old["rev"], "stale-layer")
        db.execute("""UPDATE item SET wearer=NULL,layer=NULL,place='folded',rev=rev+1
                      WHERE id=?""", (old["id"],))
    else:
        require(layer not in layers, "occupied")
    db.execute("UPDATE item SET wearer=?,layer=?,place='worn',rev=rev+1 WHERE id=?",
               (who, layer, key))
    return dict(worn=key, layer=layer, removed=layers.get(layer))


def care(db, r, g, tick):
    kind, key, who = r["op"], g["id"], r["actor"]
    if kind == "tear":
        require(g["place"] == "worn" and not g["damage"], "not-worn")
        db.execute("UPDATE item SET damage=1,rev=rev+1 WHERE id=?", (key,))
        return {"damage": 1}
    if kind == "interrupt":
        j = one(db, "SELECT * FROM job WHERE item=?", key)
        db.execute("DELETE FROM job WHERE item=?", (key,))
        db.execute("UPDATE item SET place='folded',rev=rev+1 WHERE id=?", (key,))
        return {"stopped": j["tool"], "spent_min": tick-j["started"], "started_by": j["command"]}
    require(g["place"] in ("hand", "folded"), "unavailable")
    require(not db.execute("SELECT 1 FROM job WHERE tool=?", (kind,)).fetchone(), "tool-busy")
    if kind == "repair":
        require(g["damage"] and not g["wet"], "not-repairable")
        resource, duration = "thread", 6
    else:
        require(g["soil"] > 0, "already-clean")
        resource, duration = "detergent", 12
    n = db.execute(f"UPDATE person SET {resource}={resource}-1 WHERE id=? AND {resource}>0",
                   (who,)).rowcount
    require(n == 1, "no-supply")
    db.execute("INSERT INTO job VALUES(?,?,?,?,?,?)", (key, kind, who, tick, tick+duration, r["id"]))
    db.execute("UPDATE item SET place=?,rev=rev+1 WHERE id=?", (kind, key))
    return dict(job=kind, due=tick+duration, spent=resource)


def tailor(db, r, g, crash):
    who, key, kind = r["actor"], g["id"], r["op"]
    if kind == "draft":
        spec = p.drag(g["spec"], r["anchor"], r["delta"])
        problem = None
        try:
            p.check_net(p.net(spec))
        except ValueError as e:
            problem = str(e)
        db.execute("INSERT INTO draft VALUES(?,?,?,?,?,?,'pending')",
                   (r["id"], who, key, g["rev"], wire(spec), problem))
        return dict(draft=r["id"], problem=problem, applicable=problem is None)
    make = kind == "make"
    if not make:
        d = one(db, "SELECT * FROM draft WHERE id=?", r["draft"])
        require((d["who"], d["source"], d["status"]) == (who, key, "pending"), "draft-closed")
        if kind == "discard":
            db.execute("UPDATE draft SET status='cancelled' WHERE id=?", (d["id"],))
            return {"cancelled": d["id"]}
        require(d["problem"] is None, "invalid-pattern")
        require(g["rev"] == d["revision"], "stale-draft")
    require(g["place"] in ("hand", "folded") and not g["wet"] and not g["damage"], "unavailable")
    if make:
        item, spec, design, edition = r["new"], g["spec"], g["design"], 1
        require(not db.execute("SELECT 1 FROM item WHERE id=?", (item,)).fetchone(), "existing-id")
    else:
        item, spec, design, edition = key, json.loads(d["candidate"]), "D."+r["id"], g["edition"]+1
    p.check_net(p.net(spec))
    pieces = p.cutting(None if make else g["spec"], spec)
    require(pieces, "unchanged")
    used, recovered = sum(x[1] for x in pieces), sum(x[2] for x in pieces)
    lot = one(db, "SELECT * FROM fabric WHERE owner=? AND cloth=?", who, spec["cloth"])
    require(lot["unused_mm2"] >= used, "fabric")
    db.execute("UPDATE fabric SET unused_mm2=unused_mm2-?,offcut_mm2=offcut_mm2+? WHERE lot=?",
               (used, recovered, lot["lot"]))
    fault(crash, "cut", 74)
    if make:
        create_item(db, item, design, who, "folded", who, r["id"])
    else:
        add_design(db, design, g["design"], who, spec)
        db.execute("INSERT INTO version VALUES(?,?,?,?,'remake',?)", (item, edition, design, who, r["id"]))
        db.execute("UPDATE item SET edition=?,rev=rev+1 WHERE id=?", (edition, key))
        db.execute("UPDATE draft SET status='made' WHERE id=?", (d["id"],))
    db.executemany("INSERT INTO cut VALUES(?,?,?,?,?,?,?)",
                   [(r["id"], item, edition, lot["lot"], *m) for m in pieces])
    elapsed = 2*len(pieces)
    out = advance(db, elapsed)
    return dict(item=item, edition=edition, design=design, used_mm2=used, returned_mm2=recovered,
                minutes=elapsed, clock=out)


def apply(db, r, crash):
    kind, who = r["op"], r["actor"]
    require(r["world"] == "W", "world")
    w = one(db, "SELECT * FROM world")
    require(r["mode"] in ("direct", "delegated"), "mode")
    person = one(db, "SELECT * FROM person WHERE id=?", who)
    if kind == "participants":
        require(who == "A" and type(r["count"]) is int and 0 <= r["count"] <= 2, "authority")
        db.execute("UPDATE world SET participants=?", (r["count"],))
        return {"participants": r["count"]}
    if kind == "step":
        return advance(db, r["minutes"])
    require(w["participants"] > 0, "world paused")
    g = get(db, r["item"])
    require(type(r["rev"]) is int and g["rev"] == r["rev"], "stale")
    require(c.action["allowed"](person, dict(mass_kg=g["mass_mg"]/1_000_000, grip_mm=40), "carry"),
            "grip")
    if kind in ("buy", "try", "reserve", "release"):
        return acquire(db, r, g, w["tick"], crash)
    require(g["owner"] == who, "ownership")
    if kind in ("wear", "doff", "switch"):
        return change(db, r, g)
    if kind in ("wash", "tear", "interrupt", "repair"):
        return care(db, r, g, w["tick"])
    if kind in ("draft", "discard", "remake", "make"):
        return tailor(db, r, g, crash)
    raise ValueError("operation")


def execute(db, r, crash=None):
    db.execute("BEGIN IMMEDIATE")
    try:
        raw = wire(r)
        seen = db.execute("SELECT request,result FROM history WHERE command=?", (r["id"],)).fetchone()
        if seen:
            db.rollback()
            if raw == seen["request"]:
                return json.loads(seen["result"])
            return {"ok": False, "reason": "changed-intent"}
        start = one(db, "SELECT tick FROM world")["tick"]
        prior = digest(db)
        db.execute("SAVEPOINT effects")
        try:
            result = dict(ok=True, **apply(db, r, crash))
        except ValueError as e:
            db.execute("ROLLBACK TO effects")
            result = dict(ok=False, reason=str(e))
        db.execute("RELEASE effects")
        verify(db)
        end = one(db, "SELECT tick FROM world")["tick"]
        after = digest(db)
        if not result["ok"] and after != prior:
            raise RuntimeError("rejection changed world")
        db.execute("INSERT INTO history VALUES(NULL,'W',?,?,?,?,?,?,?,?)",
                   (r["id"], r["actor"], r["mode"], start, end, raw, wire(result), after))
        db.commit()
        fault(crash, "committed", 73)
        return result
    except BaseException:
        db.rollback()
        raise


def backup(db, target):
    Path(target).touch(exist_ok=False)
    dst = sqlite3.connect(target)
    try:
        db.backup(dst)
        dst.execute("PRAGMA journal_mode=DELETE")  # self-contained portable copy
    finally:
        dst.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("database", type=Path)
    ap.add_argument("verb", choices=("init", "send", "show", "verify", "backup", "select"))
    ap.add_argument("value", nargs="?")
    ap.add_argument("--fault", choices=("debit", "owner", "cut", "committed"))
    ap.add_argument("--barrier", action="store_true")
    args = ap.parse_args()
    if args.verb == "init":
        seed(args.database)
    db = open_db(args.database, readonly=args.verb not in ("send", "init"))
    try:
        if args.verb == "send":
            if args.barrier:
                print("READY", flush=True)
                require(sys.stdin.readline().strip() == "GO", "barrier")
            out = execute(db, json.loads(args.value or sys.stdin.read()), args.fault)
        elif args.verb == "select":
            out = selection(db, args.value)
        elif args.verb == "show":
            out = snapshot(db)
        elif args.verb == "backup":
            backup(db, args.value)
            out = {"digest": digest(db, True)}
        else:
            out = dict(ledger=verify(db), digest=digest(db, True), business=digest(db),
                       schema=db.execute("PRAGMA user_version").fetchone()[0],
                       journal=db.execute("PRAGMA journal_mode").fetchone()[0],
                       world=one(db, "SELECT * FROM world"))
    finally:
        db.close()
    print(wire(out))


if __name__ == "__main__":
    main()
