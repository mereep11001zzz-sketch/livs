#!/usr/bin/env python3
"""Time-stepped candidate transport flow on auditable geometry.
All speeds/capacity are scenario assumptions, not operating facilities.
Time integer minutes, FIFO batches, shared undirected edge capacity per mode;
routes fixed by free-flow shortest eligible path (no adaptive equilibrium);
arrivals at facilities queue until opening and daily horizon. Units: person-trips.
"""
from collections import defaultdict,deque
import heapq, math, json

MODES = {"walk": {"kmh":4,"grade":.12,"persons_h":1200}, "bus":{"kmh":20,"grade":.06,"persons_h":600}, "road":{"kmh":32,"grade":.06,"persons_h":900}}
SCENARIOS={
 "baseline":{"speed":1,"edge_capacity":1,"facility_capacity":1,"load":1},
 "low_capacity":{"speed":1,"edge_capacity":.5,"facility_capacity":.5,"load":1},
 "high_capacity":{"speed":1,"edge_capacity":2,"facility_capacity":2,"load":1},
 "high_demand":{"speed":1,"edge_capacity":1,"facility_capacity":1,"load":1.5},
}

def routes(nodes,edges,mode,speed=1,tick_seconds=60):
    g=defaultdict(list)
    for e in edges:
        assert e["a"] in nodes and e["b"] in nodes and e["a"]!=e["b"]
        if mode not in e["modes"] or abs(e.get("grade",0))>MODES[mode]["grade"]+1e-9:continue
        time=max(1,math.ceil(3600*e["length_km"]/(MODES[mode]["kmh"]*speed*tick_seconds)))
        g[e["a"]].append((e["b"],time,e["id"]))
        if not e.get("one_way",False):g[e["b"]].append((e["a"],time,e["id"]))
    return g

def shortest(g,a,b):
    q=[(0,a)];dist={a:0};prev={}
    while q:
        t,u=heapq.heappop(q)
        if t!=dist[u]:continue
        if u==b:
            out=[]
            while u!=a:
                u0,edge,tt=prev[u];out.append((edge,tt));u=u0
            return out[::-1],t
        for v,tt,edge in g[u]:
            if t+tt<dist.get(v,math.inf):
                dist[v]=t+tt;prev[v]=(u,edge,tt);heapq.heappush(q,(t+tt,v))
    return None,None

def cap_minute(rate,t):
    # cumulative floors: fractional capacity conserved without rounding bias
    return int(math.floor(rate*(t+1)/60+1e-9)-math.floor(rate*t/60+1e-9))

def simulate(city,sc, horizon=1440):
    n={x["id"]:x for x in city["nodes"]}; E={x["id"]:x for x in city["edges"]};F={x["id"]:x for x in city["facilities"]}
    assert len(n)==len(city["nodes"]) and len(E)==len(city["edges"]) and len(F)==len(city["facilities"])
    gs={m:routes(n,list(E.values()),m,sc["speed"]) for m in MODES}
    jobs=[]; counters=defaultdict(int); dep=defaultdict(list); edgeq=defaultdict(deque); facq=defaultdict(deque); arrivals=defaultdict(list)
    edge_load=defaultdict(int); edge_delay=defaultdict(int); by_group=defaultdict(lambda:defaultdict(int)); by_fac=defaultdict(lambda:defaultdict(int)); route_cache={}
    def incr(j,k,c):
        counters[k]+=c;by_group[j["group"]][k]+=c;by_fac[j["facility"]][k]+=c
    for d in city["demand"]:
        assert d["mode"] in MODES and d["origin"] in n and d["facility"] in F
        f=F[d["facility"]]; assert f["node"] in n
        key=(d["mode"],d["origin"],f["node"])
        if key not in route_cache:route_cache[key]=shortest(gs[key[0]],key[1],key[2])
        path,free=route_cache[key]
        j=dict(d,path=path,free_min=free,group=d.get("group","all"));i=len(jobs);jobs.append(j)
        count=int(math.floor(d["count"]*sc["load"]+.5))
        incr(j,"requested",count)
        if path is None:incr(j,"no_geometric_path",count);continue
        start,end=d["departure_min"],d.get("departure_end_min",d["departure_min"]+1)
        assert 0<=start<end<=horizon
        for t in range(start,end):
            c=(count*(t-start+1))//(end-start)-(count*(t-start))//(end-start)
            if c:dep[t].append((i,c,0,t,t))
    def advance(batch,t):
        i,c,idx,t0,tq=batch;j=jobs[i]
        if idx==len(j["path"]):facq[j["facility"]].append((i,c,idx,t0,t))
        else:edgeq[(j["path"][idx][0],j["mode"])].append((i,c,idx,t0,t))
    hist=[];maxeq=0;maxfq=0
    for t in range(horizon):
        for b in arrivals.pop(t,[]):advance(b,t)
        for b in dep.get(t,[]):advance(b,t)
        for (edge,mode),q in edgeq.items():
            rate=E[edge].get("persons_h",{}).get(mode,MODES[mode]["persons_h"])*sc["edge_capacity"]
            cap=cap_minute(rate,t)
            while q and cap>0:
                i,c,idx,t0,tq=q[0]; take=min(c,cap);cap-=take
                if c==take:q.popleft()
                else:q[0]=(i,c-take,idx,t0,tq)
                dur=jobs[i]["path"][idx][1];arrivals[t+dur].append((i,take,idx+1,t0,t))
                edge_load[(edge,mode)]+=take;edge_delay[(edge,mode)]+=take*(t-tq)
        for fid,q in facq.items():
            f=F[fid]
            if not any(a<=t<b for a,b in f["opening_min"]):continue
            cap=cap_minute(f["persons_h"]*sc["facility_capacity"],t)
            while q and cap>0:
                i,c,idx,t0,tq=q[0];take=min(c,cap);cap-=take
                if take==c:q.popleft()
                else:q[0]=(i,c-take,idx,t0,tq)
                j=jobs[i];incr(j,"served",take);incr(j,"journey_person_min",take*(t-t0));incr(j,"facility_wait_person_min",take*(t-tq))
                if t==t0:incr(j,"same_minute_served",take)
        eq=sum(b[1] for q in edgeq.values() for b in q);fq=sum(b[1] for q in facq.values() for b in q)
        maxeq=max(maxeq,eq);maxfq=max(maxfq,fq)
        if t%60==59:hist.append({"hour":t//60+1,"served":counters["served"],"edge_queue":eq,"facility_queue":fq,"in_motion":sum(b[1] for a in arrivals.values() for b in a)})
    for q in edgeq.values():
        for i,c,*_ in q:incr(jobs[i],"edge_queue_end",c)
    for q in facq.values():
        for i,c,*_ in q:incr(jobs[i],"facility_queue_end",c)
    for batches in arrivals.values():
        for i,c,*_ in batches:incr(jobs[i],"travel_end",c)
    categories=["served","no_geometric_path","edge_queue_end","facility_queue_end","travel_end"]
    for d in [counters,*by_group.values(),*by_fac.values()]:assert d["requested"]==sum(d[k] for k in categories),d
    return {"totals":dict(counters),"by_group":{k:dict(v) for k,v in by_group.items()},"by_facility":{k:dict(v) for k,v in by_fac.items()},"hourly":hist,
            "peak_edge_queue":maxeq,"peak_facility_queue":maxfq,"routes":[{"mode":k[0],"origin":k[1],"destination":k[2],"edges":v[0],"free_min":v[1]} for k,v in route_cache.items()],
            "edge_load":[{"edge":k[0],"mode":k[1],"person_trips":v,"wait_person_min":edge_delay[k]} for k,v in sorted(edge_load.items())]}

def selftest():
    city={"nodes":[{"id":x} for x in "ABX"],"edges":[{"id":"ab","a":"A","b":"B","length_km":1,"grade":0,"modes":["walk"],"persons_h":{"walk":60}}],
       "facilities":[{"id":"f","node":"B","opening_min":[[30,60]],"persons_h":60}],
       "demand":[{"origin":"A","facility":"f","mode":"walk","departure_min":0,"count":50},{"origin":"X","facility":"f","mode":"walk","departure_min":0,"count":3}]}
    x=simulate(city,SCENARIOS["baseline"],horizon=60);assert x["totals"]["requested"]==53 and x["totals"]["no_geometric_path"]==3 and x["totals"]["served"]==30
    assert x["totals"]["travel_end"]==5 and x["totals"]["facility_queue_end"]==15
    return x
if __name__=="__main__":print(json.dumps(selftest(),indent=2))
