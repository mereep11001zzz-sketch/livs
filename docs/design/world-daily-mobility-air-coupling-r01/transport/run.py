#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,gzip,math
from tours import simulate_tours,OPEN,MIN_DWELL,SHARES,TICKS
from sim import MODES,routes,shortest
from collections import defaultdict
import argparse
P=Path('w123-transport')
N=Path('w123-terrain/pilot-network.json');D=Path('w123-demand/pilot-demand.json');M=Path('w123-common/pilot-manifest.json')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def save_gzip(p,obj):
    raw=(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    p.write_bytes(gzip.compress(raw,mtime=0)); assert gzip.decompress(p.read_bytes())==raw
def build(n,d,terrain,scenario):
    dist='length_K5_m' if terrain=='K5' else 'length_m';grade='max_grade_K5_pct' if terrain=='K5' else 'max_grade_pct';suffix='_K5_ok' if terrain=='K5' else '_ok'
    nodes=n['nodes'];node_by={q['id']:q for q in nodes}
    edges=[]
    for e in n['edges']:
        assert e['from'] in node_by and e['to'] in node_by
        assert e[dist]>0 and math.isfinite(e[grade])
        mode=[]
        for m in MODES:
            if e[m+suffix]:
                assert e[grade]<=MODES[m]['grade']*100+1e-6,(e,m)
                mode.append(m)
        edges.append(dict(id=e['id'],a=e['from'],b=e['to'],length_km=e[dist]/1000,grade=e[grade]/100,modes=mode,geometry_class=e['geometry_class']))
    assert all(n['role_positions_verified_land'].values())
    fac=[]
    for k,node in n['facilities'].items():
        f=d['facilities'][k];fac.append(dict(id=k,node=node,persons_h=f['capacity_persons_per_hour'],concurrent=f['capacity_concurrent_persons'],opening_min=[[60*i for i in OPEN[k]]]))
    episodes=d['base_activity_ledger']['episodes']
    if scenario.get('episodes') is not None:episodes=scenario['episodes']
    return dict(nodes=nodes,edges=edges,facilities=fac,episodes=episodes)
def validate_paths(city,output):
    ed={e['id']:e for e in city['edges']}; count=0
    for r in output['routes']:
        path=r['edges']
        if path is None:continue
        u=r['origin']
        for eid,t in path:
            e=ed[eid];assert r['mode'] in e['modes'] and e['grade']<=MODES[r['mode']]['grade']+1e-9
            assert u in [e['a'],e['b']];u=e['b'] if u==e['a'] else e['a'];count+=1
        assert u==r['destination'] and sum(t for _,t in path)==r['free_ticks']
    return count
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--sensitivity',action='store_true');args=parser.parse_args()
    ns={p['hub_id']:p for p in load(N)['pilots']}; ds={p['hub_id']:p for p in load(D)['pilots']}; ms={p['hub_id']:p for p in load(M)['pilots']};assert ns.keys()==ds.keys()==ms.keys()
    base=dict(speed=1,edge_capacity=1,facility_capacity=1,all_walk=False)
    scenarios={'base':base,'half_edge':dict(base,edge_capacity=.5),'half_facility':dict(base,facility_capacity=.5),'double_capacity':dict(base,edge_capacity=2,facility_capacity=2),'walk_only':dict(base,all_walk=True)}
    if args.sensitivity:
        sens=load(Path('w123-demand/pilot-demand-sensitivity-episodes.json'))
        scenarios={'low_demand':base,'high_demand':base}
    out=[]
    for hid,n in ns.items():
        d=ds[hid];m=ms[hid];assert d['native_urban_resident_count']==m['old_anchor_urban']==n['old_population_urban'] and d['anchor_cell_id']==m['old_anchor_cell_id']==n['center_native_cell_id']
        assert sum(d['residents_by_zone'].values())==m['old_anchor_urban']
        for terra in ['K5','Hstrict']:
            for name,sc0 in scenarios.items():
                sc=dict(sc0)
                if args.sensitivity:sc['episodes']=sens[hid][name.split('_')[0]]['episodes']
                city=build(n,d,terra,sc);a=simulate_tours(city,sc)
                req=sum(x['persons'] for x in city['episodes']);assert req==a['totals']['requested_tours'] and req<=m['old_anchor_urban']
                visits=validate_paths(city,a)
                alt={}
                if n['alternate_service']:
                    for mode in MODES:
                        g=routes({x['id']:x for x in city['nodes']},city['edges'],mode,1,5)
                        p,t=shortest(g,'HISTORIC','ALT')
                        alt[mode]={'path':p,'free_min':t/TICKS if t is not None else None}
                a.update(hub_id=hid,terrain=terra,scenario=name,parameters={k:v for k,v in sc.items() if k!='episodes'},population_urban=m['old_anchor_urban'],never_departed=m['old_anchor_urban']-req,validated_edge_visits=visits,alt_path_diagnostic=alt)
                out.append(a)
                print(hid,terra,name,req,a['totals']['out_admitted'],a['totals']['home_returned'],a['totals']['out_no_path'],a['totals']['out_facility_queue'],a['peak_edge_queue'],flush=True)
    tag='sensitivity' if args.sensitivity else 'base-comparison'
    sources=[N,D,M]+([Path('w123-demand/pilot-demand-sensitivity-episodes.json')] if args.sensitivity else [])
    save_gzip(P/(tag+'.json.gz'),{'source_sha256':{str(x):sha(x) for x in sources},'conditions':{'mode':MODES,'shares':SHARES,'opening':OPEN,'dwell':MIN_DWELL,'tick_seconds':5},'results':out})
    summary=[]
    for a in out:
        summary.append({k:a[k] for k in ['hub_id','terrain','scenario','parameters','population_urban','never_departed','totals','peak_edge_queue','peak_facility_queue','peak_concurrent','validated_edge_visits']})
    (P/(tag+'-summary.json')).write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':main()
