---
name: livs-static-asset-mirror-audit-candidate
description: Candidate narrow test workflow for original static Blender triangle assets with intentional hierarchy mirrors and meter/axis metadata, plus static hinge landmarks. Not installed or formally adopted; run independent QA first.
---
# Workflow
1. Establish source geometry, ordered triangle normals, local/global matrices, parent links, unique IDs, unit=m and explicit per-node local mirror intent in Blender before export. Keep native .blend.
2. Export GLB and separate glTF/BIN using Blender 4.3.2, Z-up source to glTF Y-up. Audit in an independent parser.
3. Require all predeclared thresholds in contract.json. Global determinant sign controls front winding (negative CW, positive CCW). Transform normals by inverse transpose and compare to sign-corrected triangle face normal. A negative local determinant without documented intent is FAIL, not an automatic fix. A legal signed transform is OUT_OF_SCOPE in R1, not malformed.
4. Verify IDs and exact component hierarchy, material assignment, local/world triangles and metre coordinates. For FX01 validate horizontal latch vector from hinge (0.95m east vs north), with invariant 1m vertical offset; both assets are static.
5. Run test.py, separate independent holdout and unchanged R1 regression. Preserve invalid fixtures as evidence. Record reasons, not only pass count. No acceptance if any required gate fails.
# Limits
R2 is a separate prototype path for meshes without UV or textures. R1 supports its original UV fixture scope and positive scale only; no merge/general signed UV acceptance yet. No animated articulation, collision, game renderer, skinning, materials with textures, arbitrary third-party format support or Windows evidence. Do not mark as adopted or use beyond tested scope.
