from pathlib import Path
import json,gzip,collections
P=Path(__file__).parent
def read(t):return json.load(gzip.open(P/(t+'.json.gz'),'rt'))
def cohorts(x):return {(h['hub_id'],cid):v for h in x['results'] for cid,v in h['by_cohort'].items()}
pairs=[('baseline','route-normal'),('baseline-power','route-power'),('baseline-water','route-water'),('route-normal','route-historic-double'),('route-power','route-announced-power'),('baseline-power','announced-power')]
out=[]
for base,cand in pairs:
 a,b=read(base),read(cand);ca,cb=cohorts(a),cohorts(b);assert ca.keys()==cb.keys() and all(ca[k]['requested_tours']==cb[k]['requested_tours'] for k in ca)
 delta=[(k,cb[k].get('home_returned',0)-v.get('home_returned',0)) for k,v in ca.items()]
 ra={(h['hub_id'],q['profile'],q['origin'],q['destination']):q['edges'] for h in a['results'] for q in h['routes']}
 rb={(h['hub_id'],q['profile'],q['origin'],q['destination']):q['edges'] for h in b['results'] for q in h['routes']}
 out.append({'baseline':base,'candidate':cand,'gain':sum(n for _,n in delta if n>0),'loss':-sum(n for _,n in delta if n<0),'changed_routes':sum(ra[k]!=rb[k] for k in ra.keys()&rb.keys()),'route_keys':len(ra.keys()&rb.keys())})
(P/'matched-conditions.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
