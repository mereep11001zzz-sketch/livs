import pathlib,sys,json,hashlib,numpy as np
r,s=map(pathlib.Path,sys.argv[1:]);q=np.load(r/'climate/climate-ecology-sensitivity.npz');j=json.load(open(r/'climate/review.json'));n=np.load(r/'ledger/territorial-allocation-candidate.npz');old=np.load(s/'territorial-allocation-candidate.npz');y,x=q['rows'],q['cols'];a=old['territorial_index_candidate'][y,x];b=n['territorial_index_candidate'][y,x];checks={}
def ck(k,v):checks[k]=bool(v);assert v,k
ck('sha256',hashlib.sha256((r/'climate/climate-ecology-sensitivity.npz').read_bytes()).hexdigest()==j['output_npz_sha256'])
ck('all_31755_unique_new_land',len(y)==31755 and len(np.unique(y.astype('i8')*3000+x))==31755 and n['physical_land_candidate'][y,x].all())
ck('source_owner_matches',np.array_equal(a,q['owner_pending_or_existing']))
ck('new_owner_codes',np.array_equal(b,np.array([dict(zip([264,260,262,261,255],range(175,180))).get(int(c),int(c)) for c in a],dtype='u2')))
ck('support',q['supported'].sum()==29714 and q['warm_supported'].sum()==25514 and np.all(q['supported'][q['warm_supported']]))
ck('unknown_categories_zero',np.all(q['soil_case_codes'][:,~q['warm_supported']]==0))
ck('sensitivity_count',np.any(q['soil_case_codes']!=q['soil_case_codes'][0],axis=0).sum()==20866)
for i,ref in enumerate(['OMN','ARE','KWT','QAT','PSX']):
 m=b==175+i;ck(ref+'_matches_country_count',int(m.sum())==j['pending_regions'][ref]['cells'])
json.dump({'count':len(checks),'all_pass':all(checks.values()),'checks':checks},open(r/'climate/independent-namespace-check.json','w'),indent=2)
print(len(checks),'pass')
