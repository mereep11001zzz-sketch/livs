import csv,json,hashlib,math,collections as C,subprocess,re
from pathlib import Path
import numpy as np
from scipy.ndimage import label
P=Path(__file__).parent;B=P.parent
def t(path):return list(csv.DictReader((B/path).read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def j(path):return json.loads((B/path).read_text())
def write(name,rows):
 with (P/name).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
l='livs-life-history-integration-r01/';m='livs-modern-geography-r01/';g='livs-history-society-r05/';a='livs-ancient-regions-r01/';p='livs-additional-life-regions-r01/';r='livs-region-seat-site-r01/';f='livs-founding-history-r02/';w='livs-world-chronology-r02/';h='livs-historical-territory-r01/'
regions=t(l+'259-region-index.tsv');trans={x['region_id']:x for x in t(l+'259-predecessor-links.tsv')};line={x['country_id']:x for x in t(f+'countries-177-lineage.tsv')};geo={x['country_id']:x for x in t(g+'geo-177-crosswalk.tsv')};country={x['country_id']:x for x in t(g+'all-177-index.tsv')}
assert len(regions)==259 and len(trans)==259 and len(line)==177
cv={x['region_id']:x for x in t(a+'life-region-17-drafts.tsv')};cvledger={x['id']:x for x in t(w+'regional-ledger.tsv')};cve={x['event_id']:x for x in j(w+'events-extended.json') if re.fullmatch(r'CV\d\d-E[1234]',x['event_id'])};assert len(cve)==68
lr={x['region_id']:x for x in t(p+'109-life-region-drafts.tsv')};local={x['region_id']:x for x in t(l+'133-local-history-drafts.tsv')};lrwin=C.defaultdict(list);localwin=C.defaultdict(list)
for x in t(p+'327-event-window-candidates.tsv'):lrwin[x['region_id']].append(x)
for x in t(l+'399-local-event-windows.tsv'):localwin[x['region_id']].append(x)
seats={x['country_id']:int(x['anchor_cell_id']) for x in t(h+'anchor-177.tsv')}
for x in t(r+'5-government-final-design-candidates.tsv'):seats[x['country_id']]=int(x['proposed_cell'])
relife={x['country_id']:x for x in t(r+'14-life-site-resolution.tsv')}; irres={x['country_id']:x for x in t(r+'8-unresolved-conditions.tsv')}
db=np.load(B/m/'Hstrict-exact-geography.npz');Z=db['z'];L=db['land'].astype(bool);SEA=db['sea'].astype(bool);H,W=L.shape;N=H*W
territ=np.load(B/(g+'geo-source/territory.npz'))['territorial_index_candidate'];assert np.array_equal(L,np.load(B/(g+'geo-source/territory.npz'))['physical_land_candidate'])
owner=territ.copy();owner[~L]=0;of=owner.ravel();z=Z.ravel()
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=(np.arange(W)+.5)*2*np.pi/W-np.pi;ew=2*1250*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=1250*np.abs(np.diff(lat))
def dkm(i,k):
 y,x=divmod(i,W);yy,xx=divmod(k,W);return 2500*math.asin(min(1,math.sqrt(math.sin((lat[y]-lat[yy])/2)**2+math.cos(lat[y])*math.cos(lat[yy])*math.sin((lon[x]-lon[xx])/2)**2)))
def loc(i):y,x=divmod(i,W);return round(math.degrees(lat[y]),5),round(math.degrees(lon[x]),5)
cc,n=label(L);pa=np.arange(n+1)
def root(k):
 while pa[k]!=k:pa[k]=pa[pa[k]];k=pa[k]
 return k
for aa,bb in zip(cc[:,0],cc[:,-1]):
 if aa and bb:pa[root(aa)]=root(bb)
cc=np.array([root(i) for i in range(n+1)])[cc].ravel();assert len(set(cc[L.ravel()]))==133
isl=C.defaultdict(list)
for x in t(m+'island-links-93.tsv'):isl[x['country_id']].append(x)
sea={x['id']:x for x in t(m+'sea-route-comparison.tsv') if x['profile']=='open_ocean'}
q=[];cases=[];feeder=[]
def query(id,co,b,c):
 code=int(geo[co]['stable_grid_index']);assert int(of[b])==code and int(of[c])==code
 q.append(dict(query_id=id,country_id=co,code=code,source=b,target=c))
for x in regions:
 rid=x['region_id'];co=x['country_reference'];b0=int(x['site_cell']);target=seats[co];b=b0
 if rid.startswith('LOCAL') and co in relife and relife[co]['alternative_T6_cell']: b=int(relife[co]['alternative_T6_cell'])
 # original site retained, alternative used as routing reference only. 8 unresolved still no settlement claim.
 query(rid+'-DIRECT',co,b,target)
 if b!=b0:query(rid+'-ORIGINAL',co,b0,target)
 c1=int(cc[b]);c2=int(cc[target]);steps=[];missing=[]
 if c1!=c2:
  links=isl[co]
  if links:
   primary=int(links[0]['primary_component']);lookup={int(x['other_component']):x for x in links}
   # Sequence via prior primary component, never assert direct route or a real port.
   for comp in [c1,c2]:
    if comp==primary:continue
    rr=lookup.get(comp)
    if not rr or not rr['land_a']:missing.append(str(comp));continue
    steps.append(rr)
   if not missing and steps:
    current=b;seq=0
    if c1!=primary:
     gg=steps[0];seq+=1;qa=rid+f'-FEED{seq}';query(qa,co,current,int(gg['land_b']));feeder.append(dict(region_id=rid,order=seq,query_id=qa,kind='land_feeder',bridge_id='',ocean_shape_status='',ocean_km=''));seq+=1; sr=sea[gg['link_id']];feeder.append(dict(region_id=rid,order=seq,query_id='',kind='sea_shape_prior',bridge_id=gg['link_id'],ocean_shape_status=sr['status'],ocean_km=sr['distance_km']));current=int(gg['land_a'])
    if c2!=primary:
     gg=steps[-1];seq+=1;qa=rid+f'-FEED{seq}';query(qa,co,current,int(gg['land_a']));feeder.append(dict(region_id=rid,order=seq,query_id=qa,kind='land_feeder',bridge_id='',ocean_shape_status='',ocean_km=''));seq+=1;sr=sea[gg['link_id']];feeder.append(dict(region_id=rid,order=seq,query_id='',kind='sea_shape_prior',bridge_id=gg['link_id'],ocean_shape_status=sr['status'],ocean_km=sr['distance_km']));current=int(gg['land_b'])
    seq+=1;qa=rid+f'-FEED{seq}';query(qa,co,current,target);feeder.append(dict(region_id=rid,order=seq,query_id=qa,kind='land_feeder',bridge_id='',ocean_shape_status='',ocean_km=''))
  else:missing=['prior_island_link_absent']
 cases.append(dict(region_id=rid,name=x['name'],country_id=co,predecessor_id=x['predecessor'],original_site=b0,route_reference_site=b,target_current_government_reference=target,target_seat_name=country[co]['seat_name'],source_component=c1,target_component=c2,straight_distance_km=round(dkm(b,target),5),source_location_status='T6_unresolved_countrywide' if rid.startswith('LOCAL') and co in irres else ('paired_T6_reference_only' if b!=b0 else x['site_status']),same_physical_landmass=c1==c2,missing_coast_interface=';'.join(missing),actual_ancient_seat=False,actual_transfer_route=False))
assert len(q)==len(set(x['query_id'] for x in q)) and len(cases)==259
write('259-route-cases.tsv',cases);write('route-query-index.tsv',q)
if feeder:write('island-feeder-plan.tsv',feeder)
(P/'queries.txt').write_text(''.join(f"{x['query_id']} {x['code']} {x['source']} {x['target']}\n" for x in q))
# Temporary raw arrays only for executable; source NPZ included in package.
Z.astype('<i2').tofile(P/'height.bin');owner.astype('<u2').tofile(P/'owner.bin')
subprocess.run(['g++','-std=c++17','-O2',str(P/'routes.cpp'),'-o',str(P/'routes')],check=True)
subprocess.run([str(P/'routes'),str(P/'height.bin'),str(P/'owner.bin'),str(P/'queries.txt'),str(P/'route-results.tsv'),str(P/'route-paths.tsv')],check=True)
# Independently verify shape lengths/grades/ownership for all paths.
res=t('livs-history-transmission-r01/route-results.tsv');rp=t('livs-history-transmission-r01/route-paths.tsv');byq={x['query_id']:x for x in q};paths=C.defaultdict(list)
for x in rp:paths[x['query_id'],x['profile']].append(int(x['cell_id']))
def step(a,b):
 ya,xa=divmod(a,W);yb,xb=divmod(b,W)
 if ya==yb and (xa-xb)%W in [1,W-1]:return float(ew[ya])
 if xa==xb and abs(ya-yb)==1:return float(ns[min(ya,yb)])
 raise ValueError('noncardinal')
resby={}
for x in res:
 key=(x['query_id'],x['profile']);resby[key]=x;v=paths.get(key,[]);b=byq[key[0]]
 if not v:assert x['status']=='no_own_land_shape' and int(x['path_cells'])==0;continue
 assert v[0]==b['source'] and v[-1]==b['target'] and all(of[i]==b['code'] for i in v) and len(v)==int(x['path_cells'])
 ds=[step(i,j) for i,j in zip(v,v[1:])];grades=[abs(int(z[i])-int(z[j]))/(1000*d) for i,j,d in zip(v,v[1:],ds)]
 assert abs(sum(ds)-float(x['distance_km']))<1e-5 and abs(max(grades,default=0)-float(x['max_grade']))<1e-7
 if x['profile'] in ('grade12','grade06'): assert max(grades,default=0)<= (.12 if x['profile']=='grade12' else .06)+1e-10
assert len(res)==len(q)*3
feedby=C.defaultdict(list)
for x in feeder:feedby[x['region_id']].append(x)
routes=[]
for x in cases:
 rid=x['region_id'];rs=[resby[rid+'-DIRECT',p0] for p0 in ['land_only','grade12','grade06']];raw,mid,strict=rs
 if strict['status']=='same_reference_cell':status='same_reference_cell_not_travel';length=0
 elif strict['status']=='geometric_shape':status='domestic_grade06_shape';length=float(strict['distance_km'])
 elif mid['status']=='geometric_shape':status='domestic_grade12_shape_only';length=float(mid['distance_km'])
 elif raw['status']=='geometric_shape':status='domestic_land_only_shape';length=float(raw['distance_km'])
 else:
  fs=feedby[rid];land_ok=bool(fs) and all(resby[y['query_id'],'grade06']['status']!='no_own_land_shape' for y in fs if y['kind']=='land_feeder')
  seaok=bool(fs) and all(y['ocean_shape_status']=='geometric_path_candidate' and y['ocean_km']!='' for y in fs if y['kind']=='sea_shape_prior')
  if land_ok and seaok:status='mixed_grade06_plus_open_ocean_shape';length=sum(float(resby[y['query_id'],'grade06']['distance_km']) if y['kind']=='land_feeder' else float(y['ocean_km']) for y in fs)
  elif x['same_physical_landmass']:status='same_landmass_no_own_land_path';length=None
  else:status='island_feeder_or_sea_shape_incomplete';length=None
 routes.append(dict(**x,shape_status=status,shape_distance_km=round(length,5) if length is not None else '',direct_land_shape=raw['status'],direct_grade12=mid['status'],direct_grade06=strict['status'],modern_route_only=True,actual_ancient_access=False))
write('259-transmission-route-diagnostics.tsv',routes)
print('route cases',len(q),len(res),len(rp),C.Counter(x['shape_status'] for x in routes))
# 259 individually grounded source chains, based on previous authored region material;
# dates are deliberate reproducible scenario candidates within previously drafted windows,
# NOT chronological results inferred from current geography.
profiles=t('livs-history-transmission-r01/source-profiles.tsv')
def thematic(txt):
 for v in profiles:
  if re.search(v['keywords'],txt):return v
 return profiles[-1]
def ordyear(y):
 assert y!=0
 return y if y>0 else y+1
def invyear(y):return y if y>0 else y-1
def labelyear(y):return ('環暦前'+str(-y)+'年') if y<0 else '環暦'+str(y)+'年'
def parseyear(s):
 z=re.fullmatch(r'環暦(前)?(\d+)年',s);assert z,s
 return (-1 if z[1] else 1)*int(z[2])
def choose(rid,phase,lo,hi):
 # deterministic spacing within approved design ranges; not evidence.
 lo,hi=ordyear(lo),ordyear(hi);assert lo<=hi
 v=int(hashlib.sha256(f'{rid}/{phase}'.encode()).hexdigest()[:8],16)
 choose=lo+(hi-lo)*(300+v%401)//1000
 return invyear(choose)
routeby={x['region_id']:x for x in routes}
records=[];chains=[];links=[];dates=[];old_cve=[]
for n,x in enumerate(regions):
 rid=x['region_id'];co=x['country_reference']; tr=trans[rid]; yy=int(tr['recipient_year']);rr=routeby[rid];ll=line[co]
 assert yy==int(ll['predecessor_year_candidate']) and tr['predecessor']==ll['predecessor_entity_candidate']
 if rid in cv:
  v=cv[rid];ls=[v['early_livelihood_draft'],v['network_draft'],v['institution_draft']]
  orig=[cve[rid+'-E'+str(k)] for k in (1,2,3)];yd=[parseyear(y['year_label']) for y in orig];assert all(ordyear(yd[i])-2301==orig[i]['time_relative_world_year'] for i in range(3))
  origins=[q0['event_id'] for q0 in orig];bounds=[(y,y) for y in yd];mode='preserved_legacy_year'
  titles=[o['draft_title'] for o in orig]
  e4=cve[rid+'-E4'];old_cve.append(dict(region_id=rid,event_id=e4['event_id'],old_year=e4['year_label'],description=e4['description'],source_status='later_independent_history_not_ancestor_of_recipient',actual_event=False))
 else:
  v=lr[rid] if rid in lr else local[rid]
  if rid in lr:
   ls=[v['early_draft'],v['regional_exchange_draft'],v['local_institution_candidate']]; ww=lrwin[rid];bounds=[(int(q0['proposed_era_start']),int(q0['proposed_era_end'])) for q0 in ww]
  else:
   ls=[v['early_draft'],v['exchange_draft'],v['institution_draft']];ww=localwin[rid];bounds=[(int(q0['start_year']),int(q0['end_year'])) for q0 in ww]
  assert len(ww)==3;origins=[q0['event_id'] for q0 in ww]
  yd=[choose(rid,n0+1,bnd[0],min(bnd[1],yy-30) if n0==2 else bnd[1]) for n0,bnd in enumerate(bounds)]
  mode='year_scenario_within_previous_window'
  titles=['初期生活','地域交流','地域慣習']
 assert all(ordyear(yd[k])<ordyear(yd[k+1]) for k in (0,1)) and yd[2]<yy-10
 assert all(ordyear(bounds[k][0])<=ordyear(yd[k])<=ordyear(bounds[k][1]) for k in range(3))
 choice=int(hashlib.sha256((rid+'-custody').encode()).hexdigest()[:8],16)
 # Separate later edited source candidate and receipt candidate. Copies never imply an unbroken custody chain.
 dissent_y=yd[2]+max(1,(yy-yd[2])//3);copy_y=yy-2-(choice%6);receive=yy+1+(choice%9)
 assert yd[2]<dissent_y<copy_y<yy<receive<int(ll['proposed_regime_transition_year'])
 p0,p1,p2=[thematic(v) for v in ls];theme=p2['profile']
 for k in range(3):
  dates.append(dict(region_id=rid,old_event_id=origins[k],phase=k+1,prior_lower_year=bounds[k][0],prior_upper_year=bounds[k][1],candidate_year=yd[k],year_label=labelyear(yd[k]),relative_world_year=ordyear(yd[k])-2301,precision='year_only',source_status=mode,formal_history=False))
 # Six different records (including an independently sought counter-record, a derivative later copy, and a receipt).
 # Event-era candidate year is separate from artifact creation date if a retrospective source.
 ridids=[rid+'-SRC-'+str(k) for k in range(1,7)]
 reasons=[p0['required_context'],p1['required_context'],p2['required_context'],p2['required_context'],'原記録・写し・所有者・保管移転・改訂の対応。古い記録の継承欠落は未確認','受領側の当時の所在地・代表権限・独立した受領台帳・原記録との照合。国家成立日や領域とは別']
 lang=country[co]['language_name_candidate'];lang=lang or '未確定'
 specs=[
  (ridids[0],1,x['name']+'「'+titles[0]+'の'+p0['trace']+'」','primary_trace_or_later_oral_record',yd[0],None,ls[0],p0['custodian'],[],'物的痕跡・口承を探す候補。実物・年代未確認。文字史料が存在したとはしない'),
  (ridids[1],2,x['name']+'「'+p1['exchange_record']+'」','exchange_record_hypothesis',yd[1],None,ls[1],p1['custodian'],[],'当時の独立した交易・生活記録または後代記録を確認。早期の文字使用は未確定'),
  (ridids[2],3,x['name']+'「'+p2['institution_record']+'」','local_practice_record_hypothesis',yd[2],None,ls[2],p2['custodian'],[],'地域慣習の成立を示す候補。近代国家の法令・署名ではない'),
  (ridids[3],4,x['name']+'「'+p2['counter_source']+'」','independent_counter_record_to_seek',dissent_y,None,'同じ慣習に対する別当事者の記録・記憶を照会し、参加・費用・期間・異議の差を比較する',p2['counter_source'].split('の')[0]+'側の記録役',[],'独立反証候補。内容未確定、原本の写しを独立証拠としない'),
  (ridids[4],5,x['name']+'「慣習記録の対照編纂案」','later_recension_proposal',copy_y,copy_y,'伝承候補：'+tr['practice']+'。先行3記録と異なる当事者の記録を併記し、記録相違を残す',p2['custodian']+'の後代の記録担当（別世代）',ridids[:4],'写し／後世の編纂案。原本を再現したとはしない。編纂時の版と出典が必要'),
  (ridids[5],6,tr['predecessor_name']+'「'+x['name']+'の受領照会案」','recipient_receipt_proposal',receive,receive,'受領対象候補：'+tr['practice']+'。受領側が地区の規約・異議・原本との照合を行う。受領だけでは法律にならない',ll['formation_actor_candidate']+'の後代の代表・書記候補',[ridids[4]],'独立の受領記録候補。代表任命・受領日・原記録との関係が必要')]
 for row,why in zip(specs,reasons):
  sid,num,title,typ,eventyear,docyear,content,cust,parents,confidence=row
  records.append(dict(record_id=sid,region_id=rid,region_name=x['name'],record_type=typ,phase=num,title=title,referenced_year_candidate=eventyear,artifact_creation_year_candidate=docyear if docyear is not None else '',event_year_label=labelyear(eventyear),date_precision='year_only',modern_reader_language='翻訳表示：日本語',modern_country_language_candidate=lang,ancient_language_confirmed=False,custodian_role_candidate=cust,content_candidate=content,parent_candidate_ids=';'.join(parents),evidence_condition=why,provenance_status=confidence,actual_document_created=False,actual_history_verified=False))
  for q0 in parents:links.append(dict(parent_record=q0,child_record=sid,relation='proposed_source_reference_not_proven_copy' if num==5 else 'proposed_receipt_of_recension',historical_transmission_proven=False))
 # Counter-record has no derivative parent. Source 1-4 chronological proposals, not forced causation.
 links.append(dict(parent_record=ridids[-1],child_record=ll['regime_event_candidate'],relation='context_for_future_reform_not_causal_ancestry',historical_transmission_proven=False))
 shape=rr['shape_status'];route_note={
 'domestic_grade06_shape':'現代国内陸区間6%形状あり。古代の道・当時の管轄・年代・休息・輸送は未証明',
 'mixed_grade06_plus_open_ocean_shape':'現代の陸6%区間＋既存海形状あり。各接岸・船・季節・積替え条件は未確認',
 'domestic_grade12_shape_only':'現代12%条件でのみ陸形状。徒歩・荷役など当時の移動可能性を別検証',
 'domestic_land_only_shape':'陸接続だけ確認。傾斜条件未達、別地点・古道・地形詳細を探索',
 'same_landmass_no_own_land_path':'同一陸塊だが現代自国内の形状なし。越境・別の当時経路を仮定しない',
 'island_feeder_or_sea_shape_incomplete':'島間・岸・陸フィーダーの条件不足。現代候補地の過去航路を確定しない',
 'same_reference_cell_not_travel':'同セルのため距離不足。史料の移動・受領が証明されたわけではない'}[shape]
 chains.append(dict(region_id=rid,name=x['name'],type=x['type'],country_id=co,predecessor_id=tr['predecessor'],predecessor_name=tr['predecessor_name'],current_state_id=ll['current_state_id'],phase_1_year=yd[0],phase_2_year=yd[1],phase_3_year=yd[2],counter_record_year=dissent_y,recension_year=copy_y,predecessor_start_year=yy,receipt_year_candidate=receive,modern_regime_year=ll['proposed_regime_transition_year'],chronology_status=mode,source_1=ridids[0],source_2=ridids[1],source_3=ridids[2],counter_source=ridids[3],later_recension=ridids[4],recipient_receipt=ridids[5],practice=tr['practice'],custodian_chain='地域の'+p2['custodian']+' → 別世代の編纂役 → '+ll['formation_actor_candidate']+'の後代の代表・書記',route_reference_site=rr['route_reference_site'],current_seat_reference=rr['target_current_government_reference'],shape_status=shape,current_shape_distance_km=rr['shape_distance_km'],source_location_status=rr['source_location_status'],route_conditions=route_note,historical_transfer_verified=False,actual_political_ancestry=False,formal=False))
assert len(chains)==259 and len(records)==1554 and len(dates)==777 and len(old_cve)==17
assert len(set(x['record_id'] for x in records))==1554
# Strict chronological audit across source links (copies or context only, not causal proof).
recordyear={x['record_id']:ordyear(int(x['referenced_year_candidate'])) for x in records}
regime={x['regime_event_candidate']:int(x['proposed_regime_transition_year']) for x in line.values()}
for x in links:
 parent=recordyear[x['parent_record']];child=recordyear[x['child_record']] if x['child_record'] in recordyear else ordyear(regime[x['child_record']]);assert parent<child
assert all(not x['actual_document_created'] for x in records)
write('259-transmission-chains.tsv',chains);write('1554-source-record-candidates.tsv',records);write('777-stage-year-proposals.tsv',dates);write('record-candidate-links.tsv',links);write('17-later-CV-events-preserved.tsv',old_cve)
print('records',len(chains),len(records),len(dates),len(links),C.Counter(x['chronology_status'] for x in chains))
# Earlier civilization-centred chronology remains separate; preserve same-year EX06/CAL02 open.
exc=t('livs-international-design-r01/16-historical-exchange-audit.tsv')
history_audit=j(w+'audit.json')
world_event=j(w+'events-extended.json')
assert len(world_event)==95 and len(exc)==16
audit=dict(region_records=259,countries_with_chain=len({x['country_id'] for x in chains}),preserved_legacy_cv_years=51,existing_life_stage_windows_narrowed=726,total_stage_year_candidates=777,source_record_candidates=1554,independent_counter_record_candidates=259,later_recension_candidates=259,recipient_receipt_candidates=259,chronology_links_checked=len(links),legacy_later_cv_events_preserved=17,old_world_event_records_preserved=95,old_exchange_records_preserved=16,same_year_legacy_order_open=history_audit['same_year_order_without_month_day'],route_queries=len(q),route_profile_cases=len(res),route_path_shapes=sum(x['status']!='no_own_land_shape' for x in res),route_path_points=len(rp),route_case_counts=dict(C.Counter(x['shape_status'] for x in routes)),location_T6_unresolved=sum(x['source_location_status']=='T6_unresolved_countrywide' for x in chains),paired_T6_route_reference_substitutions=sum(x['source_location_status']=='paired_T6_reference_only' for x in chains),actual_ancient_routes=0,actual_historical_artifacts=0,actual_historical_ancestry=0,actual_historical_settlements=0,production_authorization=False)
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
inputs=[l+'259-region-index.tsv',l+'259-predecessor-links.tsv',l+'133-local-history-drafts.tsv',l+'399-local-event-windows.tsv',p+'109-life-region-drafts.tsv',p+'327-event-window-candidates.tsv',a+'life-region-17-drafts.tsv',w+'regional-ledger.tsv',w+'events-extended.json',w+'audit.json',f+'countries-177-lineage.tsv',g+'all-177-index.tsv',g+'geo-177-crosswalk.tsv',g+'geo-source/territory.npz',m+'Hstrict-exact-geography.npz',m+'island-links-93.tsv',m+'sea-route-comparison.tsv',h+'anchor-177.tsv',r+'5-government-final-design-candidates.tsv',r+'14-life-site-resolution.tsv',r+'8-unresolved-conditions.tsv','livs-international-design-r01/16-historical-exchange-audit.tsv','livs-time-adopted-r01/standard.json']
(P/'source-hashes.json').write_text(json.dumps({x:hashlib.sha256((B/x).read_bytes()).hexdigest() for x in inputs},indent=2)+'\n')
print(json.dumps(audit,ensure_ascii=False,indent=2))
# Representative authored fragments demonstrate how the generalized
# evidence schema produces distinct, conflicting narrative voices.
excerpt=[]
bychain={x['region_id']:x for x in chains}
for row in (P/'archival-excerpt-authored.txt').read_text().splitlines():
 rid,one,two=row.split('|');x=bychain[rid]
 excerpt.append(dict(region_id=rid,name=x['name'],practice_record_id=x['source_3'],practice_year=x['phase_3_year'],practice_excerpt_draft=one,independent_counter_record_id=x['counter_source'],counter_year=x['counter_record_year'],counter_excerpt_draft=two,fictional_fragments=True,original_language_verified=False,actual_document_verified=False))
assert len(excerpt)==34 and len({x['region_id'] for x in excerpt})==34
write('34-representative-archival-fragments.tsv',excerpt)
audit['representative_authored_fragments']=len(excerpt)
audit['strict_or_mixed_grade6_shapes']=audit['route_case_counts'].get('domestic_grade06_shape',0)+audit['route_case_counts'].get('mixed_grade06_plus_open_ocean_shape',0)
audit['source_chains_geometric_shape_only']=sum(x['current_shape_distance_km']!='' for x in chains)
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print('authored fragments',len(excerpt))
