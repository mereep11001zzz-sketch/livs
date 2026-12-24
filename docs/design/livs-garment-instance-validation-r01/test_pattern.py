"""Cutting, independent edit controls, shell and local gauge tests from the DB."""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import json
import sys

import pattern as p
import wardrobe as w
from measure import Checks, demand, save


def original_files(db):
    c = w.open_db(db, readonly=True)
    try:
        w.verify(c)
        return [dict(item=r["item"], edition=r["edition"], design=r["design"], owner=r["owner"],
                     maker=r["maker"], source=r["command"], prior=r["prior"], spec=json.loads(r["spec"]),
                     mass_mg=r["mass_mg"], area_mm2=r["area_mm2"])
                for r in c.execute("""SELECT v.*,i.owner,d.prior,d.spec,d.mass_mg,d.area_mm2
                 FROM version v JOIN design d ON d.id=v.design JOIN item i ON i.id=v.item
                 ORDER BY v.item,v.edition""")]
    finally:
        c.close()


def probe(run):
    c = Checks()
    history = original_files(run/"final.sqlite")
    demand(len(history) == 7, "untracked editions")
    designs = [v["spec"] for v in history if v["item"] == "G01"]
    sample = {}
    evidence = {}
    for r in history:
        d = r["spec"]
        net = p.net(d)
        key = r["item"]+"-"+str(r["edition"])
        evidence[key] = p.check_net(net)
        demand(r["area_mm2"] == p.area(d) and r["mass_mg"] == p.mass_mg(d), key)
        sheet = {k: dict(**asdict(a), cut_mm=a.cut(), cut_mm2=a.area())
                 for k, a in p.panels(d).items()}
        sample[key] = dict(**r, panels=sheet, net=net, allowance_mm=p.ALLOWANCE,
                           textile=p.SWATCH[d["cloth"]], fasteners=None, units="mm")
    save(run/"pattern-book.json", sample)
    c.add("P01", all(v == dict(parts=14, seams=24, openings=4, connected=1)
                     for v in evidence.values()), by_edition=evidence)
    edits = []
    for d1, d2, targets in zip(designs, designs[1:], (
            ["L-front", "L-back", "L-top", "L-under"], ["front", "back", "L-side", "R-side"],
            ["R-front", "R-back", "R-top", "R-under"])):
        before, after = p.panels(d1), p.panels(d2)
        changed = sorted(k for k in before if before[k] != after[k])
        demand(changed == sorted(targets), (changed, targets))
        edits.append(dict(changed=changed, unchanged=sorted(set(before)-set(changed)),
                          delta_mm2=p.area(d2)-p.area(d1)))
    sizes = [p.area(d) for d in designs]
    c.add("P02", sizes == [1146400, 1069600, 949600, 1000800]
          and [v["left"] for v in designs] == [260, 140, 140, 140]
          and [v["right"] for v in designs] == [260, 260, 260, 340]
          and [v["hem"] for v in designs] == [640, 640, 540, 540],
          independent_changes=edits, areas_mm2=sizes)
    refusals = {}
    base = designs[0]
    for error in ("missing", "duplicate", "orientation", "length", "opening"):
        n = deepcopy(p.net(base))
        i, j = n["seams"][0]
        try:
            if error == "missing":
                n["seams"].pop()
            elif error == "duplicate":
                n["seams"].append(n["seams"][0])
            elif error == "orientation":
                n["edges"][j] = n["edges"][j][::-1]
            elif error == "length":
                a, b = n["edges"][j]
                n["edges"][j] = tuple(x + (1 if x != y else 0) for x, y in zip(a, b)), b
            else:
                n = p.net(dict(base, neck=480))
            p.check_net(n)
        except ValueError as e:
            refusals[error] = str(e)
    c.add("P03", len(refusals) == 5 and all(k == v for k, v in refusals.items()),
          single_fault_controls=refusals, seam=[i, j])
    # The mark is a visual tag only. This fixture does not model added ink mass.
    alt, mark = dict(base, cloth="L2"), dict(base, mark="dot")
    masses = [p.mass_mg(x) for x in (base, alt, mark)]
    c.add("P04", p.net(base) == p.net(alt) == p.net(mark)
          and p.area(base) == p.area(alt) == p.area(mark)
          and p.SWATCH[base["cloth"]] == p.SWATCH[mark["cloth"]]
          and masses == [263672, 183424, 263672],
          area_mm2=p.area(base), order=["original", "fabric", "print"], mass_mg=masses,
          thickness_mm=[p.SWATCH[s["cloth"]]["mm"] for s in (base, alt, mark)])
    other = sample["G03-1"]["spec"]
    clear, intersect, wrong = (p.layering(base, other), p.layering(base, other, dy=20),
                               p.layering(other, base))
    c.add("H02", clear["pairs"] == 196 and clear["fits"] and clear["gap_mm"] == 19.32
          and intersect["gap_mm"] == -0.68 and not intersect["fits"] and not wrong["fits"],
          nested=clear, shifted=intersect, reversed=wrong)
    gauge = [p.block(base, y) for y in (0, -4.58, -6)]
    opening = [p.aperture(base, u) for u in (140, 164)]
    c.add("H03", [g["result"] for g in gauge] == ["clear", "touch", "collision"]
          and [g["gap_mm"] for g in gauge] == [4.58, 0, -1.42]
          and [a["passes"] for a in opening] == [True, False], gauge=gauge, collar=opening)
    save(run/"patterns.json", c.results)


if __name__ == "__main__":
    probe(Path(sys.argv[1]))
