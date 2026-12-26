set -e
g(){ git -C livs-geo-cache show HEAD:docs/design/$1 > "$2"; }
P=w121-recovered/patch
g world-elevation-r01/elevation-candidate.npz $P/elevation-candidate.npz
g world-minashiro-r01/island-patch.npz $P/island-patch.npz
g world-restored-region-comparison-r01/terrain/terrain-C-patch.npz $P/terrain-C-patch.npz
g world-coastline-repair-r01/global/combined-land-topology.npz $P/combined-land-topology.npz
g world-conservative-dynamics-comparator-r01/ecology/D-from-C-height-patch.npz $P/D-from-C.npz
g world-continuous-terrain-physical-column-r01/terrain/F-from-D-height-patch.npz.part000 $P/F0
g world-continuous-terrain-physical-column-r01/terrain/F-from-D-height-patch.npz.part001 $P/F1
cat $P/F0 $P/F1 > $P/F-from-D.npz
g world-conservative-dynamics-comparator-r01/terrain-k1/K-from-F-height-patch.npz.part000 $P/K1-from-F.npz
g world-conservative-dynamics-comparator-r01/terrain-k2/K2-from-K1-height-patch.npz $P/K2-from-K1.npz
g world-spherical-atmosphere-terrain-r01/terrain/K3-from-K2-height-patch.npz $P/K3-from-K2.npz
g world-road-alignment-axial-physics-r01/terrain-k4/K4-from-K3-height-patch.npz $P/K4-from-K3.npz
g world-road-alignment-axial-physics-r01/terrain-k5/K5-from-K4-height-patch.npz $P/K5-from-K4.npz
g world-hub-altitude-coupled-atmosphere-r01/terrain/Hstrict/height-patch-from-K5.npz $P/Hstrict-from-K5.npz
g world-hub-altitude-coupled-atmosphere-r01/ecology/Hstrict/H-invariant-and-hub-hydrology.json w121-recovered/Hstrict-review.json
g world-conservative-dynamics-comparator-r01/ecology/route.cpp w121-recovered/route.cpp
g world-road-alignment-axial-physics-r01/ecology/recover-routes.py w121-recovered/recover-routes.py
