#!/usr/bin/env python3
"""Independent 365-day civil oracle and display-invariant causal comparisons."""
import argparse,csv,hashlib,json,math
from pathlib import Path
MONTHS=(31,28,31,30,31,30,31,31,30,31,30,31); DAYQ=86400*185
def civil(q,offset):
 day,within=divmod(q+offset*60*185,DAYQ);year,ordinal=divmod(day,365);year+=2301
 month=1
 for n in MONTHS:
  if ordinal<n:break
  ordinal-=n;month+=1
 sec,sub=divmod(within,185);hour,sec=divmod(sec,3600);minute,sec=divmod(sec,60)
 return [year,month,ordinal+1,hour,minute,sec,sub]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def causal_trace(rows):
 return [{k:v for k,v in d.items() if k not in ('viewer_offset_minutes','viewer_civil')} for d in rows]
def causal_ledger(rows):
 return [{k:v for k,v in d.items() if k not in ('viewer_offset_minutes','viewer_civil')} for d in rows]
def read_trace(d):return [json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines()]
def read_ledger(d):return list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'))
def rnd(x):return int(math.copysign(math.floor(abs(float(x))+.5),float(x)))
def audit(d):
 L=read_ledger(d);T=read_trace(d);assert L,d
 origin=int(L[0]['world_q'])-24*int(L[0]['tick']);errors=0
 for row in L:
  t=int(row['tick']);q=int(row['world_q']);vo=int(row['venue_offset_minutes']);viewer=int(row['viewer_offset_minutes'])
  assert q==origin+24*t and row['same_entity_player']=='1' and row['body2_id']==row['player_id'],(d,t)
  assert int(row['player_x_mm'])==rnd(row['body2_x_mm']) and int(row['player_z_mm'])==rnd(row['body2_z_mm']),(d,t)
  assert json.loads(row['venue_civil'])==civil(q,vo) and json.loads(row['viewer_civil'])==civil(q,viewer),(d,t)
 for row in T:
  t=int(row['tick']);cl=row['clock'];q=cl[2];vo=row['venue_offset_minutes'];viewer=row['viewer_offset_minutes']
  assert cl[1]==t and q==origin+24*t and cl[3]==origin and row['same_entity_player'] and row['physical_player_id']==row['bodies'][2]['id'],(d,t)
  assert row['venue_civil']==civil(q,vo) and row['viewer_civil']==civil(q,viewer),(d,t)
 a,b=L[0],L[-1];close=(365*DAYQ-120*60*185)
 return {'profile':d.name,'ledger_rows':len(L),'trace_rows':len(T),'origin_q':origin,'first_world_q':int(a['world_q']),'last_world_q':int(b['world_q']),'venue_first':json.loads(a['venue_civil']),'venue_last':json.loads(b['venue_civil']),'viewer_first':json.loads(a['viewer_civil']),'viewer_last':json.loads(b['viewer_civil']),'venue_year_crossing':int(a['world_q'])<close<=int(b['world_q']),'offsets':[int(a['venue_offset_minutes']),int(a['viewer_offset_minutes'])],'pass':True}
def canonical_task(d):
 q=json.loads((d/'task-stats.json').read_text());return {k:v for k,v in q.items() if k not in ('viewer_offset_minutes','viewer_civil')}
def main():
 p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);p.add_argument('out',type=Path);a=p.parse_args();E=a.evidence
 ds=[d for d in sorted(E.iterdir()) if d.is_dir() and not d.name.startswith('initial') and (d/'render-stats.json').is_file() and (d/'render-ledger.tsv').is_file()]
 rows=[audit(d) for d in ds];groups={}
 for d in ds:
  # canonical trace eliminates viewer display fields only. All causal and event fields retained.
  tr=causal_trace(read_trace(d));key=hashlib.sha256(json.dumps(tr,sort_keys=True,separators=(',',':')).encode()).hexdigest();groups.setdefault(key,[]).append(d)
 checks=[];display=[]
 for group in groups.values():
  r=group[0];L=causal_ledger(read_ledger(r));T=causal_trace(read_trace(r))
  for d in group[1:]:
   assert L==causal_ledger(read_ledger(d)) and T==causal_trace(read_trace(d))
   for f in ('state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','registry.tsv','geometry.json'):
    h=sha(r/f);assert h==sha(d/f),(r.name,d.name,f);checks.append({'reference':r.name,'profile':d.name,'file':f,'sha256':h})
   assert canonical_task(r)==canonical_task(d),(r.name,d.name,'task')
   checks.append({'reference':r.name,'profile':d.name,'file':'canonical-ledger-trace-task','sha256':hashlib.sha256(json.dumps([L,T,canonical_task(r)],sort_keys=True,separators=(',',':')).encode()).hexdigest()})
   mr=json.loads((r/'render-stats.json').read_text());md=json.loads((d/'render-stats.json').read_text())
   if (mr['camera'],mr['detail'])==(md['camera'],md['detail']):
    for f in ('render-first.ppm','render-last.ppm'):
     h=sha(r/f);assert h==sha(d/f),(r.name,d.name,f);checks.append({'reference':r.name,'profile':d.name,'file':f,'sha256':h})
   r0=read_ledger(r)[0];d0=read_ledger(d)[0]
   if r0['viewer_offset_minutes']!=d0['viewer_offset_minutes']:
    assert r0['viewer_civil']!=d0['viewer_civil']
    display.append({'reference':r.name,'profile':d.name,'reference_offset':r0['viewer_offset_minutes'],'profile_offset':d0['viewer_offset_minutes'],'reference_viewer_first':json.loads(r0['viewer_civil']),'profile_viewer_first':json.loads(d0['viewer_civil']),'causal_exact':True})
 result={'profiles':rows,'causal_groups':[[d.name for d in x] for x in groups.values()],'canonical_state_checks':checks,'viewer_display_pairs':display,'formula':'q=origin+24*tick; local=(q+offset_minutes*60*185), 365-day nonleap year starting2301','ledger_rows':sum(x['ledger_rows'] for x in rows),'trace_rows':sum(x['trace_rows'] for x in rows)}
 a.out.write_text(json.dumps(result,indent=2)+'\n')
 print('profiles',len(rows),'ledger/trace',result['ledger_rows'],result['trace_rows'],'checks',len(checks),'viewer',len(display))
if __name__=='__main__':main()
