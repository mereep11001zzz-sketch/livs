#!/usr/bin/env python3
"""Paired deterministic tour model. Return generated only after facility entry.
Arrival gate/occupancy are planning capacities, not actual service completion.
"""
from sim import MODES,routes,shortest,cap_minute
from profiles import profile_routes
from collections import defaultdict,deque
from math import floor
import math

OPEN={"WORK":(6,19),"SCHOOL":(6,16),"SHOP":(9,21),"CLINIC":(8,17),"TRANSIT":(5,23)}
MIN_DWELL={"WORK":480,"SCHOOL":360,"SHOP":30,"CLINIC":30,"TRANSIT":0}
# Explicitly illustrative assigned mode shares; no substitution on failure.
SHARES={"WORK":(35,35,30),"SCHOOL":(65,30,5),"SHOP":(55,15,30),"CLINIC":(35,20,45),"TRANSIT":(40,30,30)}
def split_count(n,weights):
    exact=[n*w/sum(weights) for w in weights];a=[int(x) for x in exact]
    for i in sorted(range(len(a)),key=lambda i:(-(exact[i]-a[i]),i))[:n-sum(a)]:a[i]+=1
    return a

TICKS=12 # 5-second bins
def cap_tick(rate,t):
    return floor(rate*(t+1)/720+1e-9)-floor(rate*t/720+1e-9)

def simulate_tours(city,sc,horizon=1440):
    horizon*=TICKS
    nodes={n['id']:n for n in city['nodes']};edges={e['id']:e for e in city['edges']};fac={f['id']:f for f in city['facilities']}
    gs={a:profile_routes(nodes,list(edges.values()),a,sc) for a in ['ordinary','stepfree']}
    J=[];dep=defaultdict(list);transit=defaultdict(list);due=defaultdict(list)
    legq=defaultdict(deque);enterq=defaultdict(deque);exitq=defaultdict(deque);activity=defaultdict(int)
    result=defaultdict(int);by_role=defaultdict(lambda:defaultdict(int));by_mode=defaultdict(lambda:defaultdict(int));by_profile=defaultdict(lambda:defaultdict(int));by_cohort=defaultdict(lambda:defaultdict(int));rcache={}
    hourly=[];loads=defaultdict(int);edge_wait=defaultdict(int);occupancy=defaultdict(int);peakoccupancy=defaultdict(int);max_edgeq=max_facq=0
    def inc(j,k,c):
        result[k]+=c;by_role[j['role']][k]+=c;by_mode[j['mode']][k]+=c;by_profile[j['profile']][k]+=c;by_cohort[j['cohort_id']][k]+=c
    def path(m,a,b):
        k=(m,a,b)
        if k not in rcache:rcache[k]=shortest(gs[m],a,b)
        return rcache[k][0]
    for ep in city['episodes']:
        role=ep['role'];f=fac[ep.get('facility_id',role)];r=ep['origin_zone'];z=f['node']
        assert r in nodes and z in nodes
        sf=sc.get('stepfree_pct',0)
        counts=split_count(ep['persons'],(100-sf,sf))
        for profile,count in zip(['ordinary','stepfree'],counts):
            m='walk'
            if not count:continue
            j=dict(ep,facility_id=f['id'],mode=m,profile=profile,paths=[path(profile,r,z),path(profile,z,r)],count=count);i=len(J);J.append(j)
            inc(j,'requested_tours',count)
            if j['paths'][0] is None:inc(j,'out_no_path',count);continue
            h0=ep['departure_hour']*720
            for off in range(720):
                c=count*(off+1)//720-count*off//720
                if c:dep[h0+off].append((i,c,0,0,h0+off,h0+off))
    def advance(b,t):
        i,c,leg,idx,t0,tq=b;j=J[i];p=j['paths'][leg]
        if idx==len(p):
            if leg==0:enterq[j['facility_id']].append((i,c,leg,idx,t0,t))
            else:inc(j,'home_returned',c);inc(j,'return_travel_person_ticks',c*(t-t0))
        else:legq[(p[idx][0],j['mode'])].append((i,c,leg,idx,t0,t))
    for t in range(horizon):
        for b in transit.pop(t,[]):advance(b,t)
        for b in dep.pop(t,[]):advance(b,t)
        for b in due.pop(t,[]):
            i,c,orig_t0=b;exitq[J[i]['facility_id']].append((i,c,orig_t0,t))
        for k,q in legq.items():
            e,m=k;rate=edges[e].get('persons_h',{}).get(m,MODES[m]['persons_h'])*sc['edge_capacity'];cap=cap_tick(rate,t)
            while cap and q:
                i,c,leg,idx,t0,tq=q[0];take=min(c,cap);cap-=take
                if c==take:q.popleft()
                else:q[0]=(i,c-take,leg,idx,t0,tq)
                dur=J[i]['paths'][leg][idx][1];transit[t+dur].append((i,take,leg,idx+1,t0,t))
                loads[k]+=take;edge_wait[k]+=take*(t-tq)
        for fid,f in fac.items():
            role=f.get('role',fid)
            cap=cap_tick(f['persons_h']*sc['facility_capacity'],t)
            # Exit priority frees seats and uses same doorway throughput.
            q=exitq[fid]
            while cap and q:
                i,c,t0,tq=q[0];take=min(c,cap);cap-=take;j=J[i]
                if c==take:q.popleft()
                else:q[0]=(i,c-take,t0,tq)
                if role!='TRANSIT':occupancy[fid]-=take
                activity[fid]-=take;assert activity[fid]>=0 and occupancy[fid]>=0
                inc(j,'return_departed',take);inc(j,'return_gate_wait_person_ticks',take*(t-tq))
                if j['paths'][1] is None:inc(j,'return_no_path',take)
                else:advance((i,take,1,0,t,t),t)
            if not f['opening_min'][0][0]*TICKS<=t<f['opening_min'][0][1]*TICKS:continue
            q=enterq[fid]
            cmax=f.get('concurrent')
            if cmax is not None:cap=min(cap,max(0,floor(cmax*sc['facility_capacity'])-occupancy[fid]))
            while cap and q:
                i,c,leg,idx,t0,tq=q[0]; take=min(c,cap);cap-=take;j=J[i]
                if c==take:q.popleft()
                else:q[0]=(i,c-take,leg,idx,t0,tq)
                inc(j,'out_admitted',take);inc(j,'out_travel_person_ticks',take*(tq-t0));inc(j,'facility_wait_person_ticks',take*(t-tq))
                activity[fid]+=take
                if role!='TRANSIT':occupancy[fid]+=take
                peakoccupancy[fid]=max(peakoccupancy[fid],occupancy[fid])
                if cmax is not None:assert occupancy[fid]<=floor(cmax*sc['facility_capacity'])
                planned=j['return_departure_hour']*720+t0%720
                ret=max(t+max(1,MIN_DWELL[role]*TICKS),planned);due[ret].append((i,take,t0))
                if ret>planned:inc(j,'returns_delayed_by_activity',take)
        eq=sum(b[1] for q in legq.values() for b in q);fq=sum(b[1] for q in enterq.values() for b in q)+sum(b[1] for q in exitq.values() for b in q)
        max_edgeq=max(max_edgeq,eq);max_facq=max(max_facq,fq)
        if t%720==719:hourly.append(dict(hour=t//720+1,admitted=result['out_admitted'],returned=result['home_returned'],edge_queue=eq,facility_queue=fq,activity=sum(activity.values()),in_motion=sum(b[1] for q in transit.values() for b in q)))
    for q in legq.values():
        for i,c,leg,*_ in q:inc(J[i],['out_edge_queue','return_edge_queue'][leg],c)
    for q in transit.values():
        for i,c,leg,*_ in q:inc(J[i],['out_travel_end','return_travel_end'][leg],c)
    for q in enterq.values():
        for i,c,*_ in q:inc(J[i],'out_facility_queue',c)
    for q in exitq.values():
        for i,c,*_ in q:inc(J[i],'return_gate_queue',c)
    for q in due.values():
        for i,c,*_ in q:inc(J[i],'activity_end',c)
    outcats=['out_admitted','out_no_path','out_edge_queue','out_travel_end','out_facility_queue']
    retcats=['home_returned','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end']
    for d in [result,*by_role.values(),*by_mode.values(),*by_profile.values(),*by_cohort.values()]:
        assert d['requested_tours']==sum(d[k] for k in outcats)
        assert d['out_admitted']==sum(d[k] for k in retcats)
        assert d['home_returned']<=d['return_departed']<=d['out_admitted']
    assert sum(activity.values())==result['activity_end']+result['return_gate_queue']
    return {'totals':dict(result),'by_role':{k:dict(v) for k,v in by_role.items()},'by_mode':{k:dict(v) for k,v in by_mode.items()},'by_profile':{k:dict(v) for k,v in by_profile.items()},'by_cohort':{k:dict(v) for k,v in by_cohort.items()},'hourly':hourly,
            'peak_edge_queue':max_edgeq,'peak_facility_queue':max_facq,'peak_concurrent':dict(peakoccupancy),
            'routes':[dict(profile=k[0],mode='walk',origin=k[1],destination=k[2],edges=v[0],free_ticks=v[1],free_min=(v[1]/TICKS if v[1] is not None else None)) for k,v in rcache.items()],
            'edge_load':[dict(edge=k[0],mode=k[1],person_trips=v,wait_person_ticks=edge_wait[k]) for k,v in sorted(loads.items())]}

def selftest():
    e={'id':'ab','a':'A','b':'B','length_km':0.1,'grade':0,'modes':['walk']}
    city={'nodes':[{'id':x} for x in 'ABX'],'edges':[e],'facilities':[{'id':'SHOP','node':'B','opening_min':[(0,90)],'persons_h':60,'concurrent':5}],
          'episodes':[{'cohort_id':'a','origin_zone':'A','role':'SHOP','persons':20,'departure_hour':0,'return_departure_hour':1},{'cohort_id':'x','origin_zone':'X','role':'SHOP','persons':3,'departure_hour':0,'return_departure_hour':1}]}
    a=simulate_tours(city,{'speed':1,'edge_capacity':1,'facility_capacity':1,'all_walk':True},horizon=120)
    assert a['totals']['requested_tours']==23 and a['totals']['out_no_path']==3 and a['totals']['out_admitted']<20
    assert a['peak_concurrent']['SHOP']==5 and a['totals']['home_returned']<=a['totals']['out_admitted']
    return a
if __name__=='__main__':
    import json
    print(json.dumps(selftest(),indent=2))
