"""Fail-closed checks for the preregistered design experiment."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def table(name):
    with (HERE/name).open(encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


CASES = table("cases.csv")
SCOPE = table("scope.csv")


def save(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False)+"\n")


def read(path):
    return json.loads(Path(path).read_text())


def demand(value, message):
    if not value:
        raise AssertionError(message)


class Checks:
    def __init__(self):
        self.results = {}

    def add(self, key, condition, **evidence):
        demand(SCOPE[key]["scope"] != "hold" and key not in self.results, key)
        demand(evidence and condition, (key, evidence))
        self.results[key] = evidence
        print(key, "observed", flush=True)


def summarize(root):
    found = {}
    for name in ("wardrobe", "patterns", "blender"):
        file = root / (name+".json")
        if file.exists():
            for key, detail in read(file).items():
                demand(key not in found and detail, key)
                found[key] = detail
    expected = {k for k, v in SCOPE.items() if v["scope"] != "hold"}
    demand(not set(found)-expected, "out-of-scope result")
    with (root/"results.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("id", "scope", "result", "criterion"))
        for k, v in SCOPE.items():
            status = "observed" if k in found else "held" if k not in expected else "missing"
            w.writerow([k, v["scope"], status, v["criterion_override"] or CASES[k]["criterion"]])
    print(f"{len(found)}/{len(expected)} in scope, {len(SCOPE)-len(expected)} held")
    return set(found) == expected
