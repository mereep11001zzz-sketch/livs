from r24 import *
if __name__=='__main__':
 rows=load(D/'DYNAMICS.json');detail=[];x=next(a for a in rows if a['case']=='outage' and a['dt_s']==.25 and a['policy']=='online');F=np.array(x['flows']);t=np.arange(len(F))*.25;outage=(t>=3)&(t<7);assert F[outage,1].sum()==0 and F[outage,3].sum()>0
 for n in ('normal','outage','demand_change','all_cut','dry','late','r23_handoff'):
  for dt in (1.,.5,.25):
   a=next(x for x in rows if x['case']==n and x['dt_s']==dt and x['policy']=='oracle');b=next(x for x in rows if x['case']==n and x['dt_s']==dt and x['policy']=='online');c=next(x for x in rows if x['case']==n and x['dt_s']==dt and x['policy']=='fixed');assert b['served_m3']<=a['served_m3']+1e-7 and c['served_m3']<=a['served_m3']+1e-7
   # Check minimum transport delay and source chronology against cumulative output. No stock at destination initially.
   for q in (a,b,c):
    deliveries=np.array(q['served']).sum(axis=1);first_in=0. if n not in ('dry','late','r23_handoff') else (5. if n=='late' else 4. if n=='r23_handoff' else T+1);times=np.arange(len(deliveries))*dt;assert deliveries[times<first_in+2].sum()<1e-9
   detail.append(dict(case=n,dt_s=dt,oracle_m3=a['served_m3'],online_m3=b['served_m3'],fixed_m3=c['served_m3'],online_regret_m3=a['served_m3']-b['served_m3'],online_gain_m3=b['served_m3']-c['served_m3'],actual_qualified=False))
 table('REDECISION-AUDIT.tsv',detail);dump('ROUTE-CHANGE.json',dict(case='outage',dt_s=.25,closed_edge_1_3_during_outage_m3=float(F[outage,1].sum()),alternate_edge_2_3_during_outage_m3=float(F[outage,3].sum()),before_outage_primary_m3=float(F[t<3,1].sum()),after_outage_primary_m3=float(F[t>=7,1].sum()),actual_qualified=False));print('21 independent policy comparisons and transport chronology')
