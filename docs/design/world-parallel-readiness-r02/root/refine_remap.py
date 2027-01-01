from remap_bridge import *
initial=json.load(open(P/'REMAP-RESULTS.json'))
res=[]
for q in [8,16]:
 a=integral_test(geometry(4,R),4,q);res.append(a);print(q,a['status'],a.get('raw_col_max'),a.get('column_area_rel_max'),a.get('methods',{}).get('positive_balanced',{}),flush=True)
 if a['status']=='BOUNDED_BALANCED_CANDIDATE':break
checks=[]
for r in res:
 ok=r['status']=='BOUNDED_BALANCED_CANDIDATE';checks.append(dict(quadrature=r['quadrature'],name='bounded_positive_overlap',passed=ok))
 if not ok:continue
 d=r['methods']['positive_balanced']
 for k,v in [('global_source_area_relative',r['column_area_rel_max']<1e-9),('target_cell_area_normalized',r['row_area_abs_max']<1e-10),('constant_field',d['uniform_linf']<1e-10),('smooth_extensive',d['source_sum_error_smooth']<1e-10),('discontinuous_extensive',d['source_sum_error_discontinuous']<1e-10),('boundedness',r['min_weight']>=-1e-12 and d['minimum_discontinuous']>=.4-1e-10 and d['maximum_discontinuous']<=3+1e-10)]:
  checks.append(dict(quadrature=r['quadrature'],name=k,passed=bool(v)))
out=dict(initial_sha256=hashlib.sha256((P/'REMAP-RESULTS.json').read_bytes()).hexdigest(),scope='same predeclared criteria as remap_bridge; higher quadrature only',results=res,checks=checks,passed=sum(x['passed'] for x in checks),failed=sum(not x['passed'] for x in checks),qualified_global=False,allow_as_supply=False)
(P/'REMAP-REFINED.json').write_text(json.dumps(out,indent=2)+'\n');print(out['passed'],out['failed'])
