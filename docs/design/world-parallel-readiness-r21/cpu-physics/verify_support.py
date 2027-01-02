import ctypes as C,pathlib as P, json, math, csv, struct, hashlib, sys
p=P.Path(__file__).resolve().parent
lib=C.CDLL(str(p/'build/liblivs_support.so'))
lib.livs_r21_support_create.restype=C.c_void_p
lib.livs_r21_support_destroy.argtypes=[C.c_void_p]
lib.livs_r21_support_step_n.argtypes=[C.c_void_p]+[C.c_double]*4+[C.c_int]
lib.livs_r21_support_state.argtypes=[C.c_void_p,C.POINTER(C.c_double)]
lib.livs_r21_support_save.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t]
lib.livs_r21_support_save.restype=C.c_size_t
lib.livs_r21_support_load.argtypes=[C.c_void_p,C.c_size_t]
lib.livs_r21_support_load.restype=C.c_void_p
fields=['tick','z_m','theta_rad','vz_mps','omega_radps','left_N','right_N','bench0_N','bench1_N','last_left_N','last_right_N','last_bench0_N','last_bench1_N','left_fraction','right_fraction','mechanical_energy_J']
m=120/9.81
def st(h):
 a=(C.c_double*16)();assert lib.livs_r21_support_state(h,a);return tuple(a)
def save(h):
 n=lib.livs_r21_support_save(h,None,0);assert n==128
 b=C.create_string_buffer(n);assert lib.livs_r21_support_save(h,b,n)==n;return b.raw
def load(b):return lib.livs_r21_support_load(C.create_string_buffer(b),len(b))
def advance(h,args,n):
 assert lib.livs_r21_support_step_n(h,*args,n)
 return st(h)
def oracle(xl,xr):r=120*(.7-xl)/(xr-xl);return 120-r,r
normal=(0.,50.,1.,90.);swapped=(0.,90.,1.,50.);alt=(.5,90.,1.,50.)
profiles={
 'normal': [normal]*600,
 'swapped':[swapped]*600,
 'alternate':[alt]*600,
 'withdraw_left':[normal]*180+[(0.,0.,1.,90.)]*420,
 'withdraw_right':[normal]*180+[(0.,50.,1.,0.)]*420,
 'withdraw_both':[normal]*180+[(0.,0.,1.,0.)]*420,
 'left_only':[(0.,50.,1.,0.)]*600,
 'right_only':[(0.,0.,1.,90.)]*600,
 'staggered':[(0.,50.,1.,0.) if t%2==0 else (0.,0.,1.,90.) for t in range(600)],
 'abrupt_regrasp_negative':[swapped]*60+[alt]*540,
 'late_recovery':[swapped]*180+[alt]*480,
}
tests=[];raw={};summary={}
def test(name,value,detail=None):tests.append({'check':name,'pass':bool(value),'detail':detail})
def stable(row,args):
 xl,cl,xr,cr=args;z,t,v,w,fl,fr,b0,b1=row[1:9]
 torque=math.cos(t)*((xl-.7)*fl+(xr-.7)*fr-.7*b0+.3*b1)
 return abs(t)<.02 and abs(v)<.001 and abs(w)<.005 and abs(fl+fr+b0+b1-120)<.1 and abs(torque)<.1 and fl>0 and fr>0 and b0+b1<.01 and row[13]==row[14]==1
rdir=p/'results';rdir.mkdir(exist_ok=True)
for name,commands in profiles.items():
 for n in (16,32,64,128):
  h=lib.livs_r21_support_create(); prev=st(h);rows=[];cuts={}
  residual=0;bad=0;maxpen=0
  for i,args in enumerate(commands):
   row=advance(h,args,n);rows.append(row)
   residual=max(residual,abs(m*(row[3]-prev[3])*60-(sum(row[5:9])-120)))
   maxpen=max(maxpen,*[max(0,.4-(row[1]+(x-.7)*math.sin(row[2]))) for x in (0,1)])
   if row[5]<-1e-9 or row[5]>args[1]+1e-8 or row[6]<-1e-9 or row[6]>args[3]+1e-8 or min(row[7:9])<0:bad+=1
   if i+1 in (1,60,179,180,181,240,360,599):cuts[i+1]=save(h)
   prev=row
  lib.livs_r21_support_destroy(h)
  raw[name,n]=rows
  test(f'{name}/{n}/linear_impulse',residual<1e-8,residual)
  test(f'{name}/{n}/unilateral_caps',bad==0,bad)
  test(f'{name}/{n}/bench_penetration_diagnostic',maxpen<.04,maxpen)
  s=summary.setdefault(name,{})
  s[str(n)]={'last':dict(zip(fields,rows[-1])),'max_abs_angle':max(abs(row[2]) for row in rows),'max_bench_penetration_m':maxpen,'max_linear_momentum_residual_N':residual,'stable_ticks':sum(stable(row,args) for row,args in zip(rows,commands)),'last_10_stable':all(stable(row,args) for row,args in zip(rows[-10:],commands[-10:]))}
  if n==32:
   with (rdir/(name+'.csv')).open('w') as f:
    writer=csv.writer(f,lineterminator='\n');writer.writerow(['x_left','cap_left_N','x_right','cap_right_N']+fields)
    for args,row in zip(commands,rows):writer.writerow([*args,*row])
   for cut,blob in cuts.items():
    # Verify every saved-state bit through repeated stepping, not only endpoint.
    q=load(blob); assert q
    test(f'{name}/restore/{cut}/state',save(q)==blob)
    count=0
    for i in range(cut,len(commands)):
     rr=advance(q,commands[i],n)
     if struct.pack('16d',*rr)!=struct.pack('16d',*rows[i]):count+=1
    test(f'{name}/restore/{cut}/full_suffix',count==0,len(commands)-cut)
    lib.livs_r21_support_destroy(q)
    (rdir/(name+f'-cut{cut}.bin')).write_bytes(blob)
for name in profiles:
 for n in (16,32,64,128):
  r=raw[name,n][-1]; args=profiles[name][-1]
  if name in ('normal','alternate'):
   a,b=oracle(args[0],args[2]);test(f'{name}/{n}/independent_force_moment',abs(r[5]-a)<.02 and abs(r[6]-b)<.02 and summary[name][str(n)]['last_10_stable'],[a,b,r[5],r[6]])
  elif name=='late_recovery':
   a,b=oracle(args[0],args[2]);test(f'{name}/{n}/same_object_recovery_force_moment',abs(r[5]-a)<.02 and abs(r[6]-b)<.02 and summary[name][str(n)]['last_10_stable'],[a,b,r[5],r[6],r[2]])
  elif name=='swapped':
   test(f'{name}/{n}/reject_equal_total',not summary[name][str(n)]['last_10_stable'] and abs(r[8]-34)<.02,[r[5],r[6],r[8]])
  elif name.startswith('withdraw'):
   test(f'{name}/{n}/withdraw_no_hold',not summary[name][str(n)]['last_10_stable'] and sum(r[7:9])>1,[r[5],r[6],r[7],r[8]])
  else:test(f'{name}/{n}/unqualified',not summary[name][str(n)]['last_10_stable'],[r[1],r[2]])
 # metric: initial 3 seconds max transient difference in z/theta between levels, and final stable error.
 diffs={}
 for n in (16,32,64):
  rows=raw[name,n]; ref=raw[name,128]
  diffs[str(n)]={'max_z_m':max(abs(x[1]-y[1]) for x,y in zip(rows,ref)),'max_theta_rad':max(abs(x[2]-y[2]) for x,y in zip(rows,ref)),'end_z_m':abs(rows[-1][1]-ref[-1][1]),'end_theta_rad':abs(rows[-1][2]-ref[-1][2])}
 summary[name]['vs128']=diffs
 # Fixed diagnostic thresholds: 32 vs128 z<10mm, theta<.03 rad throughout.
 d=diffs['32'];test(f'{name}/32_vs128_transient',d['max_z_m']<.01 and d['max_theta_rad']<.03,d)
h=lib.livs_r21_support_create(); before=save(h)
for args in [(0,-1,1,90),(1,50,0,90),(0,50,1.1,90),(float('nan'),50,1,90)]:
 test(f'invalid_input/{args}',lib.livs_r21_support_step_n(h,*args,32)==0 and save(h)==before)
test('truncated_save_rejected',not load(before[:-1]))
bad=bytearray(before);bad[:8]=struct.pack('d',float('nan'));test('nonfinite_save_rejected',not load(bytes(bad)))
lib.livs_r21_support_destroy(h)
out={'model':'reduced rigid planar compliant unilateral material-point supports; synthetic caps; no anatomy, no actual grip reachability','gravity_N':120,'cases':len(profiles)*4,'total_ticks':4*sum(len(x) for x in profiles.values()),'tests':tests,'pass':sum(t['pass'] for t in tests),'fail':sum(not t['pass'] for t in tests),'profiles':summary,'formal_gap_closure':0,'production':False}
(rdir/'SUPPORT-RESULT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
print(out['pass'],out['fail'])
for t in tests:
 if not t['pass']:print(t)
