"""Shoulder girdle distribution on the two sets of pectoral bands.
Run once on the P2.18 adult master. Keep tendon endpoints and shapes fixed."""
import sys,bpy
from pathlib import Path
out=Path(sys.argv[-1]).resolve()
assert not out.exists()
for s in 'MF':
 o=bpy.data.objects['Muscle'+s]
 for i,side in enumerate(['L','R']):
  groups=[o.vertex_groups[n] for n in ['Ribs','Clavicle'+side,'Arm'+side]]
  for band in [4+i*12,27+i*22,29+i*22,31+i*22]:
   for ring,weights in zip([4,5],([(0.77,.13,.10),(.32,.11,.57)] if s=='M' else [(.26,.68,.06),(.08,.64,.28)])):
    points=list(range(70*band+10*ring,70*band+10*ring+10))
    for g,w in zip(groups,weights):
     g.remove(points)
     g.add(points,w,'REPLACE')
 o['Transmission']='Ribs / Clavicle / Arm'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
