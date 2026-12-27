---
name: livs-fx01-door-transaction-candidate
description: Narrow FX01 door state and collision test using the W140 event transaction fixture. Use only for candidate qualification, not runtime or arbitrary geometry.
---
# FX01 candidate verification
1. Recover SHA-pinned W140 ledger core and W131 FX01 parts; reject unknown source. Freeze world-plane east/north and export (X,Y,-Z north) convention, hinge, width, thickness, angle interval, actual identity IDs and tolerances.
2. Keep design ID FX01 separate from instance IDs; apply permissions, lock and expected revision to the addressed instance only. Check continuous swept rectangle vs explicit planar circle obstacles, including boundary touch. A blocked request records denial, does not move the instance. Use fixed immutable append/atomic projection from W140, never a snapshot-only overwrite.
3. Predeclare positives, negatives, held-out geometry, state oracle, duplicate/race, real process crash, restart/replay and tamper cases before measuring. Independent polygon-distance oracle certifies clear samples with angular Hausdorff bound; unresolved is not a pass.
4. Compare the read-only marker positions to static asset alias separately; static A/B pose labels are not live state. Preserve raw source and event IDs, result manifest and failure history. Never infer actual swept 3D mesh collision, body interaction, network authority, access authentication or gameplay performance from this fixture.
5. Run independent QA and report failures; no formal production adoption without the project's full acceptance gates.
