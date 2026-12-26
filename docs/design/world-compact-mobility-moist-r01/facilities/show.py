from pathlib import Path
import json,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
P=Path(__file__).resolve().parent; D=json.load(open(P/'facility-candidates.json'))
rows=[r for r in D['facilities'] if 'W125_variant_options' in r and r['pass']]
colors={'work pod':'#80a7d1','support office':'#b7d7e2','stair A':'#e6b266','stair B':'#e6b266','lift/lobby':'#92c4a9','spine':'#e9e9e4'}
def c(q):return colors.get(q['name'],'#c9d0d7')
fig,ax=plt.subplots(2,3,figsize=(16,6),squeeze=False)
for ii,r in enumerate(rows):
 l=r['layout'];L,W=l['length_m'],l['width_m']
 for j,f in enumerate(l['floor_plans']):
  a=ax[ii,j];a.add_patch(Rectangle((-L/2,-W/2),L,W,fc='#9ba5ae',ec='#26323a'))
  for q in f['rooms']:
   x,y,w,d=q['x_m'],q['y_m'],q['w_m'],q['d_m'];a.add_patch(Rectangle((x,y),w,d,fc=c(q),ec='white',lw=.8))
   if q['name']!='spine' and q['name']!='flex/empty support area':
    name={'work pod':'12 desks','support office':'support','accessible WC':'WC-A','general toilets':'WC','meeting/training':'meeting','storage/server':'store','utility/cleaning':'utility','lift/lobby':'lift','stair A':'stair A','stair B':'stair B'}.get(q['name'],q['name'])
    a.text(x+w/2,y+d/2,name,fontsize=5.4,ha='center',va='center',rotation=90 if w<5 else 0)
    a.plot([x+w/2-.45,x+w/2+.45],[y+d,y+d],c='#39755a',lw=1.7)
   if q['name']=='work pod':
    # desk grid dimension check not detailed equipment/clearance; small illustrative marks.
    for rr in range(3):
     for cc in range(4):
      cx=x+1.+cc*1.4;cy=y+1.+rr*1.7
      a.add_patch(Rectangle((cx-.25,cy-.25),.5,.5,fc='#3b638a',ec='none',alpha=.3))
  a.set_title(f'{r["hub_id"]} F{j+1} | {f["desk_slots"]} desks',fontsize=10)
  a.set_xlim(-L/2-1,L/2+1);a.set_ylim(-W/2-1,W/2+1);a.set_aspect('equal');a.set_xlabel('Length (m)',fontsize=8);a.tick_params(labelsize=7)
fig.suptitle('WORLD125 | Compact workplace floor plans',fontsize=15,weight='bold');fig.text(.5,.045,'Aligned independent stair rooms, common lift and 2.0 m corridor. Desk symbols illustrative only; detailed furniture, evacuation and fire tests are not passed.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.085,1,.93]);fig.savefig(P/'LIVS-WORLD125-work-floorplans.png',dpi=180);plt.close(fig)
# Editable OBJ in local world Cartesian meter coords: floors and spatial program prisms,
# deliberately no claimed structure. Each object grouped by floor and room.
def cuboid(x,y,z,w,d,h):
 v=np.array([(x,y,z),(x+w,y,z),(x+w,y+d,z),(x,y+d,z),(x,y,z+h),(x+w,y,z+h),(x+w,y+d,z+h),(x,y+d,z+h)],float)
 return v,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
def transform(v,p):
 th=math.radians(p['rotation_deg']);M=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]]);vv=v.copy();vv[:,:2]=v[:,:2]@M.T+p['center_xy_m'];vv[:,2]+=p['floor_z_m'];return vv
fig=plt.figure(figsize=(14,7))
for idx,r in enumerate(rows,1):
 a=fig.add_subplot(1,2,idx,projection='3d');l=r['layout'];L,W=l['length_m'],l['width_m'];p=r['placement'];of=P/f'{r["hub_id"]}-WORK-program.obj';lines=['# WORLD125 world-axis metric room program volumes, not structural mesh. X east Y north Z vertical.']
 nverts=0
 for f in l['floor_plans']:
  z=f['z_offset_m']
  for k,q in enumerate(f['rooms']):
   v,fs=cuboid(q['x_m'],q['y_m'],z,q['w_m'],q['d_m'],2.9);tv=transform(v,p);lines.append(f'o F{f["floor_index"]+1}_{k}_{q["name"].replace(" ","_").replace("/","_")}')
   lines.extend('v %.6f %.6f %.6f'%tuple(x) for x in tv)
   lines.extend('f '+' '.join(str(nverts+k+1) for k in ff) for ff in fs);nverts+=len(tv)
   # Explode by 2.2m to reveal aligned cores and rooms, display geometry retains exact plan lengths and room widths.
   vv=v.copy();vv[:,2]+=2.2*f['floor_index']; a.add_collection3d(Poly3DCollection([vv[list(ff)] for ff in fs],facecolor=c(q),linewidth=.25,edgecolor='#50606a',alpha=.73))
 of.write_text('\n'.join(lines)+'\n')
 a.set_xlim(-L/2,L/2);a.set_ylim(-W/2,W/2);a.set_zlim(0,l['height_to_roof_m']+4.4);a.set_box_aspect((L,W,l['height_to_roof_m']+4.4));a.view_init(30,-65)
 a.set_title(f'{r["hub_id"]} | {L:.1f} × {W:.1f} m pad\n{l["floors"]} floors, gross {l["gross_area_m2"]:.1f} m²',fontsize=11)
 a.set_xticks([-20,20] if L<60 else [-30,30]);a.set_yticks([]);a.set_zticks([0,5.8,11.6]);a.set_zlabel('display m',fontsize=8)
fig.suptitle('WORLD125 | Exploded metric program massing (display gaps only)',fontsize=15,weight='bold');fig.text(.5,.055,'Blue=work pods; amber=stairs; green=lift core; grey=support. Volumes are schematic room programs; no structural or finished facade model.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.10,1,.9]);fig.savefig(P/'LIVS-WORLD125-work-massing.png',dpi=170);plt.close(fig)
