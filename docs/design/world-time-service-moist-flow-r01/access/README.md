# WORLD126 shared terminal geometry candidate

**Conditional only: not an adopted route, constructed station, certified accessibility, or proven lift operation.** Input W125 original and conflict-pruned networks, original terrain W123, facility polygons W125, and 33 Hstrict shared-node station collisions in W125 root audit. Native ground is synthetic 100m-grid interpolation within the original native anchor cell, NOT surveyed terrain. Existing facilities, grid nodes, demand cohorts and facility destinations are fixed. No macro, ALT or TRANSIT shortcut.

## Geometry and alternatives
Each lift keeps its original ID but uses separated dock nodes. Flat 2.4×2.4m central shared passage and 1.8m-wide radial pedestrian arms connect to 3.2×3m dock bays. Docks are 5.8 or 6.8m inward along original alignments, at original terminal elevation. The W125 cabin envelope remains 2.2×1.6m, nominal 1.0m door. 2×1.5m queue pockets beside arms hold provisional 2 standing-equivalent slots (one mobility aid may occupy both); shared central passage is transit-only, no overflow. Nominal 360 person/h shared passage is a simulation hypothesis, not measured rate. Queue admission must be reserved before transfer; no unlimited wait in central passage. A 25s dwell and nominal eight mixed-person cabin are W125 assumptions; 2 queued slots do not prove 8 can board simultaneously, nor wheelchair turning/fit. Cabin stop, door orientation, leveling and transition curvature need actual 3D mechanism model.

Track slope recalculated over shortened alignment, 5–45%. Track and normal connectors sampled at ≤0.75m longitudinal interval including width (flat terminal polygons on 9×9 grids); separate stair planes rebuilt using W124 tread/riser/landing generator on either side offset 3.5m and explicit side connector 3.5m at each dock. Egress routes are not normal public access, no nonambulatory rescue, side door, protected stair, support, foundation or safe evacuation established. Track/stair strips, dock/queue/arm rectangles and W125 facility polygons conservatively checked by SAT. Nonoverlap among station subparts and accepted inter-device track/egress corridor strips checked; shared circulation at same original node intentional. Plain original road grid lanes remain abstract; lane-level conflict not established.

Original formation bound 1.5m (egress 2m) fails all proposed separated dock lift geometries. A distinct 3m terrace sensitivity (egress 3.5m) permits geometry, necessitating additional civil/retaining structure evidence; NOT an engineering acceptance increase. station-network.json.gz is conflict-pruned 3m branch. Compare unpruned 3m branch, which includes more original options but greedily rejects competing corridors. Selection deterministic, constrained-first and not guaranteed optimal.

| Hstrict | Lift count | Fixed assignment walking reach | Fixed assignment step-free reach |
|---|---:|---:|---:|
| W125 unpruned, no resolved stations |34|7414|7143|
| W125 conflict-pruned, no resolved stations |30|7381|6808|
| W126 pruned, 1.5m bound |0|7150|5805|
| W126 unpruned, 1.5m bound |0|7150|5911|
| W126 pruned, 3m conditional |30|7381|6808|
| W126 unpruned, 3m conditional |30|7381|6484|

K5 pruned 1.5m: 7208 ordinary / 5441 step-free; 3m: 7381 / 5910. Unpruned 3m: 7381 / 5720. Geometry-only, not daily return with queues or facility capacity. All 30 Hstrict lifts in chosen 3m branch preserve original IDs, N18 9/N21 20/N25 1; 36 distinct terminal sites, 60 docks, 22 shared sites and 120 reserved nominal standing-equivalent queue slots. Aggregate hypothetical simultaneous uphill power rises from W125 pruned 229.38kW to 249.16kW (N18 110.67, N21 134.35, N25 4.13). Supply, backup, consumption, safety and operation unverified. 3m unpruned retains 30 lifts at 252.32kW but gives worse fixed reach, so simple lift count does not establish better daily access.

## Reproduction
Run build.py from repository scratch root with exact W124/W125/W123 source paths and recovered W121 terrain arrays; writes pruned-1.5.json, pruned-3.0.json, unpruned-1.5.json, unpruned-3.0.json. Copy pruned-3.0 to station-network.json (exact same bytes). Run audit.py, plot.py. gzip -n four unique networks for storage. Audit independently checks preservation of IDs, graph geometry fixed-assignment reach, queue & connector model and exact polygon tests. Chart illustrates actual synthetic N21 terminal with three candidate docking bays, not architectural rendering. No shared station route declared approved: local terrain survey geometry, actual queue/cabin dynamics, egress/transfer tests and structural/utility/staff validation remain.
