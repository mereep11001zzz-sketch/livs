"""Cross-track handoff of runnable artifacts (read-only SQLite/GLB data); no authority inference."""
import json,sqlite3,hashlib,math,copy
from fractions import Fraction
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;W=P.parent;R=P.parents[1]/'parallel-r04'
J=lambda p:json.loads(p.read_text());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tests=[]
def ck(n,g,e):
 if isinstance(g,np.generic):g=g.item()
 if isinstance(e,np.generic):e=e.item()
 tests.append(dict(name=n,observed=g,expected=e,passed=bool(g==e)));assert g==e,n
A=J(W/'climate/TRACK-SUMMARY.json');B=J(W/'supply/TRACK-SUMMARY.json');C=J(W/'representative/TRACK-SUMMARY.json');D=J(W/'contract/TRACK-SUMMARY.json')
ck('prior originals retained',J(P/'PRIOR-LOCK.json')['originals'],1010)
ck('no weather',A['global_qualified'],False);ck('no F06',A['f06_qualified_rows_produced'],0);ck('no actual water',B['actual_new_water_m3'],0)
ck('no body execution',C['actual_body_actions'],0);ck('no body timing',C['actual_action_time_measured'],False);ck('no LIVS body measured',C['measured_LIVS_input_count'],0)
ck('local persisted authority fixture',D['persisted_sqlite_fixture'],True);ck('no production reference',D['actual_production_resolved'],0)
ck('49 persisted reference types',D['nonself_persisted_fixture_resolved'],49)
# Actual numpy candidate and metadata. Only shallow-water depth area, never atmosphere or runoff.
meta=J(W/'climate/IMPLEMENTATION-INPUT.json');state=W/'climate'/meta['state_file']
ck('new candidate npz hash',H(state),meta['state_sha256'])
ck('weather qualification',meta['qualification'],'DIAGNOSTIC_ONLY')
ck('F06 not authorized',meta['allow_as_F06'],False)
ck('depth not pressure',meta['depth_is_atmospheric_pressure'],False)
with np.load(state) as z:
 n=meta['cells'];ck('distinct cell identities',sorted(z['cell_index'].tolist()),list(range(n)))
 ck('edge unique',len(set(zip(z['edge_a'],z['edge_b']))),meta['edges'])
 ck('edge array bound',all(0<=i<n for i in np.r_[z['edge_a'],z['edge_b']]),True)
 ck('positive area/depth',bool(np.all(z['area_m2']>0) and np.all(z['depth_m']>0)),True)
 ck('sphere area',abs(z['area_m2'].sum()-4*math.pi*meta['radius_m']**2)/(4*math.pi*meta['radius_m']**2)<1e-10,True)
 ck('tangent velocity',float(np.max(abs(np.sum(z['center_unit']*z['tangent_velocity_cartesian_m_s'],axis=1))))<1e-9,True)
 ck('all state finite',all(np.isfinite(z[k]).all() for k in z.files),True)
 ck('mass depth area numeric',abs(z['area_m2']@(z['depth_m']-z['initial_depth_m']))/abs(z['area_m2']@z['initial_depth_m'])<1e-12,True)
 ck('actual pressure absent','pressure' not in z.files,True)
water=J(W/'supply/SOURCE-TO-SUPPLY.json');ck('source count',len(water),60)
ids=set()
for r in water:
 k=(r['source_id'],r['source_month'],r['world_year']);name='|'.join(map(str,k))
 ck(name+' unique',k not in ids,True);ids.add(k)
 ck(name+' calendar/unit',[r['calendar'],r['unit']],['365-day','m3/world_month'])
 ck(name+' actual supply gate',[r['qualified_source'],r['actual_eligible_m3'],r['actual_supply']],[False,0,False])
 ck(name+' unavailable forcing', 'qualified_forcing' in r['missing_evidence'],True)
 ck(name+' finite volume',math.isfinite(r['candidate_runoff_m3']) and r['candidate_runoff_m3']>=0,True)
# Scene part identity matches direct persisted authority/command records. DB opened immutable read-only.
M=J(P/'SCENE-INPUT.json');G=J(W/'contract/REPRESENTATIVE-INPUT.json');measure=J(W/'representative/MEASUREMENT-CONTRACT.json')
ck('scene input source same',M['source_sha256'],G['source_sha256']['representative/r01-input.json'])
ck('GLB alternatives',sorted(v['variant_id'] for v in M['variants']),sorted(G['layouts']))
ck('measurement no actual count',measure['measured_LIVS_input_count'],0)
joined=[]
for v in M['variants']:
 name=v['variant_id'];seat={r['actor']:r['entity_id'] for r in v['seat_groups']}
 ck(name+' GLB hash exact',H(P/v['file']),v['sha256']);ck(name+' scene IDs equal ledger fixture IDs',seat,G['layouts'][name])
 db=W/'contract'/(name+'.sqlite')
 c=sqlite3.connect('file:'+str(db.resolve())+'?mode=ro&immutable=1',uri=True)
 ck(name+' integrity',c.execute('pragma integrity_check').fetchone()[0],'ok')
 ck(name+' 63 issued rows',c.execute('select count(*) from issues').fetchone()[0],63)
 actual=dict(c.execute('select actor,seat from authority'))
 ck(name+' actual persisted authority IDs',actual,seat)
 conf={k:json.loads(v) for k,v in c.execute('select k,v from config')}
 ck(name+' no production',[conf['mode'],conf['production_authorization']],['synthetic-only',False])
 ck(name+' exact layout',conf['layout'],name)
 journal=c.execute('select seq,cmd_id,command,result from event order by seq').fetchall()
 ck(name+' six events',[x[0] for x in journal],list(range(1,7)))
 for seq,cid,cmd,res in journal:
  q=json.loads(cmd);r=json.loads(res);tag=f'{name}:{seq}'
  ck(tag+' actor/seat binding',q['seat'],seat[q['actor']])
  p=G['plans'][q['actor']]
  ck(tag+' world window',p['scheduled_start_world_us']<=q['world_us']<=p['scheduled_end_world_us'],True)
  ck(tag+' synthetic only',q['production_authorization'] is False and q['actual_gameplay'] is False and r['actual_gameplay'] is False and r['production_authorization'] is False,True)
  ck(tag+' not a measured body',q['evidence']['scope'],'synthetic-only')
  ck(tag+' not physical consumption',q['evidence']['food'],'fixture:stock-issued')
  ck(tag+' receipt exists',c.execute('select count(*) from receipt where cmd_id=? and event_seq=?',(cid,seq)).fetchone()[0],1)
 ck(name+' remaining synthetic stock',c.execute('select remaining from stock').fetchone()[0],1)
 ck(name+' exactly two synthetic complete',c.execute("select count(*) from state where status='COMPLETED'").fetchone()[0],2)
 ck(name+' no synthetic authority transfer to live',conf['world'].startswith('fixture:'),True)
 c.close()
 joined.append({'variant':name,'glb_sha256':v['sha256'],'part_count':v['part_count'],'seat_authority':seat,'fixture_db_logical_sha256':H(W/'contract'/(name+'-ledger.json')),'actual_body':False,'actual_gameplay':False,'synthetic_events':len(journal)})
# World time remains separate from physical action time; never mark elapsed as a measurement.
p=G['plans'];ck('15 world minutes budget',float(Fraction(15*60*37,288)),115.625)
for k,r in p.items():
 ck(k+' planned actual false',[r['actual_execution'],r['actual_body_seconds'],r['actual_consumption']],[False,None,None])
 ck(k+' planned duration',r['physical_time_budget_real_seconds']['decimal'],115.625)
out={'scope':'actual read-only DB and candidate scene/physical inputs, not coupled gameplay','candidate_seats':6,'candidate_water_rows':len(water),'candidate_shallow_water_cells':meta['cells'],'rows':joined,'tests':tests,'passed':len(tests),'failed':0,'actual_weather':False,'actual_supply':False,'actual_body_actions':0,'actual_gameplay':False,'production_authorization':False}
(P/'JOIN-R05.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('R05 cross',len(tests),'pass')
