#!/usr/bin/env python3
"""Run fixed household rigid-body probes. Deterministic output separated from timings."""
import csv, hashlib, io, json, math, os, pathlib, platform, re, statistics, subprocess, sys
from collections import defaultdict
root=pathlib.Path(__file__).resolve().parent
dest=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'results'
dest.mkdir(parents=True,exist_ok=True)
records=[]; checks=[]; timings=[]
def check(case,name,actual,limit,passed):
    checks.append(dict(case=case,check=name,actual=actual,limit=limit,status='PASS' if passed else 'FAIL'))
def run(case,mode,hz,workers,n,sec,repeat=0):
    args=[mode,str(hz),str(workers),str(n),str(sec)]
    proc=subprocess.run([str(root/'build/probe'),*args],capture_output=True,check=True)
    name=case+f'-{repeat}'
    rows=list(csv.DictReader(io.StringIO(proc.stdout.decode())))
    if repeat==0:
        (dest/(case+'.csv')).write_bytes(proc.stdout)
    elapsed=re.search(rb'elapsed_seconds=([0-9.e+-]+)',proc.stderr)
    chk=re.search(rb'checkpoint_bytes=(\d+)',proc.stderr)
    if elapsed: timings.append(dict(case=case,repeat=repeat,hz=hz,workers=workers,bodies=n,seconds=float(elapsed.group(1)),steps=hz*sec,ms_per_step=1000*float(elapsed.group(1))/(hz*sec)))
    records.append(dict(case=case,repeat=repeat,args=args,sha256=hashlib.sha256(proc.stdout).hexdigest(),checkpoint_bytes=int(chk.group(1)) if chk else None,rows=len(rows)))
    g=defaultdict(list)
    for row in rows:
        g[row['phase']].append({k:v for k,v in row.items() if k!='phase'})
    if mode!='fall':
        check(name,'checkpoint_restore_exact',g['continuous']==g['restored'],True,g['continuous']==g['restored'])
        check(name,'reconstructed_scene_restore_exact',g['continuous']==g['reopened'],True,g['continuous']==g['reopened'])
    return g
errors=[]
for hz in (30,60,120,240):
    name=f'fall-{hz}'
    g=run(name,'fall',hz,0,1,1)
    y=float(g['one_second'][0]['y']);v=float(g['one_second'][0]['vy'])
    error=abs(y-(10-9.81*.5));errors.append(error)
    check(name,'analytic_position_error',error,9.81/(2*hz)+.00005,error<=9.81/(2*hz)+.00005)
    check(name,'analytic_velocity_error',abs(v+9.81),.00005,abs(v+9.81)<=.00005)
check('fall','first_order_convergence_max_ratio',max(b/a for a,b in zip(errors,errors[1:])),.51,max(b/a for a,b in zip(errors,errors[1:]))<=.51)
for hz in (60,120,240):
    name=f'slide-{hz}'
    g=run(name,'slide',hz,0,1,2);r=g['continuous'][0]
    err=abs(float(r['x'])-4/(2*.5*9.81))
    check(name,'analytic_coulomb_stopping_distance_error_m',err,.025,err<=.025)
    check(name,'resting_height_error_m',abs(float(r['y'])-.25),.002,abs(float(r['y'])-.25)<=.002)
    check(name,'rest_velocity_m_per_s',abs(float(r['vx'])),.001,abs(float(r['vx']))<=.001)
g=run('slide-control','slide-free',120,0,1,2);r=g['continuous'][0]
check('slide-control','zero_friction_x_error_m',abs(float(r['x'])-6),.01,abs(float(r['x'])-6)<=.01)
check('slide-control','zero_friction_vx_error_mps',abs(float(r['vx'])-2),.001,abs(float(r['vx'])-2)<=.001)
for workers in (0,2,4):
    name=f'stack-120-{workers}'
    g=run(name,'stack',120,workers,5,2)
    err=max(abs(float(r['y'])-(.25+.5*i)) for i,r in enumerate(g['continuous']))
    check(name,'max_stack_height_error_m',err,.005,err<=.005)
    err=max(math.hypot(float(r['x']),float(r['z'])) for r in g['continuous'])
    check(name,'max_lateral_displacement_m',err,.01,err<=.01)
for n in (64,256,1024,4096):
    for workers in (0,2,4):
        name=f'grid-{n}-{workers}'
        before=len(records)
        for repeat in range(3):
            g=run(name,'grid',120,workers,n,2,repeat)
            err=max(abs(float(r['y'])-.2) for r in g['continuous'])
            check(f'{name}-{repeat}','max_floor_height_error_m',err,.002,err<=.002)
        hashes=[r['sha256'] for r in records[before:]]
        check(name,'repeat_exact',len(set(hashes)),1,len(set(hashes))==1)
# Compare same workload across worker count; deterministic differences are explicitly separate.
bycase={r['case']:r for r in records if r['repeat']==0}
for n in (64,256,1024,4096):
    hashes=[bycase[f'grid-{n}-{w}']['sha256'] for w in (0,2,4)]
    check(f'grid-{n}','worker_count_exact',len(set(hashes)),1,len(set(hashes))==1)
performance=[]
for name, rec in bycase.items():
    t=[r['ms_per_step'] for r in timings if r['case']==name]
    if t: performance.append(dict(case=name,median_ms=statistics.median(t),min_ms=min(t),max_ms=max(t),repeats=len(t)))
summary=dict(engine='Jolt CPU isolated candidate',commit='294d99a680c085d9afcd398a8e38c84854e249eb',case_count=len(bycase),runs=len(records),checks=len(checks),passed=sum(r['status']=='PASS' for r in checks),failed=sum(r['status']=='FAIL' for r in checks),checks_detail=checks,records=records,production_authorization=False)
(dest/'RESULT.json').write_text(json.dumps(summary,indent=2)+'\n')
(dest/'TIMING.json').write_text(json.dumps(dict(host=platform.platform(),cpu_count=os.cpu_count(),note='parallel workloads may contend; not product FPS',samples=timings,summary=performance),indent=2)+'\n')
print(json.dumps({k:summary[k] for k in ('case_count','runs','checks','passed','failed')},indent=2))
print("Failed:",[r for r in checks if r['status']=='FAIL'])
