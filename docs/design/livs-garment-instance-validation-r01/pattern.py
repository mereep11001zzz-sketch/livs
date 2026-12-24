"""Rectangular teaching pattern, exact integer mm. X right, +Y back, +Z up."""
from collections import defaultdict
from dataclasses import dataclass
from math import dist

BASE = dict(width=480, depth=80, neck=160, hem=640, arm=200,
            left=260, right=260, cloth="C1", mark="bar")
ALLOWANCE = 10
# Artificial dry samples. Unknown stretch, friction, shear and flexion stay unknown.
SWATCH = {
    "C1": dict(gsm=230, mm=0.84, roughness=0.81, warp="v", weft="u",
               body="176670", rib="123949", trim="EDA65C", print="F1E7C6"),
    "L2": dict(gsm=160, mm=0.52, roughness=0.69, warp="v", weft="u",
               body="B6553E", rib="632F3A", trim="E7B27C", print="F4E5CC")
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def offset(p, a, b):
    return tuple(x+y+z for x, y, z in zip(p, a, b))


def span(v):
    return sum(abs(x) for x in v)


def drag(base, anchor, delta):
    # A selected 3D boundary and a world-space displacement, not a UI.
    d = dict(base)
    axis, sign = {"left": (0, -1), "right": (0, 1), "hem": (2, -1),
                  "neck": (0, 2)}[anchor]
    require(len(delta) == 3 and all(type(x) is int for x in delta), "bad-vector")
    require(all(x == 0 for i, x in enumerate(delta) if i != axis), "off-axis")
    d[anchor] += sign * delta[axis]
    return d


@dataclass(frozen=True)
class Panel:
    p: tuple
    u: tuple
    v: tuple
    reverse: bool

    def rim(self):
        q = offset(self.p, self.u, self.v)
        a = self.p, offset(self.p, self.u, (0, 0, 0)), q, offset(self.p, self.v, (0, 0, 0))
        return a[::-1] if self.reverse else a

    def cut(self):
        return span(self.u) + 2*ALLOWANCE, span(self.v) + 2*ALLOWANCE

    def area(self):
        a, b = self.cut()
        return a*b


def panels(d):
    require(set(d) == set(BASE) and d["cloth"] in SWATCH and d["mark"] in ("bar", "dot"),
            "bad-spec")
    for key in ("width", "depth", "neck", "hem", "arm", "left", "right"):
        unit = 40 if key in ("width", "depth", "neck") else 20
        require(type(d[key]) is int and 0 < d[key] <= 1200 and d[key] % unit == 0, "grid")
    w, b, n = d["width"]//2, d["depth"]//2, d["neck"]//2
    h, a = d["hem"], d["arm"]
    require(40 <= n <= w-40 and 80 <= a <= h-80, "opening")
    require(d["left"] >= 60 and d["right"] >= 60, "short-sleeve")
    p = {}
    for side, y in [("front", -b), ("back", b)]:
        p[side] = Panel((-w, y, -h), (2*w, 0, 0), (0, 0, h), y > 0)
    for name, sign in [("L", -1), ("R", 1)]:
        s = d["left" if sign == -1 else "right"]
        x = -w-s if sign < 0 else w
        p[name+"-side"] = Panel((sign*w, -b, -h), (0, 2*b, 0), (0, 0, h-a), sign < 0)
        p[name+"-shoulder"] = Panel((-w if sign < 0 else n, -b, 0),
                                    (w-n, 0, 0), (0, 2*b, 0), False)
        for side, y in [("front", -b), ("back", b)]:
            p[name+"-"+side] = Panel((x, y, -a), (s, 0, 0), (0, 0, a), y > 0)
        for side, z in [("top", 0), ("under", -a)]:
            p[name+"-"+side] = Panel((x, -b, z), (s, 0, 0), (0, 2*b, 0), z < 0)
    return p


def net(d):
    """Split panel borders at T junctions. Every segment has a stable local ID."""
    p = panels(d)
    corners = {v for patch in p.values() for v in patch.rim()}
    edges, buckets = {}, defaultdict(list)
    for name, patch in p.items():
        rim = patch.rim()
        number = 0
        for a, b in zip(rim, rim[1:]+rim[:1]):
            on_edge = [v for v in corners if all(min(x, y) <= z <= max(x, y)
                                                  for x, y, z in zip(a, b, v))]
            on_edge.sort(key=lambda v: dist(a, v))
            for start, end in zip(on_edge, on_edge[1:]):
                key = f"{name}.{number}"
                number += 1
                edges[key] = (start, end)
                buckets[tuple(sorted((start, end)))].append(key)
    seams = []
    holes = defaultdict(list)
    for ends, names in buckets.items():
        if len(names) == 2:
            seams.append(names)
        else:
            require(len(names) == 1, "nonmanifold")
            if all(v[2] == -d["hem"] for v in ends):
                hole = "hem"
            elif all(v[2] == 0 and abs(v[0]) <= d["neck"]//2 for v in ends):
                hole = "neck"
            elif all(v[0] == -d["width"]//2-d["left"] for v in ends):
                hole = "left"
            elif all(v[0] == d["width"]//2+d["right"] for v in ends):
                hole = "right"
            else:
                raise ValueError("gap")
            holes[hole].append(names[0])
    return dict(edges=edges, seams=seams, openings=dict(holes))


def check_net(n):
    edges, graph, used = n["edges"], defaultdict(set), set()
    for k, j in n["seams"]:
        require(k != j and not {k, j} & used, "duplicate")
        used.update((k, j))
        a, b = edges[k], edges[j]
        require(dist(*a) == dist(*b), "length")
        require(a != b, "orientation")
        require(a == b[::-1], "position")
        i, l = k.split(".")[0], j.split(".")[0]
        graph[i].add(l)
        graph[l].add(i)
    require(set(n["openings"]) == {"hem", "neck", "left", "right"}, "opening")
    for loop in n["openings"].values():
        require(len(loop) == 4 and len(set(loop)) == 4 and not set(loop) & used, "opening")
        used.update(loop)
        nxt = dict(edges[k] for k in loop)
        q = start = next(iter(nxt))
        for _ in loop:
            require(q in nxt, "open-loop")
            q = nxt.pop(q)
        require(q == start and not nxt, "open-loop")
    require(used == set(edges) and len(n["seams"]) == 24, "missing")
    hit, todo = set(), ["front"]
    while todo:
        key = todo.pop()
        hit.add(key)
        todo.extend(graph[key]-hit)
    require(len(hit) == len(graph) == 14, "disconnected")
    return dict(parts=len(hit), seams=len(n["seams"]), openings=len(n["openings"]), connected=1)


def area(d):
    return sum(x.area() for x in panels(d).values())


def mass_mg(d):
    # Dry cut mass in mg, including seam allowance, rounded only once.
    return (area(d) * SWATCH[d["cloth"]]["gsm"] + 500)//1000


def cutting(before, after):
    """Positive used/recovered in mm². Same grain, no rotation of stock."""
    old = panels(before) if before else {}
    if before:
        require(before["cloth"] == after["cloth"], "lot-change")
    moves = []
    for name, patch in panels(after).items():
        prior = old.get(name)
        if prior and prior.cut() == patch.cut():
            continue
        if prior and all(b <= a for a, b in zip(prior.cut(), patch.cut())):
            used, recovered = 0, prior.area()-patch.area()
        else:
            used, recovered = patch.area(), prior.area() if prior else 0
        moves.append((name, used, recovered))
    return moves


OUTER = {**BASE, "width": 560, "depth": 120, "neck": 200, "hem": 740,
         "arm": 260, "left": 300, "right": 300, "cloth": "L2"}


def bounds(patch, dy=0, dz=0):
    return [(min(axis) + shift, max(axis) + shift)
            for axis, shift in zip(zip(*patch.rim()), (0, dy, dz))]


def rectangle_distance(a, b):
    return sum(max(0, lo1-hi2, lo2-hi1)**2
               for (lo1, hi1), (lo2, hi2) in zip(a, b))**0.5


def layering(inner, outer, dy=0, dz=20):
    """Clearance of a rectangular two-layer shell in the specified static pose."""
    ii, oo = panels(inner), panels(outer)
    gaps = [(rectangle_distance(bounds(i), bounds(o, dy, dz)), a, b)
            for a, i in ii.items() for b, o in oo.items()]
    shortest, a, b = min(gaps)
    cost = (SWATCH[inner["cloth"]]["mm"] + SWATCH[outer["cloth"]]["mm"])/2
    # Edge distance alone cannot tell whether the order is inverted.
    half = (outer["width"]-inner["width"])/2
    # Cuffs and hems are open. The distance by which one opening extends
    # beyond another is not a thickness clearance or a collision surface.
    overhang = {k: half+outer[k]-inner[k] for k in ("left", "right")}
    overhang["hem"] = outer["hem"]-inner["hem"]-dz
    nesting = min(half, (outer["depth"]-inner["depth"])/2-abs(dy), dz,
                  outer["arm"]-inner["arm"]-dz)
    gap = round(shortest-cost, 6)
    return dict(pairs=len(gaps), near=[a, b], gap_mm=gap,
                containment_mm=round(nesting-cost, 6), overhang_mm=overhang,
                fits=min(nesting, shortest) >= cost)


def block(d, y=0):
    """Side and front gaps on a single cross-section, independent of a body."""
    require(d["arm"] < 320 < d["hem"], "gauge-plane")
    g = min((d["width"]-400)/2, (d["depth"]-70)/2-abs(y)) - SWATCH[d["cloth"]]["mm"]/2
    return dict(offset_mm=y, gap_mm=round(g, 6),
                result="clear" if g > 0.05 else "collision" if g < -0.05 else "touch")


def aperture(d, width):
    # Fixed rigid gauge moving along Z. Contact with any rim invalidates free passage.
    gap = min(d["neck"]-width, d["depth"]-66)/2-SWATCH[d["cloth"]]["mm"]/2
    return dict(width_mm=width, gap_mm=round(gap, 6), passes=gap > 0)
