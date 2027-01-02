from finite import *
rows=[]
base=J(D/'FINITE-FACE-WITHDRAWAL.json')
for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
 z=fixtures()[name];lab=np.arange(z.size).reshape(z.shape)
 old=max([x for x in base if x['case']==name and x['scenario']==sc and x['partition']=='cellwise' and x['dt_s']==.03125],key=lambda x:x['max_checkpoint_L1_relative'])
 mode,n=old['mode'],old['segments'];ref0=run(name,lab,sc,mode,n,64,.05,1e-9);scale=ref0['stock_m3']+ref0['finite_input_m3']
 for dt in (.015625,.0078125):
  x=finite(name,lab,sc,mode,n,dt);x['partition']='cellwise';x['max_checkpoint_L1_relative']=float(abs(np.array(x['states_m3'])-np.array(ref0['states_m3'])).sum(axis=1).max()/max(1.,scale));rows.append(x)
  print(name,mode,n,dt,x['max_checkpoint_L1_relative'],flush=True)
dump('FINITE-FINE-REFINEMENT.json',rows)
