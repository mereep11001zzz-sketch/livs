"""Refine proximal arm paths at retraction without moving the distal insertion."""
import numpy as np
def add(tag,groups,fields):
 for name,side,kind,start,end in groups:
  if side!='L':continue
  start-=groups[0][3]
  if tag=='M' and name=='BicepsLong':
   for j,d in enumerate([1.15,1.86,.84]):
    fields['reach'][start+16*j:start+16*(j+1),2]+=d
  if tag=='M' and name=='BicepsShort':
   for j,d in enumerate([.36,1.83,1.34,.68,.21],2):
    taper=np.maximum(0.,np.sin(np.arange(16)*np.pi/8))[:,None]
    for field in ('reach','carry'):
     fields[field][start+j*16:start+(j+1)*16]+=d*taper*np.array([.16,.12,-1.])
  if tag=='F' and name=='TricepsLong':
   for j,d in enumerate([0.,3.75,3.,.5]):
    fields['reach'][start+16*j:start+16*(j+1)]+=np.array([-.19,-.05,-1.])*d
 return fields
if __name__=='__main__':
 import bpy,sys,json
 from pathlib import Path
 sys.path.insert(0,str(Path(__file__).resolve().parent))
 from thorax import read,write
 dest=Path(sys.argv[-1]).resolve()
 assert dest.name=='Adults.blend' and not dest.exists()
 for tag in 'MF':
  paths=json.loads(bpy.data.objects['Drive.'+tag]['arm_paths'])['Muscle']
  ob=bpy.data.objects['Muscle'+tag]
  first=paths[0][3]
  deltas=add(tag,paths,{k:np.zeros((len(ob.data.vertices)-first,3)) for k in ('reach','carry')})
  for name,d in deltas.items():
   key=ob.data.shape_keys.key_blocks['Slide'+name.capitalize()]
   v=read(key.data)
   v[first:]+=d
   write(key.data,v)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
