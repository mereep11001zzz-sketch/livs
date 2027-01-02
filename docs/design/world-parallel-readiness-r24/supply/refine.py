from r24 import *
if __name__=='__main__':
 rows=[];tim=[]
 for name in ('normal','outage','demand_change'):
  m=model(name)
  for dt in (.125,.0625):
   for p in ('oracle','online','fixed'):
    a,t=run(m,dt,p);rows.append(a);tim.append(dict(case=name,dt_s=dt,policy=p,elapsed_s=t));dump('REFINED-DYNAMICS.json',rows);table('REFINED-TIMING.tsv',tim);print(name,dt,p,a['served_m3'],flush=True)
