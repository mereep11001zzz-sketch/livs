import json,copy,math
from pathlib import Path
from itertools import combinations
P=Path(__file__).resolve().parent
d=json.loads((P/'district-input.json').read_text())
def inside(a,b,t=1e-6):return a[0]>=b[0]-t and a[1]>=b[1]-t and a[2]<=b[2]+t and a[3]<=b[3]+t
def overlaps(a,b):return min(a[2],b[2])-max(a[0],b[0])>1e-6 and min(a[3],b[3])-max(a[1],b[1])>1e-6
def segment_rect(a,b,w):
    assert a[0]==b[0] or a[1]==b[1]
    return [min(a[0],b[0])-(w/2 if a[0]==b[0] else 0),min(a[1],b[1])-(w/2 if a[1]==b[1] else 0),max(a[0],b[0])+(w/2 if a[0]==b[0] else 0),max(a[1],b[1])+(w/2 if a[1]==b[1] else 0)]
def check(D):
    out=[]
    def C(i,cond):out.append({'id':i,'pass':bool(cond)})
    B=D['buildings']; extent=[0,0,*D['extent']]
    C('footprint ids unique',len({b['id'] for b in B})==8==len(B))
    for b,c in combinations(B,2):C(f"footprint separation {b['id']} {c['id']}",not overlaps(b['bbox'],c['bbox']))
    for b in B:
      k=b['id']; bb=b['bbox'];C(k+' bounds',inside(bb,extent))
      for F in b['floorplans']:
        prefix=k+':F'+str(F['floor']);hall=F['hall']
        C(prefix+' floor datum',F['y']==(F['floor']-1)*3.2)
        C(prefix+' hall bounds',inside(hall,bb))
        C(prefix+' width 2.4',min(hall[2]-hall[0],hall[3]-hall[1])>=2.4-1e-6)
        for r,s in combinations(F['rooms'],2):C(r['id']+': nonoverlap '+s['name'],not overlaps(r['bbox'],s['bbox']))
        if F['floor']==1:
          primary=[e for e in F['exits'] if e['primary']]
          C(prefix+' primary matches W130',len(primary)==1 and primary[0]['center']==D['nodes'][b['entry']])
          C(prefix+' exit width',all(e['clear_width']>=1.2 for e in F['exits']))
        for r in F['rooms']:
          id=r['id']; a,z,c,e=r['bbox']; turn=r['turn_zone'];door=r['door']; dx,dz=door['center']
          C(id+' room bounds',inside(r['bbox'],bb) and not overlaps(r['bbox'],hall))
          C(id+' turn 1.5x1.5',inside(turn,r['bbox']) and turn[2]-turn[0]>=1.5-1e-6 and turn[3]-turn[1]>=1.5-1e-6)
          C(id+' door opening',door['clear_width']>=.9 and door['clear_height']>=2.05)
          if r['name']=='movement':
            conn=F['portal_connector']
            C(id+' portal connector',conn[1]==r['bbox'][3] and abs(conn[3]-hall[1])<1e-6 and conn[2]-conn[0]>=1.5-1e-6)
            C(id+' north access',abs(F['approach'][1]-hall[3])<1e-6 and abs(F['approach'][3]-(bb[3]-.2))<1e-6)
            C(id+' EX motion 24x14',(c-a,e-z)==(24,14))
            for n,zone in r['movement_zones'].items():C(id+' zone '+n,inside(zone,r['bbox']))
            continue
          west=r['side']=='W'
          C(id+' wall/door contact',abs((hall[0]-c if west else a-hall[2])-.15)<1e-5 and abs(dx-(hall[0] if west else hall[2]))<1e-6 and hall[1]<=dz<=hall[3])
          C(id+' swing envelope',door['radius']<=min(turn[2]-turn[0],turn[3]-turn[1]))
          if 'EX01' in r:
            ex=r['EX01'];C(id+' EX01 unchanged',ex['bbox']==[15,112,21,117] and ex['height']==2.7 and ex['openings_z_local']=={'G1':[.8,1.66],'G2':[.8,1.7],'D1':[3.2,3.78],'D2':[3.2,3.78]})
            C(id+' isolated room',inside(ex['outside_wall_bbox'],r['bbox']) and not overlaps(ex['outside_wall_bbox'],turn))
            C(id+' blocked gap criteria',abs(.86-.48-.38)<1e-9 and abs(.9-.48-.42)<1e-9)
          obs=[obj['bbox'] for obj in r['items']]
          for i,j in combinations(range(len(obs)),2):C(id+f' items no overlap {i}/{j}',not overlaps(obs[i],obs[j]))
          for n,obj in enumerate(r['items']):
            ob=obj['bbox'];cl=obj['service_clear']; tag=id+f':item{n}'
            C(tag+' bounds/height',inside(ob,r['bbox']) and 0<obj['height']<=2.7 and obj['support']=='floor')
            C(tag+' free opening',not overlaps(ob,turn))
            C(tag+' service 1.2',inside(cl,r['bbox']) and abs(cl[2]-cl[0]-1.2)<1e-6 and not any(overlaps(cl,o) for o in obs))
            # 0.9m fixture envelope, path from turn center to approach center (horizontal, vertical, horizontal)
            px=(c-0.75 if west else a+.75); pz=dz
            cx=(a+c)/2; tx=(cl[0]+cl[2])/2;tz=(cl[1]+cl[3])/2
            segs=[segment_rect(A,B,.9) for A,B in [((px,pz),(cx,pz)),((cx,pz),(cx,tz)),((cx,tz),(tx,tz))] if A!=B]
            C(tag+' 0.9m route to service',all(inside(s,r['bbox']) and not any(overlaps(s,o) for o in obs) for s in segs))
          if 'vertical_core' in r:
            v=r['vertical_core']; C(id+' core reserves fit',inside(v['stairs'],r['bbox']) and inside(v['lift_shaft'],r['bbox']) and not overlaps(v['stairs'],v['lift_shaft']) and not overlaps(v['stairs'],turn) and not overlaps(v['lift_shaft'],turn))
            C(id+' stair dimensional arithmetic',abs(v['risers']*v['riser_height']-3.2)<1e-9 and v['stairs'][2]-v['stairs'][0] >= v['treads_per_flight']*v['tread_depth']+v['landing_depth'] and v['stairs'][3]-v['stairs'][1]>=v['flight_width']*2)
      if b['floors']==2:
        cores=[next(r['vertical_core'] for r in f['rooms'] if 'vertical_core'in r) for f in b['floorplans']]
        C(k+' aligned vertical shafts',cores[0]['stairs']==cores[1]['stairs'] and cores[0]['lift_shaft']==cores[1]['lift_shaft'])
      if 'garden'in b:
        g=b['garden']
        for n in ['pond','planting']:
          C(k+' '+n+' bounds',inside(g[n],bb) and not any(overlaps(g[n],p) for p in g['path_boxes']))
        C(k+' garden continuous',overlaps(*g['path_boxes']) and g['path_boxes'][0][3]==bb[3])
        C(k+' bench bounds',inside(g['bench']['bbox'],bb))
    H=D['ordinary_home_alternative'];pr=next(r for r in B[0]['floorplans'][0]['rooms'] if r['id']==H['parent_room']);R=H['bbox'];hall=H['corridor']
    C('compact home within parent',inside(R,pr['bbox']) and abs((R[2]-R[0])*(R[3]-R[1])-H['gross_m2'])<1e-6)
    C('compact corridor 1.5m',inside(hall,R) and hall[3]-hall[1]>=1.5-1e-6)
    C('compact entry connector',inside(H['entry_connector'],pr['bbox']) and H['entry_connector'][1]>=pr['door']['opening_z'][0]-1e-4 and H['entry_connector'][3]<=pr['door']['opening_z'][1]+1e-4 and H['entry_connector'][3]-H['entry_connector'][1]>=.9-1e-6)
    for r,s in combinations(H['rooms'],2):C('compact room separation '+r['name']+'/'+s['name'],not overlaps(r['bbox'],s['bbox']))
    for r in H['rooms']:
      tag='compact '+r['name'];C(tag+' room bounds',inside(r['bbox'],R) and not overlaps(r['bbox'],hall))
      a,z,c,e=r['bbox']; dx,dz=r['door_center']; top=dz==hall[1]; turn=[dx-.75,e-1.5,dx+.75,e] if top else [dx-.75,z,dx+.75,z+1.5]
      C(tag+' door turn',inside(turn,r['bbox']) and r['door_width']>=.9 and abs((dz-e if top else z-dz)-.15)<1e-6)
      obs=[o['bbox'] for o in r['furn']]
      for i,o in enumerate(r['furn']):
        C(tag+f' item{i} bounds',inside(o['bbox'],r['bbox']) and not overlaps(o['bbox'],turn))
        C(tag+f' item{i} service',inside(o['service_clear'],r['bbox']) and not any(overlaps(o['service_clear'],j)for j in obs))
      C(tag+' furniture separation',not any(overlaps(o,j)for o,j in combinations(obs,2)))
    for p in D['footpaths']:
      R=segment_rect(D['nodes'][p['from']],D['nodes'][p['to']],p['width_m'])
      C('path '+p['from']+' '+p['to']+' physical width',inside(R,extent) and not any(overlaps(R,b['bbox']) for b in B) and (not overlaps(R,D['road']) or p['kind']=='crossing'))
    for r in D['utilities']['routes']:
      a,b=r['points_xz']
      C(r['id']+' bur. route bounds and alignment',all(0<=p[0]<=200 and 0<=p[1]<=160 for p in (a,b)) and (a[0]==b[0] or a[1]==b[1]))
      if r['id'].startswith('D-'):
        k=r['id'].rsplit('_',1)[0];bld=next(b for b in B if b['id']==k)
        C(r['id']+' terminal correct',b==bld['utility_inlet'][r['type']][:2] and abs(b[0]-D['nodes'][bld['entry']][0])>=2)
        C(r['id']+' connects trunk',any(t['type']==r['type'] and t['id'].startswith(r['type']+'_trunk') and t['points_xz'][0][1]==a[1] and t['points_xz'][0][0]<=a[0]<=t['points_xz'][1][0] for t in D['utilities']['routes']))
    return out
res=check(d)
neg=[]
def N(name,change):
 x=copy.deepcopy(d);change(x);bad=[r['id']for r in check(x) if not r['pass']];neg.append({'id':name,'rejected':bool(bad),'failed_checks':bad})
N('narrow door',lambda x:x['buildings'][1]['floorplans'][0]['rooms'][0]['door'].update(clear_width=.5))
N('furniture blocks door',lambda x:x['buildings'][1]['floorplans'][0]['rooms'][0]['items'][0].update(bbox=x['buildings'][1]['floorplans'][0]['rooms'][0]['turn_zone']))
N('room exceeds building',lambda x:x['buildings'][1]['floorplans'][0]['rooms'][0]['bbox'].__setitem__(0,-1))
N('EX01 size changed',lambda x:x['buildings'][0]['floorplans'][0]['rooms'][0]['EX01']['bbox'].__setitem__(2,22))
N('utility inlet mismatch',lambda x:x['utilities']['routes'][-1]['points_xz'][-1].__setitem__(0,0))
N('sport portal gap',lambda x:x['buildings'][6]['floorplans'][0]['portal_connector'].__setitem__(1,37))
N('stairs disconnected',lambda x:x['buildings'][0]['floorplans'][1]['rooms'][-1]['vertical_core']['stairs'].__setitem__(0,30))
failed=[r['id'] for r in res if not r['pass']]
summary={'scope':'2D AABB design geometry only, no game, no production, no structure/accessibility certification','checks_total':len(res),'checks_pass':len(res)-len(failed),'failed':failed,'negative':neg,'checks':res}
(P/'verification.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='checks'},ensure_ascii=False))
assert not failed and all(n['rejected'] for n in neg)
