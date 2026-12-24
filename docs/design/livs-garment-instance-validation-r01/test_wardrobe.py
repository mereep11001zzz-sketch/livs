"""Run real CLI operations from independent processes and verify actual database rows."""
import csv
import json
import os
import selectors
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import wardrobe as w
from measure import Checks, demand, save, read

HERE = Path(__file__).resolve().parent
PY = [sys.executable, "-B", str(HERE / "wardrobe.py")]


def cli(db, *args, status=0):
    child = subprocess.run([*PY, str(db), *args], text=True, capture_output=True, timeout=25)
    demand(child.returncode == status, (args, child.returncode, child.stdout, child.stderr))
    if status:
        return dict(status=status, stderr=child.stderr.strip().splitlines()[-1], stdout=child.stdout)
    return json.loads(child.stdout)


def req(name, op, item="G01", actor="A", rev=0, **extra):
    base = dict(id=name, op=op, actor=actor, mode="direct", world="W")
    if item:
        base.update(item=item, rev=rev)
    if op in ("reserve", "try", "buy"):
        base.update(path="direct")
    if op == "buy":
        base.update(amount=60, consent=True, wallet=actor+"-Y")
    return {**base, **extra}


def inspect(db):
    conn = w.open_db(db, readonly=True)
    try:
        w.verify(conn)
        return w.snapshot(conn)
    finally:
        conn.close()


def lookup(state, key, name="item"):
    return next(x for x in state[name] if x["id"] == key)


def view(s, name):
    return {k: lookup(s, name)[k] for k in ("id", "owner", "place", "wearer", "layer", "edition",
                                             "worn_min", "soil", "abrasion", "wet", "damage")}


def balances(s):
    return {a["id"]: a["balance"] for a in s["account"]}


def sale_ok(s):
    demand(len(s["sale"]) == len(s["event"]) == 1 and len(s["posting"]) == 2, "sale count")
    sale = s["sale"][0]
    owner = lookup(s, "G01")["owner"]
    demand(owner == sale["buyer"] and sale["amount"] == 60, "delivery")
    demand(sum(x["amount"] for x in s["event"]) == balances(s)["S-Y"] == 60, "debit credit")
    demand(lookup(s, "G01")["place"] == "hand" and s["stock"] == [{"item": "G02", "amount": 60}],
           "duplicate location")
    return owner


class Run:
    def __init__(self, root):
        self.root = root
        self.db = root/"live.sqlite"
        self.check = Checks()
        self.initial = cli(self.db, "init")
        self.state = inspect(self.db)
        self.trace = []
        self.crashes = []

    def checkpoint(self, tag):
        path = self.root/(tag+".sqlite")
        rec = cli(self.db, "backup", str(path))
        reopened = cli(path, "verify")
        demand(rec["digest"] == reopened["digest"] and self.state == inspect(path), tag)
        return reopened

    def cmd(self, name, op, item="G01", actor="A", reject=None, **data):
        current = lookup(self.state, item)["rev"] if item else 0
        rev = data.pop("rev", current)
        r = req(name, op, item, actor, rev, **data)
        return self.send(r, reject)

    def step(self, name, t, reject=None):
        return self.cmd(name, "step", None, minutes=t, reject=reject)

    def send(self, r, reject=None):
        before = self.state
        result = cli(self.db, "send", w.wire(r))
        after = inspect(self.db)
        if reject:
            demand(result == dict(ok=False, reason=reject), (r, result, reject))
            demand(all(after[k] == v for k, v in before.items() if k != "history"), r)
        else:
            demand(result["ok"], (r, result))
        if any(e["command"] == r["id"] for e in before["history"]):
            demand(before == after, "replay mutated DB")
        else:
            event = max(after["history"], key=lambda e: e["seq"])
            demand(event["seq"] == len(after["history"]) == len(before["history"])+1
                   and json.loads(event["request"]) == r and json.loads(event["result"]) == result
                   and event["state_sha256"] == w.c.action["digest"](
                       {k: v for k, v in after.items() if k != "history"}), r)
        self.state = after
        self.trace.append(dict(request=r, result=result, state=w.c.action["digest"](after),
                               tick=after["world"][0]["tick"], items=after["item"],
                               holds=after["hold"], jobs=after["job"], fabric=after["fabric"]))
        return result

    def crash(self, r, phase, status):
        before = cli(self.db, "verify")["digest"]
        log = cli(self.db, "send", w.wire(r), "--fault", phase, status=status)
        demand(log["stderr"] == phase and not log["stdout"], log)
        restored = cli(self.db, "verify")["digest"]
        demand((before != restored) == (status == 73), phase)
        entry = dict(command=r, phase=phase, before=before, reopened=restored, **log)
        self.crashes.append(entry)
        self.state = inspect(self.db)
        return entry


def selection_run(t):
    check = t.check.add
    g = lambda k: lookup(t.state, k)
    rows = cli(t.db, "select")
    exact = [cli(t.db, "select", x)[0] for x in ("G01", "G02")]
    check("T02", rows == exact and [q["id"] for q in rows] == ["G01", "G02"]
          and rows[0]["design"] == rows[1]["design"] == "D.1"
          and rows[0]["spec"] == rows[1]["spec"], direct=exact, listed=rows)
    t.cmd("hold", "reserve")
    t.cmd("fit", "try")
    trial = t.state
    demand(g("G01")["place"] == "trial" and g("G01")["owner"] == "S"
           and not cli(t.db, "select", "G01") and not t.state["sale"], "trial")
    t.cmd("again", "try", reject="not-reserved")
    t.cmd("compete", "buy", actor="B", path="list", reject="reserved")
    t.cmd("try-wear", "wear", "G03", layer=0, reject="trial-occupied")
    t.cmd("put-back", "release")
    demand(g("G01")["place"] == "shelf" and not t.state["hold"], "release")
    t.cmd("timed", "reserve", actor="B", path="list")
    expired = t.step("expire", 5)
    check("T03", g("G01")["place"] == "shelf" and not t.state["hold"]
          and expired["completed"] == [["expired", "G01"]] and len(cli(t.db, "select")) == 2
          and lookup(trial, "G03") == g("G03") and trial["hold"][0]["stage"] == "trial",
          trial=view(trial, "G01"), reservation=trial["hold"], released=expired)
    bad = [("stale", dict(rev=0)), ("consent", dict(consent=False)),
           ("permission", dict(wallet="B-Y")), ("world", dict(world="other")),
           ("price", dict(amount=-60)), ("price", dict(amount=True))]
    failures = [t.cmd(f"refuse-{i}", "buy", reject=reason, **data)
                for i, (reason, data) in enumerate(bad)]
    # Single input perturbation in an independent fresh copy.
    low = t.root/"low.sqlite"
    cli(low, "init")
    c = w.open_db(low)
    c.execute("UPDATE account SET opening=59,balance=59 WHERE id='B-Y'")
    c.close()
    prior = cli(low, "verify")
    poor = cli(low, "send", w.wire(req("lack", "buy", actor="B")))
    check("T05", poor == dict(ok=False, reason="funds")
          and cli(low, "verify")["business"] == prior["business"] and not t.state["sale"],
          refused=failures, insufficient=poor, low_balance_Y=59, before=prior["business"])
    order = req("one", "buy", rev=g("G01")["rev"])
    first = t.send(order)
    owner = sale_ok(t.state)
    demand(cli(t.db, "select", "G01") == [] and [x["id"] for x in cli(t.db, "select")] == ["G02"],
           "withdrawn from both paths")
    check("T01", owner == "A" and t.initial["journal"] == "wal"
          and balances(t.state) == {"A-Y": 90, "B-Y": 60, "S-Y": 60}
          and t.state["world"][0]["motion_s"] == 25 and t.state["world"][0]["tick"] == 5,
          balances=balances(t.state), time=t.state["world"], postings=t.state["posting"])
    repeat = t.send(order)
    conflict = t.send(dict(order, amount=61), "changed-intent")
    gone = t.cmd("double", "buy", actor="B", path="list", reject="gone")
    check("T06", repeat == first and sale_ok(t.state) == "A",
          original=first, replay=repeat, conflict=conflict, sold=gone)
    t.cmd("two", "buy", "G02", path="list")
    check("T04", not cli(t.db, "select") and not cli(t.db, "select", "G02")
          and [g(k)["place"] for k in ("G01", "G02")] == ["hand", "hand"]
          and {x["path"] for x in t.state["sale"]} == {"direct", "list"}
          and len(t.state["posting"]) == 4 and len(t.state["sale"]) == 2
          and balances(t.state) == {"A-Y": 30, "B-Y": 60, "S-Y": 120},
          sales=t.state["sale"], balances=balances(t.state))


def dressing_run(t):
    check = t.check.add
    a, b, o = "G01", "G02", "G03"
    g = lambda k: lookup(t.state, k)
    t.cmd("wear", "wear", layer=0)
    denied = [
        t.cmd("worn-twice", "wear", layer=0, reject="unavailable"),
        t.cmd("other-person", "wear", actor="B", layer=0, mode="delegated", reject="ownership"),
        t.cmd("busy", "wear", b, layer=0, reject="occupied"),
        t.cmd("wrong-switch", "switch", b, layer=0, from_item=a, from_rev=0, reject="stale-layer")]
    check("T07", g(a)["wearer"] == "A" and g(b)["wearer"] is None,
          worn=view(t.state, a), refused=denied)
    t.step("tomorrow", 1451)
    t.cmd("logout", "participants", None, count=0)
    t.step("stopped", 10, "world paused")
    paused = t.checkpoint("paused")
    t.cmd("return", "participants", None, count=1)
    check("T08", paused["world"]["tick"] == 1456 and paused["world"]["participants"] == 0
          and g(a)["place"] == "worn" and g(a)["layer"] == 0 and g(a)["wearer"] == "A"
          and g(a)["soil"] == g(a)["abrasion"] == g(a)["worn_min"] == 1451
          and g(b)["soil"] == g(b)["abrasion"] == g(b)["worn_min"] == 0,
          paused=paused, first=view(t.state, a), second=view(t.state, b))
    t.cmd("overlap", "wear", b, layer=1, reject="layer-collision")
    t.cmd("outer", "wear", o, layer=1)
    t.step("two-layers", 3)
    layered = t.checkpoint("layered")
    under = view(t.state, a)
    over = view(t.state, o)
    t.cmd("under-first", "doff", reject="outer-first")
    t.cmd("switch-hidden", "switch", b, layer=0, from_item=a,
          from_rev=g(a)["rev"], reject="outer-first")
    t.cmd("outer-off", "doff", o)
    t.cmd("inner-off", "doff")
    t.cmd("outer-only", "wear", o, layer=1, reject="inner-first")
    check("H01", under["wearer"] == over["wearer"] == "A" and (under["layer"], over["layer"]) == (0, 1)
          and (under["worn_min"], over["worn_min"]) == (1454, 3)
          and g(a)["place"] == g(o)["place"] == "folded"
          and g(a)["layer"] is None and g(o)["layer"] is None,
          inner=under, outer=over, reopened=layered["digest"], removed=[view(t.state, k) for k in (o, a)])
    t.cmd("again-inner", "wear", layer=0)
    t.cmd("change", "switch", b, from_item=a, from_rev=g(a)["rev"], layer=0, mode="delegated")
    t.cmd("wash", "wash")
    t.step("four", 4)
    t.cmd("busy-washer", "wear", layer=0, reject="unavailable")
    wet = view(t.state, a)
    t.checkpoint("washing")
    offset = len(t.trace)
    t.step("finish-wash", 8)
    washed = view(t.state, a)
    t.cmd("too-wet", "switch", from_item=b, from_rev=g(b)["rev"], layer=0, reject="needs-care")
    t.step("dry", 10)
    check("T09", wet["place"] == "wash" and wet["soil"] == 1454 and washed["wet"] == 10
          and washed["soil"] == g(a)["soil"] == g(a)["wet"] == 0 and g(a)["abrasion"] == 1454
          and g(a)["place"] == "folded" and g(b)["wearer"] == "A" and g(b)["worn_min"] == 22
          and lookup(t.state, "A", "person")["detergent"] == 1,
          during=wet, washed=washed, dry=view(t.state, a), current=view(t.state, b))
    # Fork a *copy* of the live washing snapshot. Both continue independently.
    resume = t.root/"resumed.sqlite"
    cli(t.root/"washing.sqlite", "backup", str(resume))
    for entry in t.trace[offset:]:
        demand(cli(resume, "send", w.wire(entry["request"])) == entry["result"], "continuation")
    restored = cli(resume, "verify")
    saved = cli(t.db, "verify")
    wrong = t.root/"unsupported.sqlite"
    cli(t.db, "backup", str(wrong))
    c = sqlite3.connect(wrong)
    c.execute("PRAGMA user_version=777")
    c.close()
    refusal = cli(wrong, "verify", status=1)
    check("T19", restored["digest"] == saved["digest"] and t.state == inspect(resume)
          and "unsupported schema" in refusal["stderr"],
          uninterrupted=saved["digest"], resumed=restored["digest"], rejected=refusal)
    t.cmd("change-back", "switch", from_item=b, from_rev=g(b)["rev"], layer=0)
    t.step("soil", 13)
    t.cmd("snag", "tear")
    t.cmd("remove-torn", "doff")
    t.cmd("repair-one", "repair")
    t.step("spent-time", 2)
    stopped = t.cmd("stop", "interrupt")
    partial = view(t.state, a)
    demand(not t.state["job"] and lookup(t.state, "A", "person")["thread"] == 1, "no refund")
    t.cmd("repair-two", "repair")
    t.step("repair-done", 6)
    check("T10", not t.state["job"] and stopped["spent_min"] == 2 and partial["damage"] == 1
          and g(a)["damage"] == 0 and g(a)["soil"] == partial["soil"] == 13
          and g(a)["abrasion"] == partial["abrasion"] == 1467
          and lookup(t.state, "A", "person")["thread"] == 0,
          interruption=stopped, partial=partial, complete=view(t.state, a))


def construction_run(t):
    def real(s):
        return {k: v for k, v in s.items() if k not in ("draft", "history")}

    g = lambda k: lookup(t.state, k)
    check = t.check.add
    before = t.state
    t.cmd("plan", "draft", anchor="left", delta=[120, 0, 0])
    t.cmd("drop", "discard", draft="plan")
    t.cmd("closed", "remake", draft="plan", reject="draft-closed")
    bad = t.cmd("bad-opening", "draft", anchor="neck", delta=[160, 0, 0])
    t.cmd("block-opening", "remake", draft="bad-opening", reject="invalid-pattern")
    demand(real(before) == real(t.state), "cancelled or invalid edit mutated real object")
    t.cmd("old-plan", "draft", anchor="left", delta=[120, 0, 0])
    t.cmd("wear-again", "wear", layer=0)
    t.step("one-more", 1)
    t.cmd("take-off", "doff")
    stale = t.cmd("apply-old", "remake", draft="old-plan", reject="stale-draft")
    check("T13", bad["problem"] == "opening" and not bad["applicable"]
          and lookup(t.state, "plan", "draft")["status"] == "cancelled"
          and lookup(t.state, "bad-opening", "draft")["problem"] == "opening"
          and len(t.state["version"]) == 3 and before["account"] == t.state["account"]
          and before["fabric"] == t.state["fabric"], invalid=bad, stale=stale,
          cancelled=lookup(t.state, "plan", "draft")["status"])
    denied = t.cmd("foreign", "draft", actor="B", anchor="hem", delta=[0, 0, 100], reject="ownership")
    pristine = t.state
    steps = []
    for edition, (anchor, delta, use, off) in enumerate([
            ("left", [120, 0, 0], 0, 76800), ("hem", [0, 0, 100], 0, 120000),
            ("right", [80, 0, 0], 230400, 179200)], 2):
        draft = t.cmd(anchor, "draft", anchor=anchor, delta=delta)
        demand(draft["applicable"], anchor)
        cmd = req(str(edition), "remake", rev=g("G01")["rev"], draft=anchor)
        if edition == 4:
            t.crash(cmd, "cut", 74)
        result = t.send(cmd)
        demand((result["used_mm2"], result["returned_mm2"]) == (use, off)
               and result["edition"] == edition and result["item"] == "G01", result)
        steps.append(result)
    prev, now = view(pristine, "G01"), view(t.state, "G01")
    versions = sorted((x for x in t.state["version"] if x["item"] == "G01"), key=lambda v: v["edition"])
    check("T14", {**prev, "edition": 4} == now and now["soil"] == 14 and now["worn_min"] == 1468
          and g("G02") == lookup(pristine, "G02") and g("G03") == lookup(pristine, "G03")
          and [x["design"] for x in versions] == ["D.1", "D.2", "D.3", "D.4"]
          and [x["maker"] for x in versions] == ["M", "A", "A", "A"],
          versions=versions, before=prev, after=now, cuts=steps, crash=t.crashes[0])
    duplicate = t.cmd("id-in-use", "make", new="G02", reject="existing-id")
    order = req("new", "make", rev=g("G01")["rev"], new="G04")
    ack = t.crash(order, "committed", 73)
    made = t.send(order)
    demand(made["item"] == "G04" and made["used_mm2"] == 1000800, made)
    shortage = t.cmd("no-cloth", "make", new="G05", reject="fabric")
    lot = next(x for x in t.state["fabric"] if x["lot"] == "roll-01")
    check("T15", len(t.state["item"]) == 4 and g("G04")["owner"] == "A"
          and lookup(t.state, "D.4", "design")["area_mm2"] == made["used_mm2"]
          and g("G04")["edition"] == 1 and g("G04")["worn_min"] == 0
          and g("G04")["soil"] == g("G04")["abrasion"] == 0
          and lot["unused_mm2"] == 368800 and lot["offcut_mm2"] == 376000
          and len(t.state["cut"]) == 26 and len(t.state["version"]) == 7,
          refused=[denied, duplicate, shortage], made=made, lot=lot, new=view(t.state, "G04"))
    return ack


def faults(folder, check, construction_crashes):
    records = []
    for phase, code in [("debit", 71), ("owner", 72), ("committed", 73)]:
        path = folder/phase
        path.mkdir()
        t = Run(path)
        order = req("only", "buy")
        event = t.crash(order, phase, code)
        before_retry = t.state
        received = t.send(order)
        demand(sale_ok(t.state) == "A" and received["paid_Y"] == 60, event)
        if code == 73:
            demand(before_retry == t.state, "lost response produced a duplicate")
        else:
            demand(not before_retry["posting"] and not before_retry["history"]
                   and lookup(before_retry, "G01")["owner"] == "S", phase)
        records.append(dict(**event, retry=received, final=cli(t.db, "verify")["digest"]))
    check("T17", len({ev["final"] for ev in records}) == 1
          and all(x["before"] == x["reopened"] for x in records[:2]+construction_crashes[:1]),
          before_commit=records[:2]+construction_crashes[:1])
    check("T18", records[2]["reopened"] == records[2]["final"]
          and records[2]["status"] == construction_crashes[1]["status"] == 73,
          sale=records[2], manufacture=construction_crashes[1])
    return records+construction_crashes


def races(root, check):
    rows = []
    orders = [req("shelf", "buy"), req("list", "buy", actor="B", path="list")]
    for i in range(10):
        path = root/f"race-{i:02d}.sqlite"
        cli(path, "init")
        # Both CLI children open this DB before the parent releases either one.
        children = [subprocess.Popen([*PY, str(path), "send", w.wire(r), "--barrier"],
                    text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for r in orders]
        try:
            with selectors.DefaultSelector() as sel:
                for child in children:
                    sel.register(child.stdout, selectors.EVENT_READ)
                while sel.get_map():
                    ready = sel.select(15)
                    demand(ready, "barrier timed out")
                    for key, _ in ready:
                        demand(key.fileobj.readline().strip() == "READY", "child exited before barrier")
                        sel.unregister(key.fileobj)
            start = time.monotonic_ns()
            for child in children[::1 if i%2 == 0 else -1]:
                child.stdin.write("GO\n")
                child.stdin.flush()
            results = []
            for child in children:
                out, err = child.communicate(timeout=15)
                demand(child.returncode == 0 and not err, err)
                results.append(json.loads(out))
            elapsed = (time.monotonic_ns()-start)/1e6
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                    child.wait()
        state = inspect(path)
        owner = sale_ok(state)
        demand(sum(r["ok"] for r in results) == 1 and len(state["history"]) == 2
               and next(r["owner"] for r in results if r["ok"]) == owner
               and next(r["reason"] for r in results if not r["ok"]) == "stale", results)
        rows.append(dict(round=i+1, released_first=orders[i%2]["path"], ready=2, guest=owner,
                         commands=orders, results=results, sale=state["sale"], accounts=balances(state),
                         postings=state["posting"], elapsed_ms=round(elapsed, 3)))
    check("T16", len(rows) == 10 and all(len(r["sale"]) == 1 for r in rows),
          rounds=len(rows), winners=[row["guest"] for row in rows], record="races.json")
    return rows


def timeline(trace, path):
    with path.open("w", newline="") as out:
        cols = ["n", "world_min", "command", "actor", "source", "operation", "target", "result",
                "item", "owner", "place", "edition", "rev", "layer", "worn_min", "soil",
                "wet", "abrasion", "damage", "unused_C1_mm2", "recovered_C1_mm2"]
        table = csv.writer(out, lineterminator="\n")
        table.writerow(cols)
        for n, frame in enumerate(trace, 1):
            r, ans = frame["request"], frame["result"]
            lot = next(x for x in frame["fabric"] if x["cloth"] == "C1")
            for x in sorted(frame["items"], key=lambda it: it["id"]):
                table.writerow([n, frame["tick"], r["id"], r["actor"], r["mode"], r["op"],
                                r.get("item"), ans.get("reason", "applied"),
                                *(x[k] for k in ("id", "owner", "place", "edition", "rev", "layer",
                                  "worn_min", "soil", "wet", "abrasion", "damage")),
                                lot["unused_mm2"], lot["offcut_mm2"]])


def scenario(root):
    root.mkdir()
    t = Run(root)
    selection_run(t)
    dressing_run(t)
    construction_run(t)
    final = t.checkpoint("final")
    save(root/"summary.json", dict(final=final, checks=t.check.results, crashes=t.crashes))
    with (root/"requests.jsonl").open("w") as f:
        for entry in t.trace:
            f.write(w.wire(entry)+"\n")
    print("independent run", len(t.trace), "requests,", len(t.state["history"]), "unique",
          final["digest"], flush=True)


def run(root, out):
    from shutil import copyfile
    root.mkdir()
    out.mkdir(exist_ok=True)
    for name in ("first", "repeat"):
        proc = subprocess.run([sys.executable, "-B", __file__, "--scenario", str(root/name)],
                              text=True, capture_output=True, timeout=240)
        print(name, proc.returncode, proc.stdout, proc.stderr, flush=True)
        demand(proc.returncode == 0, "scenario failed")
    first, repeat = root/"first", root/"repeat"
    src = read(first/"summary.json")
    chk = Checks()
    chk.results = src["checks"]
    digests = {}
    for point in ("paused", "layered", "washing", "final"):
        path = point+".sqlite"
        s, r = inspect(first/path), inspect(repeat/path)
        demand(s == r, point)
        digests[point] = [w.c.action["digest"](v) for v in (s, r)]
        copyfile(first/path, out/path)
    trace = (first/"requests.jsonl").read_bytes()
    chk.add("T20", trace == (repeat/"requests.jsonl").read_bytes()
            and src == read(repeat/"summary.json") and all(a == b for a, b in digests.values()),
            logical_sha256=digests, final=src["final"], attempt_count=len(trace.splitlines()),
            events=len(s["history"]), schema_tables=len(s))
    copyfile(first/"requests.jsonl", out/"requests.jsonl")
    timeline([json.loads(row) for row in trace.splitlines()], out/"timeline.csv")
    save(out/"races.json", races(root, chk.add))
    save(out/"failures-injected.json", faults(root, chk.add, src["crashes"]))
    save(out/"contract-subsets.json", w.c.mapping())
    save(out/"wardrobe.json", chk.results)
    print("verified", len(chk.results), "wardrobe conditions", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--scenario":
        scenario(Path(sys.argv[2]))
    else:
        run(Path(sys.argv[1]), Path(sys.argv[2]))
