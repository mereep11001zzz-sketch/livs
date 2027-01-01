# One matched controller change: gains in acceleration units, weighted by locked desired-state mass matrix.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
source=(D/'run.py').read_text();base=source.split('\nresults=[]\n')[0]
base=base.replace('cached[t]=(r,rv,M@ra[:dof]+b)','cached[t]=(r,rv,M@ra[:dof]+b,M)').replace('r,rv,tau=ff(t);','r,rv,tau,Mr=ff(t);').replace('tau+Kp*(r[:dof]-q[:dof])+Kd*(rv[:dof]-v[:dof])','tau+Mr@(Kp*(r[:dof]-q[:dof])+Kd*(rv[:dof]-v[:dof]))')
assert 'tau+Mr@' in base and 'r,rv,tau,Mr=ff(t)' in base
exec(compile(base,str(D/'run.py'),'exec'))
rows=[]
for lift,mult,steps in [(.04,1,24),(.04,2,24),(.04,2,48),(.04,4,24),(.04,4,48),(.12,4,24),(.12,4,48)]:
 r=run_route(lift,mult,steps);rows.append(r);print(lift,mult,steps,r['completed'],r['phases'][-1]['first_fail'],flush=True)
(D/'R09-MASS-CONTROLLER.json').write_text(json.dumps(rows,indent=2)+'\n')
