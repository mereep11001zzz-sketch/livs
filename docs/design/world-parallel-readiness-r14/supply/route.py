from terrain import *
import subprocess,time,shutil
build=D/'native';src=Path(__file__).resolve().parent/'cached_route.cpp'
subprocess.run(['g++','-O3','-std=c++17',str(src),'-o',str(build)],check=True)
groups=('N06-SOUTH-30','N03-LOCAL-UNION')
tim=[];rows=[]
for g in groups:
 for conn in (4,8):
  for mode in ('center_hold','edge_hold'):
   if os.environ.get('R14_REPLAY') and g=='N03-LOCAL-UNION':continue
   inp=Path(__file__).resolve().parent/f'{g}-D{conn}-{mode}.tsv'
   while not inp.exists():time.sleep(2)
   # wait for atomic availability check: expected line count
   while True:
    with inp.open() as f:
     n,m,_=f.readline().split();actual=sum(1 for _ in f)
    if actual==int(n)+int(m):break
    time.sleep(1)
   out=D/f'{g}-D{conn}-{mode}-6h.tsv';t=time.monotonic()
   cp='-' # fixed-volume data retained separately; avoid repeated full fields during diagnostic
   p=subprocess.run([str(build),str(inp),str(out),cp,'4','0','2'],capture_output=True,text=True)
   tim.append(dict(group=g,connectivity=f'D{conn}',mode=mode,dt_h=6,elapsed_s=time.monotonic()-t,exit_code=p.returncode))
   dump('TIMING.json',tim)
   if p.returncode:raise RuntimeError(p.stderr)
   rows.extend(dict(group=g,connectivity=f'D{conn}',mode=mode,dt_h=6,**r,actual_eligible_m3=0) for r in T(out))
   write('route-monthly.tsv',rows);print(g,conn,mode,tim[-1],flush=True)
build.unlink()
