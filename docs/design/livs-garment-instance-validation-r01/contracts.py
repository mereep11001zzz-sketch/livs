"""Read-only bridge to the pinned, synthetic design fixtures. No fixture main() runs."""
import ast
import copy
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parent
INPUTS = {}
for line in (HERE / "sources.sha256").read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    src = DESIGN / name
    if hashlib.sha256(src.read_bytes()).hexdigest() != expected:
        raise ValueError(f"input changed: {name}")
    INPUTS[name] = src
LEDGER_SQL = INPUTS["human-liv-social-ledger-r01/schema.sql"].read_text()


def definitions(source, names):
    # The upstream scripts create output folders or write their own test files at
    # import time. Compile only specified top-level, digest-pinned definitions.
    path = INPUTS[f"human-liv-{source}.py"]
    tree = ast.parse(path.read_text(), filename=str(path))
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    if sorted(n.name for n in tree.body) != sorted(names):
        raise ValueError(source)
    ns = dict(json=json, copy=copy, hashlib=hashlib)
    exec(compile(tree, str(path), "exec"), ns)
    return ns


ledger = definitions("social-ledger-r01/fixture", ("invariant", "visible_accounts"))
market = definitions("market-currency-r01/fixture", ("electronic", "buy_y"))
business = definitions("business-contract-r01/fixture", ("money",))
action = definitions("action-contract-r01/action-fixture",
                     ("step", "req", "allowed", "capacity", "digest"))

# Each reference is a subset of a design record, not a completion flag.
PROJECTION = {
    "market-currency-r01/market-contract": {
        "MK02": "item + version", "MK04": "stock + hold", "MK09": "sale + event",
        "MK10": "account", "MK18": "history", "MK20": "world + backup"},
    "business-contract-r01/business-contract": {
        "BC08": "job", "BC10": "version", "BC11": "fabric + cut",
        "BC14": "event + posting", "BC15": "sale"},
    "action-contract-r01/production-fields": {
        "Individual": "person", "Intent": "history.request", "Affordance": "design + item",
        "Action": "job + hold", "Constraint": "job + hold", "Outcome": "history.result",
        "Time": "world", "Save": "backup"}
}


def mapping():
    rows = []
    for family, keys in PROJECTION.items():
        with INPUTS[f"human-liv-{family}.csv"].open(encoding="utf-8-sig") as f:
            _, *records = csv.reader(f)
        index = {row[0]: row for row in records}
        for key, here in keys.items():
            rows.append(dict(record=key, source=family, input=index[key], subset=here))
    return rows


def quote_payment(actor, instrument, store, payer, payee, amount, eid):
    # Compare the pre-commit balances under both original integer-transfer rules.
    s = {"balances": {"buyer": {"Y": payer}, "seller": {"Y": payee}}, "seen": {}}
    q, status = market["electronic"](s, instrument, actor, store["accepts"],
                                     store["online"], amount, eid)
    if status != "applied":
        return status, None
    t = {"cash": {"payer": payer, "payee": payee}}
    business["money"](t, "payer", "payee", amount)
    pair = q["balances"]["buyer"]["Y"], q["balances"]["seller"]["Y"]
    if pair != (t["cash"]["payer"], t["cash"]["payee"]):
        raise RuntimeError("market and business disagree")
    return status, pair


def advance(world, minutes):
    # The original action fixture owns the single clock. Garment resource
    # locks and physical work take place in SQL, outside its toy carry queue.
    s = dict(participants=world["participants"], world_min=world["tick"],
             motion_s=world["motion_s"], actions={})
    for _ in range(minutes):
        action["step"](s)
    return s["world_min"], s["motion_s"]
