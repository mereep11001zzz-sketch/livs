"""Synthetic volume accounting fixture. No anatomical geometry, physiology or game implementation."""
import json
from pathlib import Path
from collections import defaultdict
P=Path(__file__).parent
def box(x0,x1,y0,y1,z0,z1):
 return {(x,y,z) for x in range(x0,x1) for y in range(y0,y1) for z in range(z0,z1)}
def audit(container,regions,voxel_mm=1):
 if voxel_mm<=0: raise ValueError('positive mm required')
 counts=defaultdict(int)
 for r in regions.values():
  for v in r:counts[v]+=1
 total=set(counts)
 return dict(occupied_mm3=len(total)*voxel_mm**3,capacity_mm3=len(container)*voxel_mm**3,overlap_mm3=sum(n>1 for n in counts.values())*voxel_mm**3,outside_mm3=len(total-container)*voxel_mm**3,free_mm3=len(container-total)*voxel_mm**3)
C=box(0,20,0,20,0,20)
solid=box(1,8,1,8,1,8)
stomach_outer=box(11,18,3,10,3,10)
stomach_contents=box(12,17,4,9,4,9)
stomach_wall=stomach_outer-stomach_contents
air={v for v in stomach_contents if v[2]>=7}
liquid=stomach_contents-air
main=dict(solid=solid,wall=stomach_wall,air=air,liquid=liquid)
r=audit(C,main)
bad=audit(C,{**main,'wall_duplicate':stomach_wall})
out=audit(C,{**main,'outside':box(19,21,19,21,19,21)})
# Pure accounting identity for separate blood-inclusive vs blood-only domains.
def total_mass(tissue_kg,blood_kg):
 if min(tissue_kg,blood_kg)<0: raise ValueError('negative masses')
 return tissue_kg+blood_kg
def closed_budget(before,inputs,outputs,after):
 return abs(before+inputs-outputs-after)<1e-9
def ml(vmm3):return vmm3/1000
T={
 'OV01_contained_no_overlap':r['outside_mm3']==0 and r['overlap_mm3']==0,
 'OV02_cavity_free_and_occupied_sum':r['capacity_mm3']==r['occupied_mm3']+r['free_mm3'],
 'OV03_detect_duplicate_wall':bad['overlap_mm3']==len(stomach_wall),
 'OV04_detect_outside_spill':out['outside_mm3']>0,
 'OV05_solid_tissue_wall_lumen_partition':stomach_wall|air|liquid==stomach_outer and not (stomach_wall&stomach_contents) and not (air&liquid),
 'OV06_volume_units':ml(1000)==1 and ml(1000000)==1000,
 'OV07_nonnegative_free_fraction':0<=r['free_mm3']/r['capacity_mm3']<=1,
 'OV08_blood_mass_once':abs(total_mass(10,2)-12)<1e-9,
 'OV09_conservation_synthetic_liquid':closed_budget(50,30,20,60) and not closed_budget(50,30,20,90),
 'OV10_scale_volume_cubic':audit(C,main,2)['occupied_mm3']==r['occupied_mm3']*8,
}
assert all(T.values()),T
(P/'packing-result.json').write_text(json.dumps({'status':'SYNTHETIC_MATH_ONLY','cases':T,'example':r,'overlap_negative':bad,'outside_negative':out,'not_verified':['actual organ shape or location','actual organ volume','human physiology','material/contact simulation','game']},indent=2)+'\n')
print(f'{sum(T.values())}/{len(T)} synthetic tests')
