import pathlib,sys,numpy as np,json
r,s=map(pathlib.Path,sys.argv[1:]); checks={}
def ck(k,b):checks[k]=bool(b);assert b,k
old=np.load(s/'territorial-allocation-candidate.npz');new=np.load(r/'ledger/territorial-allocation-candidate.npz')
A=old['territorial_index_candidate'];B=new['territorial_index_candidate'];L=old['physical_land_candidate'];C=old['allocation_status'];D=new['allocation_status']
rows=json.load(open(s/'recommended-country-candidates.json'));codes=rows and [x['W106_numeric_pending_code'] for x in rows]
m=np.isin(A,codes);ck('4043_changed_cells',m.sum()==4043 and np.array_equal(A!=B,m));ck('physical_grid_unchanged',np.array_equal(L,new['physical_land_candidate']));ck('old_ownership_and_state_unchanged',np.array_equal(A[~m],B[~m]) and np.array_equal(C[~m],D[~m]));ck('preserve_173_174',np.array_equal(A[np.isin(A,[173,174])],B[np.isin(A,[173,174])]))
for i,row in enumerate(rows):
 k=row['reference'];v=row['W106_numeric_pending_code'];n=175+i
 ck(k+'_remap_exact',np.array_equal(A==v,B==n) and np.sum(B==n)==row['land_cells'])
 ck(k+'_no_old_stable_conflict',np.sum(A==n)==0)
 ck(k+'_new_state_three',np.all(D[B==n]==3))
ck('697_detached_retained',((B>=180)&L).sum()==697 and np.array_equal(A[(B>=180)&L],B[(B>=180)&L]))
p=np.load(r/'ledger/territory-remap-sparse.npz'); print('sparse fields',p.files)
j=json.load(open(r/'ledger/country-ledger-177.json')); print(type(j),str(j)[:280])
if isinstance(j,dict):print(j.keys());j=j.get('countries',j.get('rows',[]))
ck('177_country_rows',len(j)==177);ck('177_grid_labels',len(set(np.unique(B))&set(range(1,173))| (set(np.unique(B))&set(range(175,180))))==177)
c=json.load(open(r/'land-capacity-sensitivity.json'));ck('land_sensitivity_ref_exact',len(c)==5 and sum(x['land_cells'] for x in c)==4043);ck('unknown_capacity',all(x['actual_housing_water_supply_capacity'] is None for x in c))
json.dump({'count':len(checks),'checks':checks,'all_pass':all(checks.values())},open(r/'independent-ledger-validation.json','w'),indent=2);print(len(checks),'pass')
