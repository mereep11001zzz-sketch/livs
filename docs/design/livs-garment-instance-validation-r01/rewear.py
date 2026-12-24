"""Review an existing altered garment on a disposable backup, with the real CLI."""
from pathlib import Path
import sys

from measure import demand, save, read
import pattern
import wardrobe as w
from test_wardrobe import cli, req, inspect, lookup, view


def run(evidence, scratch, output, prior=False):
    original = evidence/"final.sqlite"
    db = scratch/"aligned.sqlite"
    scratch.mkdir(exist_ok=False)
    state0 = cli(original, "backup", str(db))
    entries = []

    def send(name, op, item="G01", reason=None, **fields):
        before = inspect(db)
        r = req(name, op, item, rev=lookup(before, item)["rev"], **fields)
        result = cli(db, "send", w.wire(r))
        after = inspect(db)
        if reason:
            demand(result == {"ok": False, "reason": reason}, result)
            demand(all(before[k] == after[k] for k in before if k != "history"), "mutation")
        else:
            demand(result["ok"], result)
        entries.append(dict(request=r, result=result,
                            items=[view(after, k) for k in ("G01", "G03", "G04")],
                            logical_sha256=w.c.action["digest"](after)))
        return after

    book = read(evidence/"pattern-book.json")
    inner, outer = [book[k]["spec"] for k in ("G01-4", "G03-1")]
    fit = pattern.layering(inner, outer)
    send("put-on-again", "wear", layer=0)
    pair = send("cover", "wear", "G03", layer=1, reason="layer-collision" if prior else None)
    report = dict(initial_sha256=state0["digest"], fit=fit, entries=entries)
    if prior:
        demand(fit["gap_mm"] == 19.32 and fit["containment_mm"] == -.68 and not fit["fits"], fit)
    else:
        demand(fit["gap_mm"] == 19.32 and fit["overhang_mm"]["right"] == 0 and fit["fits"], fit)
        demand(not pattern.layering(outer, inner)["fits"]
               and not pattern.layering(inner, outer, dy=20)["fits"], "interference")
        copy = scratch/"pair.sqlite"
        report["backup"] = cli(db, "backup", str(copy))
        demand(pair == inspect(copy), "reopen")
        for k, edition, layer, minutes in [("G01", 4, 0, 1468), ("G03", 1, 1, 3), ("G04", 1, None, 0)]:
            v = view(pair, k)
            demand((v["edition"], v["layer"], v["worn_min"]) == (edition, layer, minutes), v)
        send("double-layer", "wear", "G04", layer=0, reason="outer-first")
        send("remove-outer", "doff", "G03")
        send("remove-inner", "doff")
        s = send("try-long", "draft", anchor="left", delta=[-640, 0, 0])
        candidate = pattern.drag(inner, "left", [-640, 0, 0])
        cuts = pattern.cutting(inner, candidate)
        need = sum(row[1] for row in cuts)
        stock = next(row["unused_mm2"] for row in s["fabric"] if row["cloth"] == "C1")
        demand(len(cuts) == 4 and need == 512000 and stock == 368800, (cuts, stock))
        send("too-long", "remake", draft="try-long", reason="fabric")
        report.update(required_mm2=need, available_mm2=stock, pieces=cuts)
    demand(cli(original, "verify")["digest"] == state0["digest"], "original changed")
    save(output, report)
    print("PREVIOUS" if prior else "CURRENT", fit, [x["result"] for x in entries])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), prior="--prior" in sys.argv)
