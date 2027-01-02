from r24 import *
if __name__=='__main__':
 rows=[];tim=[]
 for name in ('normal','outage','demand_change','all_cut','late','dry','r23_handoff'):
  for dt in (.5,.25,.125):
   a,t=run(model(name),dt,'clocked');rows.append(a);tim.append(dict(case=name,dt_s=dt,policy='clocked',elapsed_s=t));dump('CLOCKED-DYNAMICS.json',rows);table('CLOCKED-TIMING.tsv',tim);print(name,dt,a['served_m3'],flush=True)
