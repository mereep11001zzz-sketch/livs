import json,numpy as np,math
r=json.load(open('all-column-results.json'));a=np.load('all-column-profiles.npz');out=[]
for x in r:
 k=x['key'];n=a[k+'-state'][:,:,:,0].ravel();o=a[k+'-overflow'];L=x['ledger']
 expected=math.fsum([x['initial_number'],L[0],-L[1],L[2]])
 actual=math.fsum([*n.tolist(),*o[:,:,0].ravel().tolist(),*o[:,:,4].ravel().tolist(),x['ground_number']])
 ordinary=float(n.sum()+o[:,:,0].sum()+o[:,:,4].sum()+x['ground_number'])
 norm=max(x['initial_number']+L[0],1.)
 out.append(dict(key=k,number_max_relative=x['number_relative'],number_final_absolute=actual-expected,number_final_relative=abs(actual-expected)/norm,final_sum_rounding_difference=actual-ordinary,initial_plus_activation=norm,rime_max_relative=x['rime_relative'],rime_volume_max_relative=x['rime_volume_relative'],scope='final compensated sum diagnostic; not a compensated accumulation replay'))
json.dump(out,open('ledger-diagnostics.json','w'),indent=2)
