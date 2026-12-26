# WORLD129 — N21 contour routing, step-free candidate (not constructed/certified)

W128 left 37 step-free requests without a path at N21. All W128 objects, station and dock geometry, routes, people, workplaces, schools and duty times remain. No ALT node, shortcut, changed terrain, powered device, or new supply. Source W128 fixed network SHA in audit.json.

Comparison: direct/straight bounded W128 search produced no feasible connection for these 37. W129 takes 20m ground-sampled raster points in [-580,580]m and true local nodes (not ALT), enumerating primitive direction moves up to 3 grid offsets, and connections within 65m to existing nodes. Every segment has <=5% longitudinal grade and 2.4m width, <=3m cut/fill, valid same native cell ownership and land, and screened fixed building, station/pad, track and emergency egress polygons. 17,253 candidate segment screens, 11,535 pass. Search shortest multi-segment corridor between the actual connected component of origins (R1–R4 connected) and each of three missing destinations. No zero-cost components used in replay; length includes every physical turn.

Fine independent strip verification at 0.25m longitudinal spacing, 13 transverse samples, and conservative 10m square waypoint pads (0.5m grid). Adjacent runs may overlap only inside the turn pad; nonadjacent runs and pads cannot overlap each other or fixed structures. At true endpoint only the existing shared central circulation may meet the new corridor. The three shortest candidates:

| route | length m | grade max | fine sample count | max abs formation m | conclusion |
|---|---:|---:|---:|---:|---|
| G_+300_-100→WORK G_+400_-300 |1380.837|2.677%|80,944|1.055|Reject 16 acute adjacent overlaps and 1 nonadjacent pad/strip overlap |
| R4→SCHOOL G_+400_+000|915.928|3.904%|56,349|1.173|Reject 12 adjacent overlaps and 1 pad/fixed overlap |
| R3→SCHOOL |731.947|4.960%|43,084|1.026|Conditional geometry pass; 11 turn pads |

Exact graph verification: recovers 12 of 37 missing step-free requests, 25 remain. Outcome is conditional path existence only; integrated replay tests time, facility waits, actuation. Nominal speed 1m/s, 360 persons/hour provisional, not measured. The R3-school corridor is a single polyline edge in replay, with actual 731.947m length (not endpoint straight-line). 10m pad formation is geometric allowance, not certified transition geometry, gradient/cross-slope, rights, drainage, retaining structures, surface treatment, support, kerbs, mixed mobility or actual capacity. Fixed added geometry screened; baseline roads remain abstract as in W128. Longer path could increase wait/time and is not assumed to improve punctuality. Remaining 25 cannot be declared impossible given finite raster and shortest-path search only. Better turn-aware alternative search or structure design is next. No physical construction.

Reproduce from prior fixed W123–W128 original folders: `OPENBLAS_NUM_THREADS=1 python w129-route/build.py`, `python w129-route/finalize.py`, `python w129-route/verify.py`, `MPLCONFIGDIR=/tmp/mpl129 python w129-route/plot.py`. Gzip decompress route-network.json.gz to route-network.json for replay. PNG shows synthetic terrain and route existence, not real urban rendering.
