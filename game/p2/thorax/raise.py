"""Cross-check posed surfaces and the pectoral fan using actual Godot final transforms."""
from pathlib import Path
import sys,numpy as np,csv
sys.path.insert(0,str(Path(__file__).parent))
from layers import parts,tree
from sweep import bands
stage,raw,dest=map(Path,sys.argv[-3:])
with dest.open('w',newline='') as f:
 writer=csv.writer(f)
 writer.writerow(['model','lod','profile','step','skin_skin','fan_skin','support_skin','fan_support','bone_fan'])
 for sex in 'MF':
  _,materials=parts(stage/(sex+'.bin'))
  for lod in range(2):
   indices=[lod,2,3,4]
   tri=[materials[i][1] for i in indices]
   tri[2]=tri[2][np.isin(tri[2][:,0]//70,bands)]
   tri[3]=tri[3][tri[3][:,0]>=len(materials[4][0])-964]
   t=tri[0].tolist()
   with (raw/(sex+str(lod)+'.raw')).open('rb') as inp:
    for profile in range(2):
     for step in range(11):
      coords=[np.frombuffer(inp.read(12*len(materials[i][0])),'<f').reshape(-1,3)*1000 for i in indices]
      skin,bone,muscle,pad=[tree(v,q) for v,q in zip(coords,tri)]
      own=sum(1 for a,b in skin.overlap(skin) if a<b and set(t[a]).isdisjoint(t[b]))
      writer.writerow([sex,lod,profile,step,own,len(muscle.overlap(skin)),len(pad.overlap(skin)),len(muscle.overlap(pad)),len(bone.overlap(muscle))])
    assert not inp.read(1)
