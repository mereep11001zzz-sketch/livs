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
    # Cost estimates are historical mean wait, never added to motion durations.
    penalty=sc.get('historic_edge_penalty_ticks',{})
    avoid_sc={pf:defaultdict(list,{node:[(nb,dur,eid) for nb,dur,eid in links if not any(a<edges[eid].get('lift_opening_min',[0,1440])[1] and b>edges[eid].get('lift_opening_min',[0,1440])[0] for a,b in edges[eid].get('shutdown_windows_min',[]))] for node,links in g.items()}) for pf,g in gs.items()} if sc.get('announced_outage_advice') else None
    weighted={pf:defaultdict(list,{node:[(nb,dur+penalty.get(eid,0),eid) for nb,dur,eid in links] for node,links in g.items()}) for pf,g in gs.items()} if penalty else gs
    phys={pf:{eid:dur for links in g.values() for nb,dur,eid in links} for pf,g in gs.items()}
    choice_switches=[];J=[];dep=defaultdict(list);transit=defaultdict(list);due=defaultdict(list)
    legq=defaultdict(deque);enterq=defaultdict(deque);exitq=defaultdict(deque);activity=defaultdict(int)
    result=defaultdict(int);by_role=defaultdict(lambda:defaultdict(int));by_mode=defaultdict(lambda:defaultdict(int));by_profile=defaultdict(lambda:defaultdict(int));by_cohort=defaultdict(lambda:defaultdict(int));rcache={}
    staff_active=defaultdict(dict);staff_events=[];staff_due=defaultdict(list);staff_gate_tick=defaultdict(int);staff_gate_fail=defaultdict(int);utility_gate_fail=defaultdict(int);service_gate_tick=defaultdict(int);public_service_interruption_person_ticks=defaultdict(int);staff_summary=defaultdict(lambda:defaultdict(int));station_credit=defaultdict(int);station_wait=defaultdict(int);dock_reserved=defaultdict(int);dock_peak=defaultdict(int);station_events=[];station_passed=defaultdict(int);station_peak_tick=defaultdict(int);station_cap={}
    hourly=[];lift_departures=defaultdict(int);lift_load=defaultdict(int);lift_max_board=defaultdict(int);lift_wait=defaultdict(int);lift_peakqueue=defaultdict(int);lift_events=[];indoor_credit=defaultdict(int);indoor_moves=defaultdict(int);indoor_events=[];ground_stepfree=defaultdict(int);ground_stepfree_peak=defaultdict(int);loads=defaultdict(int);edge_wait=defaultdict(int);occupancy=defaultdict(int);peakoccupancy=defaultdict(int);max_edgeq=max_facq=0
    def inc(j,k,c):
        result[k]+=c;by_role[j['role']][k]+=c;by_mode[j['mode']][k]+=c;by_profile[j['profile']][k]+=c;by_cohort[j['cohort_id']][k]+=c
    def path(m,a,b):
        k=(m,a,b)
        if k not in rcache:
            q,cost=shortest(weighted[m],a,b)
            if avoid_sc is not None and q is not None:
                alternative,alternate_cost=shortest(avoid_sc[m],a,b)
                if alternative is not None and alternate_cost <= cost+360:
                    q,cost=alternative,alternate_cost
            if q is not None and penalty:
                q=[(eid,phys[m][eid]) for eid,_ in q]
                cost=sum(d for _,d in q)
            rcache[k]=(q,cost)
        return rcache[k][0]
    for ep in city['episodes']:
        role=ep['role'];fixed_fac=fac[ep.get('facility_id',role)];r=ep['origin_zone'];z=fixed_fac['node']
        assert r in nodes and z in nodes
        sf=sc.get('stepfree_pct',0)
        counts=ep.get('profile_counts',split_count(ep['persons'],(100-sf,sf)))
        for profile,count in zip(['ordinary','stepfree'],counts):
            m='walk'
            if not count:continue
            f=fixed_fac;z=f['node']
            if sc.get('same_role_fallback') and (f['persons_h']==0 or f['concurrent']==0 or path(profile,r,z) is None):
                viable=[]
                for q in fac.values():
                    if q.get('role',q['id'])!=role or q['persons_h']<=0 or q['concurrent']==0:continue
                    qpath=path(profile,r,q['node'])
                    if qpath is not None:viable.append((sum(x[1] for x in qpath),q['id'],q))
                if viable:
                    f=min(viable,key=lambda x:(x[0],x[1]))[2];z=f['node']
                    if f['id']!=fixed_fac['id']:choice_switches.append(dict(cohort_id=ep['cohort_id'],profile=profile,role=role,from_facility=fixed_fac['id'],to_facility=f['id'],persons=count))
            j=dict(ep,facility_id=f['id'],mode=m,profile=profile,paths=[path(profile,r,z),path(profile,z,r)],count=count);i=len(J);J.append(j)
            inc(j,'requested_tours',count)
            if j['paths'][0] is None:inc(j,'out_no_path',count);continue
            if ep.get('staff'):
                assert count==1
                h0=ep['depart_min']*TICKS
                dep[h0].append((i,1,0,0,h0,h0));continue
            h0=ep['departure_hour']*720
            for off in range(720):
                c=count*(off+1)//720-count*off//720
                if c:dep[h0+off].append((i,c,0,0,h0+off,h0+off))
    def advance(b,t):
        i,c,leg,idx,t0,tq=b;j=J[i];p=j['paths'][leg]
        if idx==len(p):
            if leg==0 and j.get('staff'):
                assert c==1
                fid=j['facility_id'];end=j['shift_end_min']*TICKS
                inc(j,'out_admitted',1);inc(j,'out_travel_person_ticks',t-t0)
                activity[fid]+=1
                staff_events.append(dict(worker_id=j['worker_id'],facility_id=fid,tick=t,kind='arrive',skill=j['skill'],profile=j['profile']))
                if t<end:
                    staff_active[fid][i]=j;staff_due[end].append(i)
                    staff_summary[fid]['arrived_before_duty_end']+=1
                    for a,b in j['work_min']:
                        staff_summary[fid]['worked_ticks']+=max(0,b*TICKS-max(t,a*TICKS))
                else:staff_due[t+1].append(i);staff_summary[fid]['late_after_duty']+=1
            elif leg==0:enterq[j['facility_id']].append((i,c,leg,idx,t0,t))
            else:inc(j,'home_returned',c);inc(j,'return_travel_person_ticks',c*(t-t0))
        else:legq[(p[idx][0],j['mode'])].append((i,c,leg,idx,t0,t))
    for t in range(horizon):
        for b in transit.pop(t,[]):advance(b,t)
        for b in dep.pop(t,[]):advance(b,t)
        for i in staff_due.pop(t,[]):
            j=J[i];fid=j['facility_id'];staff_active[fid].pop(i,None);activity[fid]-=1
            staff_events.append(dict(worker_id=j['worker_id'],facility_id=fid,tick=t,kind='depart',skill=j['skill'],profile=j['profile']))
            inc(j,'return_departed',1)
            if j['paths'][1] is None:inc(j,'return_no_path',1)
            else:advance((i,1,1,0,t,t),t)
        for b in due.pop(t,[]):
            i,c,orig_t0=b;exitq[J[i]['facility_id']].append((i,c,orig_t0,t))
        station_cap={}
        for k,q in legq.items():
            e,m=k;edge=edges[e]
            if edge.get('access_class')=='lift':
                # A single cabin departs A and B alternately, with fixed per-direction headway.
                # No simultaneous boarding at opposite ends; one shared cabin capacity.
                hd=edge['lift_direction_headway_ticks'];half=hd//2
                assert hd%2==0 and edge['lift_travel_ticks']<=half and half>0
                open0,close0=edge.get('lift_opening_min',[0,1440]);phase=(t-open0*TICKS)%hd
                lift_peakqueue[e]=max(lift_peakqueue[e],sum(b[1] for b in q))
                if phase not in (0,half) or not open0*TICKS<=t<close0*TICKS or t+edge['lift_travel_ticks']>close0*TICKS:continue
                if any(x*TICKS<t+edge['lift_travel_ticks'] and t<y*TICKS for x,y in sc.get('lift_shutdown_windows_min',[])+edge.get('shutdown_windows_min',[])):continue
                origin=edge['a'] if phase==0 else edge['b']
                cap=max(0,floor(edge['lift_cabin_capacity']*sc.get('lift_capacity_factor',sc['edge_capacity'])))
                boarded=0;retained=deque()
                # Each direction preserves FIFO; opposite-direction passengers wait for the cabin.
                while q:
                    i,c,leg,idx,t0,tq=q.popleft()
                    j=J[i];p=j['paths'][leg];u=j['origin_zone'] if leg==0 else fac[j['facility_id']]['node']
                    for prior_eid,_ in p[:idx]:
                        prev=edges[prior_eid];assert u in (prev['a'],prev['b'])
                        u=prev['b'] if u==prev['a'] else prev['a']
                    assert u in (edge['a'],edge['b'])
                    take=min(c,cap) if u==origin else 0;cap-=take;boarded+=take
                    if take and edge.get('dock_capacity'):
                        dock_reserved[u]-=take;assert dock_reserved[u]>=0
                        station_events.append(dict(tick=t,edge=e,dock=u,kind='board',people=take,reserved=dock_reserved[u]))

                    if c>take:retained.append((i,c-take,leg,idx,t0,tq))
                    if take:
                        dur=edge['lift_travel_ticks']
                        transit[t+dur].append((i,take,leg,idx+1,t0,t))
                        loads[k]+=take;edge_wait[k]+=take*(t-tq);lift_load[e]+=take;lift_wait[e]+=take*(t-tq)
                q.extend(retained)
                if boarded:
                    lift_departures[e]+=1;lift_max_board[e]=max(lift_max_board[e],boarded)
                    lift_events.append(dict(edge=e,departure_tick=t,from_node=origin,boarded=boarded,arrival_tick=t+edge['lift_travel_ticks']))
                    assert boarded<=floor(edge['lift_cabin_capacity']*sc.get('lift_capacity_factor',sc['edge_capacity']))
                continue
            rate=edge.get('persons_h',{}).get(m,MODES[m]['persons_h'])*sc['edge_capacity'];cap=cap_tick(rate,t)
            while cap and q:
                station=edge.get('station_id')
                dock=edge.get('dock_node')
                qi=0
                if station:
                    # Alighting passengers have priority and must not wait behind an incoming dock reservation.
                    qi=next((a for a,b in enumerate(q) if b[3]>0 and edges[J[b[0]]['paths'][b[2]][b[3]-1][0]].get('access_class')=='lift'),0)
                i,c,leg,idx,t0,tq=q[qi];take=min(c,cap)
                if station:
                    if station not in station_cap:station_cap[station]=cap_tick(edge['station_persons_h'],t)
                    take=min(take,station_cap[station])
                    # Reserve a dock queue slot before connector movement toward lift.
                    p=J[i]['paths'][leg];entering=(idx+1<len(p) and edges[p[idx+1][0]].get('access_class')=='lift')
                    if entering:
                        take=min(take,max(0,edge['dock_capacity']-dock_reserved[dock]))
                    if take==0:
                        station_wait[station]+=c
                        break
                    station_cap[station]-=take;station_passed[station]+=take
                    station_peak_tick[station]=max(station_peak_tick[station],cap_tick(edge['station_persons_h'],t)-station_cap[station])
                    if entering:
                        dock_reserved[dock]+=take;dock_peak[dock]=max(dock_peak[dock],dock_reserved[dock])
                        station_events.append(dict(tick=t,edge=e,dock=dock,kind='reserve',people=take,reserved=dock_reserved[dock]))
                cap-=take
                if c==take:del q[qi]
                else:q[qi]=(i,c-take,leg,idx,t0,tq)
                dur=J[i]['paths'][leg][idx][1];transit[t+dur].append((i,take,leg,idx+1,t0,t))
                loads[k]+=take;edge_wait[k]+=take*(t-tq)
        for fid,f in fac.items():
            role=f.get('role',fid)
            cap=cap_tick(f['persons_h']*sc['facility_capacity'],t)
            use_indoor=bool(sc.get('indoor_lift_batch') and f.get('interior_lift'))
            if use_indoor:
                ql=f['interior_lift'];limit=ql['cabin_capacity']
                indoor_credit[fid]=min(limit,indoor_credit[fid]+cap)
                cap=indoor_credit[fid] if t%ql['cycle_ticks']==0 else 0
            cap_start=cap
            use_ground=bool(sc.get('indoor_lift_outage') and f.get('interior_lift'))
            # Exit priority frees seats and uses same doorway throughput.
            q=exitq[fid]
            while cap and q:
                i,c,t0,tq=q[0];take=min(c,cap);cap-=take;j=J[i]
                if c==take:q.popleft()
                else:q[0]=(i,c-take,t0,tq)
                if role!='TRANSIT':occupancy[fid]-=take
                if use_ground and j['profile']=='stepfree':
                    ground_stepfree[fid]-=take;assert ground_stepfree[fid]>=0
                activity[fid]-=take;assert activity[fid]>=0 and occupancy[fid]>=0
                inc(j,'return_departed',take);inc(j,'return_gate_wait_person_ticks',take*(t-tq))
                if j['paths'][1] is None:inc(j,'return_no_path',take)
                else:advance((i,take,1,0,t,t),t)
            if use_indoor:
                took=cap_start-cap;indoor_credit[fid]-=took;indoor_moves[fid]+=took
                if took:indoor_events.append(dict(facility_id=fid,tick=t,kind='exit',people=took))
            if f['persons_h']<=0 or f.get('concurrent')==0:continue
            if not any(a*TICKS<=t<b*TICKS for a,b in f['opening_min']):continue
            requirements=f.get('staff_requirements')
            if requirements is not None:
                skills=defaultdict(int)
                for w in staff_active[fid].values():
                    if any(a*TICKS<=t<b*TICKS for a,b in w['work_min']):skills[w['skill']]+=1
                ok=all(skills[skill]>=n for skill,n in requirements.items())
                if not ok:
                    public_service_interruption_person_ticks[fid]+=occupancy[fid]
                    staff_gate_fail[fid]+=1
                    continue
                staff_gate_tick[fid]+=1
            if f.get('utility_windows') is not None and not any(a*TICKS<=t<b*TICKS for a,b in f['utility_windows']):
                utility_gate_fail[fid]+=1;public_service_interruption_person_ticks[fid]+=occupancy[fid];continue
            service_gate_tick[fid]+=1
            q=enterq[fid]
            cmax=f.get('concurrent')
            if cmax is not None:cap=min(cap,max(0,floor(cmax*sc['facility_capacity'])-occupancy[fid]))
            eligible_start=cap
            while cap and q:
                qi=0
                if use_ground and J[q[0][0]]['profile']=='stepfree' and ground_stepfree[fid]>=f['interior_lift']['ground_floor_slots']:
                    # Ground desks full: don't block an ordinary user able to use stairs.
                    qi=next((i for i,b in enumerate(q) if J[b[0]]['profile']=='ordinary'),-1)
                    if qi<0:break
                i,c,leg,idx,t0,tq=q[qi];j=J[i]
                take=min(c,cap)
                if use_ground and j['profile']=='stepfree':take=min(take,f['interior_lift']['ground_floor_slots']-ground_stepfree[fid])
                assert take>0;cap-=take
                if c==take:del q[qi]
                else:q[qi]=(i,c-take,leg,idx,t0,tq)
                if use_ground and j['profile']=='stepfree':
                    ground_stepfree[fid]+=take;ground_stepfree_peak[fid]=max(ground_stepfree_peak[fid],ground_stepfree[fid])
                    assert ground_stepfree[fid]<=f['interior_lift']['ground_floor_slots']
                inc(j,'out_admitted',take);inc(j,'out_travel_person_ticks',take*(tq-t0));inc(j,'facility_wait_person_ticks',take*(t-tq))
                activity[fid]+=take
                if role!='TRANSIT':occupancy[fid]+=take
                peakoccupancy[fid]=max(peakoccupancy[fid],occupancy[fid])
                if cmax is not None:assert occupancy[fid]<=floor(cmax*sc['facility_capacity'])
                planned=j['return_departure_hour']*720+t0%720
                ret=max(t+max(1,MIN_DWELL[role]*TICKS),planned);due[ret].append((i,take,t0))
                if ret>planned:inc(j,'returns_delayed_by_activity',take)
            if use_indoor:
                took=eligible_start-cap;indoor_credit[fid]-=took;indoor_moves[fid]+=took
                if took:indoor_events.append(dict(facility_id=fid,tick=t,kind='entry',people=took))
                assert indoor_credit[fid]>=0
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
    for ids in staff_due.values():
        for i in ids:inc(J[i],'activity_end',1)
    for q in due.values():
        for i,c,*_ in q:inc(J[i],'activity_end',c)
    outcats=['out_admitted','out_no_path','out_edge_queue','out_travel_end','out_facility_queue']
    retcats=['home_returned','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end']
    for d in [result,*by_role.values(),*by_mode.values(),*by_profile.values(),*by_cohort.values()]:
        assert d['requested_tours']==sum(d[k] for k in outcats)
        assert d['out_admitted']==sum(d[k] for k in retcats)
        assert d['home_returned']<=d['return_departed']<=d['out_admitted']
    assert sum(activity.values())==result['activity_end']+result['return_gate_queue']
    for e in lift_load:
        assert lift_load[e]==sum(q['boarded'] for q in lift_events if q['edge']==e)
        assert lift_load[e]==loads[e,'walk']
    staff_ids={j['cohort_id']:j['worker_id'] for j in J if j.get('staff')}
    return {'station_events':station_events,'dock_peak':dict(dock_peak),'dock_reserved_end':dict(dock_reserved),'station_wait_ticks_proxy':dict(station_wait),'station_passed':dict(station_passed),'station_peak_tick':dict(station_peak_tick),'staff_events':staff_events,'public_service_interruption_person_ticks':dict(public_service_interruption_person_ticks),'service_gate_ticks':dict(service_gate_tick),'staff_gate_ticks':dict(staff_gate_tick),'staff_gate_fail_ticks':dict(staff_gate_fail),'utility_gate_fail_ticks':dict(utility_gate_fail),'staff_summary':{k:dict(v) for k,v in staff_summary.items()},'staff_outcomes':{wid:dict(by_cohort[cid]) for cid,wid in staff_ids.items()},'choice_switches':choice_switches,'ground_stepfree_peak':dict(ground_stepfree_peak),'indoor_lift_events':indoor_events,'indoor_lift_moves':dict(indoor_moves),'lift_service':{e:dict(boardings=lift_load[e],departures_with_passengers=lift_departures[e],peak_boarded=lift_max_board[e],wait_person_ticks=lift_wait[e],peak_queue=lift_peakqueue[e]) for e in lift_peakqueue},'lift_events':lift_events,'totals':dict(result),'by_role':{k:dict(v) for k,v in by_role.items()},'by_mode':{k:dict(v) for k,v in by_mode.items()},'by_profile':{k:dict(v) for k,v in by_profile.items()},'by_cohort':{k:dict(v) for k,v in by_cohort.items()},'hourly':hourly,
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
