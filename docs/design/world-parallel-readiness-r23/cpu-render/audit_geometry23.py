#!/usr/bin/env python3
"""Independent actual state64 geometry/route readback, no anatomy/authority inference."""
from pathlib import Path
import csv,json,math,hashlib,sys
E3= ['tick','com_y','theta','vy','omega','avg_L','avg_R','avg_bench0','avg_bench1','last_L','last_R','last_bench0','last_bench1','frac_L','frac_R','energy']+[f'{a}_{k}'for a in ('L','R')for k in ('feet_x','feet_z','hand_x','hand_y','hand_z','body_block','hand_block','hdist','reach')]+['com_x','bench_y','mat_L','mat_R','contact_L','contact_R']
D=['physical_tick','z_m','theta_rad','vz_m_s','omega_rad_s','avg_left_N','avg_right_N','avg_bench0_N','avg_bench1_N','last_left_N','last_right_N','last_bench0_N','last_bench1_N','fraction_left','fraction_right','energy_J','left_feet_x','left_feet_z','left_hand_x','left_hand_y','left_hand_z','left_body_block','left_hand_block','left_contact_distance','left_reach','right_feet_x','right_feet_z','right_hand_x','right_hand_y','right_hand_z','right_body_block','right_hand_block','right_contact_distance','right_reach','com_x','bench_height','material_x_left','material_x_right','left_contact_geometry','right_contact_geometry']
ex=["length","half_width","weight","L_body_q","L_body_v","L_leg_N","L_bumper_N","L_hand_down_N","L_pitch","L_pitchrate","L_ground_torque_Nm","L_hand_moment_Nm","L_shoulder_z","R_body_q","R_body_v","R_leg_N","R_bumper_N","R_hand_down_N","R_pitch","R_pitchrate","R_ground_torque_Nm","R_hand_moment_Nm","R_shoulder_z","body_ready"]
def table(path):
 with path.open() as f:
  first=f.readline();f.seek(0);return list(csv.DictReader(f,delimiter='\t' if '\t' in first else ','))
def state(row):
 def get(i):
  for k in (f'state{i}',f'state_{i}',f's{i}',f'p{i}')+((D[i],E3[i])if i<40 else (ex[i-40],)):
   if k in row:return float(row[k])
  raise KeyError(i)
 return [get(i) for i in range(64)]
def caps(row):
 def get(names):
  for k in names:
   if k in row:return float(row[k])
  raise KeyError(names)
 return [get(('cap_left_N','left_cap_N','cmd5','c5','command5','L_cap')),get(('cap_right_N','right_cap_N','cmd11','c11','command11','R_cap'))]
def inside(p,r,rad):return r[0]-rad<=p[0]<=r[2]+rad and r[1]-rad<=p[1]<=r[3]+rad
def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def seg_hit(a,b,r,rad):
 x0,z0,x1,z1=r[0]-rad,r[1]-rad,r[2]+rad,r[3]+rad
 if inside(a,r,rad) or inside(b,r,rad):return True
 e=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
 for c,d in zip(e,e[1:]+e[:1]):
  if min(a[0],b[0])>max(c[0],d[0]) or min(c[0],d[0])>max(a[0],b[0]) or min(a[1],b[1])>max(c[1],d[1]) or min(c[1],d[1])>max(a[1],b[1]):continue
  if orient(a,b,c)*orient(a,b,d)<=0 and orient(c,d,a)*orient(c,d,b)<=0:return True
 return False
def relative_gap(a,b):
 d=(b[0]-a[0],b[1]-a[1]);den=d[0]**2+d[1]**2;t=max(0,min(1,-(a[0]*d[0]+a[1]*d[1])/den))if den else 0
 return math.hypot(a[0]+t*d[0],a[1]+t*d[1])
def one(path,rects):
 rows=table(path);prev=None;origin=None;err=[];moved=[0,0];bblocked=[0,0];hblocked=[0,0];contacts=[0,0];force=[0,0];max_reach=0;max_foot_step=0;max_hand_step=0;min_pair=1e9;body_swept=0;hand_swept=0
 n=0
 for row in rows:
  a=state(row);cs=caps(row);t=int(a[0]);assert all(map(math.isfinite,a)) and t==a[0]
  if 'world_q'in row:
   q=int(row['world_q']);origin=q-24*t if origin is None else origin
   if q!=origin+24*t:err.append([t,'clock'])
  if prev is not None and t!=prev[0]+1:err.append([t,'tick'])
  for i,j in enumerate((16,25)):
   x=a[36+i];point=(a[34]+(x-a[34])*math.cos(a[2]),a[1]+(x-a[34])*math.sin(a[2]))
   k=43+i*10;f=(a[j],a[j+1]);h=(a[j+2],a[j+3],a[j+4]);hd=math.hypot(point[0]-h[0],h[2]);reach=math.sqrt((h[0]-f[0])**2+(h[1]-1.05-a[k])**2+(h[2]-a[k+9])**2)
   if abs(hd-a[j+7])>1e-8 or abs(reach-a[j+8])>1e-8 or abs(a[k+9]-(f[1]+1.05*math.sin(a[k+5])))>1e-8:err.append([t,i,'distance'])
   g=hd<=.0200000001 and point[1]-.015<=h[1]<=point[1]+.025 and reach<=.60+1e-10 and not any(inside((h[0],h[2]),r,.035)for r in rects)
   if g!=bool(a[38+i]):err.append([t,i,'contact geometry'])
   if abs(a[5+i]-a[k+4])>1e-8 or min(a[k+2],a[k+3],a[k+4])<0:err.append([t,i,"load transfer"])
   if not 0<=a[9+i]<=cs[i]+1e-7 or (a[9+i]>1e-6 and not g):err.append([t,i,'last support reaction'])
   if any(inside(f,r,.15)for r in rects) or inside(f,(0,-a[41],a[40],a[41]),.15):err.append([t,i,'body obstacle'])
   if any(inside((h[0],h[2]),r,.035)for r in rects):err.append([t,i,'hand obstacle'])
   bblocked[i]+=bool(a[j+5]);hblocked[i]+=bool(a[j+6]);contacts[i]+=g;force[i]+=a[9+i]>0;max_reach=max(max_reach,reach)
   if prev is not None:
    fp=(prev[j],prev[j+1]);hp=(prev[j+2],prev[j+3],prev[j+4]);step=math.dist(fp,f);hs=math.dist(hp,h);max_foot_step=max(max_foot_step,step);max_hand_step=max(max_hand_step,hs);moved[i]+=step>1e-9
    if step>1/60+1e-8:err.append([t,i,'step speed'])
    body_swept+=any(seg_hit(fp,f,r,.15)for r in rects+[(0,-a[41],a[40],a[41])])
    hand_swept+=any(seg_hit((hp[0],hp[2]),(h[0],h[2]),r,.035)for r in rects)
  if prev is not None:
   p0=(prev[16]-prev[25],prev[17]-prev[26]);p1=(a[16]-a[25],a[17]-a[26]);min_pair=min(min_pair,relative_gap(p0,p1))
  n+=1;prev=a
 return {'states':n,'errors':err,'body_chord_obstacle_hits':body_swept,'hand_chord_obstacle_hits':hand_swept,'moving_ticks':moved,'body_blocked_ticks':bblocked,'hand_blocked_ticks':hblocked,'contact_geometry_ticks':contacts,'positive_last_force_ticks':force,'max_reach_m':max_reach,'max_foot_step_m':max_foot_step,'max_hand_step_m':max_hand_step,'min_pair_chord_gap_m':min_pair,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'scope':'committed state and chord diagnostics, not substep solver proof or authority'}
if __name__=='__main__':
 p=Path(sys.argv[1]);out=Path(sys.argv[2]);rects=[]
 if len(sys.argv)>=4 and sys.argv[3]!='-':
  for line in Path(sys.argv[3]).read_text().splitlines():
   x=line.split()
   if not x or x[0].startswith('#') or x[0] in ('F','P'):continue
   rects.append(tuple(float(v)/1000 for v in x[1:]) if x[0]=='R' else tuple(map(float,x)))
 a=one(p,rects);out.write_text(json.dumps(a,indent=2)+'\n');print(p.name,a['states'],len(a['errors']),a['body_chord_obstacle_hits'],a['hand_chord_obstacle_hits']);assert not a['errors'] and not a['body_chord_obstacle_hits'] and not a['hand_chord_obstacle_hits']
