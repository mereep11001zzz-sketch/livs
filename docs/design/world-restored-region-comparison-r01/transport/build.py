"""Replay fixed W106 state. Usage python build.py SOURCE_DIR OUTPUT_DIR."""
import json, numpy as np, sys, pathlib, hashlib
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import label
from collections import defaultdict
src=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
def read(n):return json.load(open(src/n))
top=np.load(src/'combined-land-topology.npz'); land=top['landmask']; sea=top['largest_ocean_4near']
ter=np.load(src/'territorial-allocation-candidate.npz'); own=ter['territorial_index_candidate']
assert np.array_equal(land,ter['physical_land_candidate'])
assert not np.any(land&sea)
imp=read('final-territorial-allocation-candidate-impact.json'); bad={x['route_id'] for x in imp['affected_routes'] if x['mode']=='sea'}
rd=read('road-corridors.json'); sm=read('sea-corridors.json'); ar=read('air-link-candidates.json'); valid=[x for x in sm if x['id'] not in bad]; terms={x['hub_id']:x for x in read('transport-terminals.json')}
hubs=read('hubs.json');print('hub data', type(hubs),file=sys.stderr)
if isinstance(hubs,dict): hubs=hubs.get('hubs',list(hubs.values()))
new={x.get('hub_id',x.get('id')):x for x in hubs}
def graph(edges,nodes):
    a=defaultdict(set)
    for e in edges:
        u,v=e['from_hub'],e['to_hub']; a[u].add(v);a[v].add(u)
    groups=[];seen=set()
    for k in nodes:
        if k in seen:continue
        q=[k];seen.add(k)
        for v in q:
            for u in sorted(a[v]):
                if u not in seen:q.append(u);seen.add(u)
        groups.append(sorted(q))
    return sorted(groups,key=lambda q:(-len(q),q))
mar=sorted({e[k] for e in sm for k in ['from_hub','to_hub']})
main=graph(rd+valid+ar,terms)
marine=graph(valid,mar)
roads=graph(rd+valid,terms)
base=graph(rd+sm+ar,terms)
assert list(map(len,base))==[356] and list(map(len,main))==[354,1,1] and list(map(len,marine))==[95,5,3,2]+[1]*12 and list(map(len,roads))==[351]+[1]*5
active=set(main[0]); activePorts={e[k] for e in valid for k in ('from_hub','to_hub')}
def xy(cell):return divmod(int(cell),3000)
def coord(cell):
    r,c=xy(cell);return np.deg2rad([np.arcsin(1-2*(r+.5)/1500)*180/np.pi,-180+(c+.5)*.12])
def distance(path):
    if len(path)<2:return 0.0
    coords=np.array([coord(i) for i in path]);la,lo=coords.T;dlat=np.diff(la);dlon=np.diff(lo);v=np.sin(dlat/2)**2 + np.cos(la[:-1])*np.cos(la[1:])*np.sin(dlon/2)**2
    return round(float(np.sum(2500*np.arcsin(np.sqrt(v)))),3)
def region(cell):
    r,c=xy(cell);r0=max(0,r-350);r1=min(1500,r+351);c0=max(0,c-450);c1=min(3000,c+451); H,W=r1-r0,c1-c0
    ids=np.arange(H*W).reshape(H,W); glob=(np.arange(r0,r1)[:,None]*3000+np.arange(c0,c1)[None,:]).ravel()
    def loc(x):
        r,c=xy(x)
        return (r-r0)*W+c-c0 if r0<=r<r1 and c0<=c<c1 else None
    def build(mask):
        m=mask[r0:r1,c0:c1]; uu=[];vv=[];weights=[]
        for a,b,valid_ in [(ids[:,:-1],ids[:,1:],m[:,:-1]&m[:,1:]),(ids[:-1,:],ids[1:,:],m[:-1,:]&m[1:,:])]:
            u,v=a[valid_],b[valid_]; uu.append(u);vv.append(v)
            rr,cc=np.divmod(glob[u],3000);rt,ct=np.divmod(glob[v],3000)
            l=np.arcsin(1-2*(rr+.5)/1500);lt=np.arcsin(1-2*(rt+.5)/1500)
            delta=(ct-cc)*np.pi/1500
            d=2500*np.arcsin(np.sqrt(np.sin((lt-l)/2)**2 + np.cos(l)*np.cos(lt)*np.sin(delta/2)**2))
            weights.append(d)
        u=np.concatenate(uu);v=np.concatenate(vv);w=np.concatenate(weights)
        return coo_matrix((np.r_[w,w],(np.r_[u,v],np.r_[v,u])),shape=(H*W,H*W)).tocsr()
    return loc,glob,build,[r0,r1,c0,c1]
def walk(pred,start,end,glob):
    i=int(end); q=[i]
    while i!=start:
        i=int(pred[i]);assert i>=0 and len(q)<=len(pred);q.append(i)
    return [int(glob[i]) for i in q[::-1]]
checks=0
def check(path, mask):
 global checks
 assert all(mask.ravel()[c] for c in path);checks+=len(path)
 for a,b in zip(path,path[1:]):
    a1,a2=xy(a);b1,b2=xy(b);assert abs(a1-b1)+abs(a2-b2)==1;checks+=1
def record(path,mask):
 check(path,mask)
 return {'cells':path,'distance_km':distance(path),'cell_count':len(path),'territory_sequence':[int(v) for i,v in enumerate(own.ravel()[path]) if i==0 or v!=own.ravel()[path][i-1]],'territory_transitions':int(np.count_nonzero(np.diff(own.ravel()[path])))}
results=[]
for id in ['P063-U01','N02-U05','P124-W105-C01']:
    h=terms.get(id,new.get(id));print(id,h,file=sys.stderr)
    start=int(h.get('cell',h.get('cell_id')));loc,glob,build,crop=region(start);s=loc(start);assert land.ravel()[start]
    L=build(land); O=build(sea); ld,lp=dijkstra(L,indices=s,return_predecessors=True)
    targets=[(float(ld[i]),t) for t in sorted(active) if (i:=loc(terms[t]['cell'])) is not None and np.isfinite(ld[i])]
    landopts={}
    for name,candidates in [('any_border',targets),('same_country_endpoint_any_border',[(d,t) for d,t in targets if terms[t]['country_id']==id.split('-')[0]])]:
        if candidates:
            d,t=min(candidates);path=walk(lp,s,loc(terms[t]['cell']),glob)
            landopts[name]={'target':t,**record(path,land)}
        else: landopts[name]=None
    # Entire path must stay in source's existing territorial candidate index.
    mask=land&(own==own.ravel()[start])
    ds,ps=dijkstra(build(mask),indices=s,return_predecessors=True)
    targets0=[(float(ds[i]),t) for t in sorted(active) if terms[t]['country_id']==id.split('-')[0] and (i:=loc(terms[t]['cell'])) is not None and np.isfinite(ds[i])]
    if targets0:
        _,t=min(targets0);landopts['same_country_only']={'target':t,**record(walk(ps,s,loc(terms[t]['cell']),glob),mask)}
    else:landopts['same_country_only']=None
    # Compute nearest connected viable old port for sea route, using physical ocean and shore access to old hub.
    eligible=[]; shore_to_hub={}
    for t in sorted(activePorts&active):
        tt=terms[t];a,b,c=tt.get('port_land_cell'),tt.get('port_ocean_cell'),tt['cell']
        if a is None or b is None or any(loc(q) is None for q in (a,b,c)):continue
        if not land.ravel()[a] or not sea.ravel()[b]:continue
        ra,ca=xy(a);rb,cb=xy(b)
        if abs(ra-rb)+abs(ca-cb)!=1:continue
        # Confirm port hub land path in fixed topology, using W85 known access path rather than assuming it.
        refs=[v for v in valid if t in (v['from_hub'],v['to_hub'])]
        found=None
        for v in refs:
            turn=v['port_access_paths'][0 if v['from_hub']==t else 1]
            if not turn or set([turn[0],turn[-1]])!=set([a,c]):continue
            path=[turn[0]]
            for x,y in zip(turn,turn[1:]):
                r1,c1=xy(x);r2,c2=xy(y)
                if r1!=r2 and c1!=c2:break
                step=np.sign(y-x)* (3000 if c1==c2 else 1)
                if step:path.extend(range(x+int(step),y+int(step),int(step)))
            if path[-1] != turn[-1] or not all(land.ravel()[p] for p in path): continue
            if path[0]!=a:path=path[::-1]
            found=path;break
        if found is None and a==c:found=[a]
        if found is None:continue
        eligible.append((loc(b),t));shore_to_hub[t]=found
    # Avoid duplicate ocean source ambiguity (deterministic)
    pmap={x:t for x,t in reversed(eligible)};inds=sorted(pmap)
    seaopt=None; coast_n=0
    if inds:
        od,op,os=dijkstra(O,indices=inds,return_predecessors=True,min_only=True)
        # Min source land path + sea path among all adjacent land/ocean pairs (ignore target port access in first selection; report separately).
        gl=glob[np.flatnonzero(np.isfinite(ld))]; rr,cc=np.divmod(gl,3000)
        best=None
        for x in gl:
            a=loc(int(x));r,c=xy(x)
            for y in [x-3000,x+3000,x-1 if c>0 else -1,x+1 if c<2999 else -1]:
                if not 0<=y<4500000:continue
                b=loc(int(y))
                if b is None or not np.isfinite(od[b]) or od[b]<=0:continue
                coast_n+=1
                score=float(ld[a]+od[b])+distance([int(x),int(y)])
                # target access cost
                target=pmap[int(os[b])];score+=distance(shore_to_hub[target]);score+=distance([terms[target]['port_ocean_cell'],terms[target]['port_land_cell']])
                candidate=(score,a,b,target)
                if best is None or candidate<best:best=candidate
        if best:
            score,a,b,t=best;source=int(os[b]);p1=walk(lp,s,a,glob);p2=walk(op,source,b,glob)[::-1];p3=shore_to_hub[t]
            link1=distance([p1[-1],p2[0]]);link2=distance([p2[-1],p3[0]])
            assert abs(xy(p1[-1])[0]-xy(p2[0])[0])+abs(xy(p1[-1])[1]-xy(p2[0])[1])==1
            assert abs(xy(p2[-1])[0]-xy(p3[0])[0])+abs(xy(p2[-1])[1]-xy(p3[0])[1])==1
            seaopt={'target':t,'source_land':record(p1,land),'sea':record(p2,sea),'target_land':record(p3,land),'shore_crossing_distance_km':[link1,link2],'total_distance_km':round(score,3),'scope':'nearest sea source by ocean distance, then total for shore choices; not globally optimal combined path'}
    results.append({'hub_id':id,'cell':start,'country_candidate':int(own.ravel()[start]),'crop':crop,'land_candidates':landopts,'sea_feeder':seaopt,'eligible_old_ports_in_crop':len(inds),'reachable_coast_contacts':coast_n})
summary={'fixed_commit':'d5083a59b7c8cc122fec9aa89a24b0095597b6e6','input_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in src.iterdir() if f.is_file()},'old_356_before':list(map(len,base)),'old_356_after':list(map(len,main)),'old_356_isolated':main[1:],'sea_terminal_components_after':list(map(len,marine)),'road_and_sea_after':list(map(len,roads)),'removed_sea_ids':sorted(bad),'candidate_routes':results,'validation_medium_and_adjacency_checks':checks,'limitations':'No bathymetry/terrain grade, rights, physical facility, permit, vessel or road capacity, timetables, demand or actual viability; local crop; 4-neighbor topology only.'}
json.dump(summary,open(out/'routes.json','w'),ensure_ascii=False,indent=2)
