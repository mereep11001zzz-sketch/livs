from discrete import *
p=J(D/'PARTITION-CANDIDATES.json');ref=J(D/'ENSEMBLE-ROUTING.json');out=[]
for name,sc,tag in [('drain_split','high_stock','neutral'),('two_basin_flat_sill','high_stock','neutral')]:
 z=fixtures()[name];lab=np.array(next(x for x in p if x['case']==name and x['partition']==tag)['labels']);a=next(x for x in ref if x['case']==name and x['scenario']==sc and x['partition']==tag)
 for dt in (.125,.0625):
  x=run(z,lab,name,sc,dt);x['partition']=tag;scale=a['stock_m3']+a['finite_input_m3'];x['max_checkpoint_L1_relative']=float(abs(np.asarray(x['states_m3'])-np.asarray(a['states_m3'])).sum(axis=1).max()/max(1.,scale));out.append(x)
  print(name,dt,x['max_checkpoint_L1_relative'],flush=True)
dump('DISCRETE-FINE-REFINEMENT.json',out)
