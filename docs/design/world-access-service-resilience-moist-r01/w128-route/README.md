# WORLD128 C — unmet pedestrian access (candidate, not engineering certification)

Input: W127 combined-exact-only, unchanged 7,414 daily requests and 376 assigned workers. The fixed assignments, identities, skills, duty start/end/breaks, origin and destination remain exactly as before. This candidate adds **only two non-powered pedestrian corridors**; all baseline edges, station/docks, lift IDs and opening windows preserved. No added ALT or macro route; no change to supply assumption for these passive paths, and no real roadway lighting verification.

## Exact diagnostic
Reconstructed each cohort's ordinary and stepfree count from W127 demand, actual staff identities and stable sensitivity splitting. Profile-specific Dijkstra reproduces all 108 no-path records.

| hub | ordinary | stepfree | recovered conditional | remains |
|---|---:|---:|---:|---:|
| N18-U04 | 44 | 7 | 51 | 0 |
| N21-U05 | 0 | 37 | 0 | 37 |
| N25-U02 | 0 | 20 | 20 | 0 |

N18 all missing demand targets SCHOOL; its four cardinal incident grid edges are 13.74–22.40% grade, preventing ordinary and stepfree access. A diagonal contour supplies an alternate connection. N21 all missing stepfree demands target SCHOOL, WORK@G_+400_-300, SCHOOL@G_+400_+000. N25 misses all target SHOP. Exact cohort/individual ID, staff flag, profile, origin, destination and recovery flag in diagnosis.json. This is route existence, not actual successful service or completed return.

## Candidate method
Search all pairs of existing local nodes up to 325m planar separation; no ALT* or macro proxies. Screen straight paths (stepfree <=5%; ordinary <=12%) or historical physically sized staircase candidate for steeper ordinary-only links. Use W124 native ownership/catchment/land/600m bounds and synthetic bilinear terrain, maximum 3m formation, width 2.4m sampled at <=0.75m longitudinal step across strip. Use SAT against accepted tracks, nonstation paths, egress strips, shared circulation, docking/queues/transfer arms and positive facility polygons; rare shared endpoint common area uses 2.5m trimmed interior for common circulation only. Ranked by recovery against remaining disconnected components and length, additional multistep graph search uses only individually screened edges. Do not retain candidate where no affected group recovers. Candidate catalogue not exhaustive of curved/switchback, ramps or architecturally redesigned station/route systems. N21's remaining 37 cannot be declared impossible beyond this bounded search.

| edge | length m | longitudinal grade | cut / fill m (fine audit) |
|---|---:|---:|---:|
| N18 SCHOOL → G_+000_+400 |223.635|1.591%|0.326 / 0.704|
| N25 G_-200_-100 → G_-300_+000 |141.439|1.566%|0.158 / 0.090|

Catalogue geometry passes N18 479 / N21 272 / N25 136 (not all demand-improving); rejection categories in diagnosis. Independent 0.25m × 13-width sample grid checks 19,019 points, endpoints match exactly, no ALT nodes, land/formation/grade limits pass. 360 person/hour per new path at nominal 1m/s is a rate assumption, not a validated measured pedestrian capacity. Actual surface, supports, cross-slope, kerbs, building entrances, underground utilities, road intersection and land rights remain unverified. 2.4m corridor width does not certify mixed mobility access.

**Replay**: same schema as W127 station-file input and existing utility file applies to existing powered devices; new edges are passive path class. Reproduce with `OPENBLAS_NUM_THREADS=1 python w128-route/build.py`, then `python w128-route/audit.py`, `python w128-route/plot.py`, `gzip -n -c w128-route/route-network.json > w128-route/route-network.json.gz`. Input folders W123/W124/W125/W126/W127 as fixed previous commits; decompress gzip originals as required. Use gzip -d -c to restore raw route-network.json. Visual is synthetic geographic plot, not final city render.
