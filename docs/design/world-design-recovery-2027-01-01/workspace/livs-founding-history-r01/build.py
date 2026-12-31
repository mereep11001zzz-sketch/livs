import csv,json,collections as C,hashlib,numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent
r1=b/'livs-history-society-r01';r5=b/'livs-history-society-r05';w=b/'livs-world-chronology-r02';audit=b/'livs-history-society-audit-r01'
used=set()
def read(f):used.add(f);return f.read_text(encoding='utf-8-sig')
def tab(f,sep='\t'):return list(csv.DictReader(read(f).splitlines(),delimiter=sep))
def js(f):return json.loads(read(f))
def jl(f):return [json.loads(x) for x in read(f).splitlines() if x.strip()]
def idx(rs,k):assert len(rs)==len({x[k] for x in rs});return {x[k]:x for x in rs}
def save(name,rs):
 assert rs
 with (p/name).open('w',encoding='utf-8',newline='') as f:
  z=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');z.writeheader();z.writerows(rs)
def dump(name,obj):(p/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
d=idx([x for f in sorted(r1.glob('country-dossier-*.jsonl')) for x in jl(f)],'country_id')
i=idx(tab(r5/'all-177-index.tsv'),'country_id');g=idx(tab(r5/'geo-177-crosswalk.tsv'),'country_id')
old=idx([x for f in sorted(r1.glob('individual-history-drafts-*.jsonl')) for x in jl(f)],'event_id')
new=idx(jl(r5/'combined-history-420.jsonl'),'event_id');we=idx(js(w/'events-extended.json'),'event_id')
oldplan=idx(tab(p/'legacy-37-years.tsv'),'country_id');card=idx(tab(r5/'combined-country-drafts-140.tsv'),'country_id')
reg=idx(tab(w/'regional-ledger.tsv'),'id');oldex=tab(w/'exchange-ledger.tsv');bridge=tab(w/'bridge-drafts.tsv')
au=js(audit/'audit.json');standard=js(b/'livs-time-adopted-r01/standard.json')
assert len(d)==177 and set(d)==set(i)==set(g)==set(oldplan)|set(card) and not set(oldplan)&set(card) and standard['year_days']==365
# full candidate land-contact graph; each face counted once, wrap longitude, no artificial pole wrap.
npz=r5/'geo-source/territory.npz';used.add(npz);z=np.load(npz);a=z['territorial_index_candidate'];land=z['physical_land_candidate'];nidx={int(v['stable_grid_index']):k for k,v in g.items()}
def paired(x,y,lx,ly):
 m=lx&ly&(x!=y)
 xx=x[m].astype(np.int64);yy=y[m].astype(np.int64)
 s=np.minimum(xx,yy);t=np.maximum(xx,yy)
 return C.Counter(zip(s.tolist(),t.tolist()))
edges=paired(a,np.roll(a,-1,axis=1),land,np.roll(land,-1,axis=1))+paired(a[:-1],a[1:],land[:-1],land[1:])
out=[];other=[];nei=C.defaultdict(list)
for (a1,a2),count in sorted(edges.items()):
 if a1 in nidx and a2 in nidx:
  c1,c2=nidx[a1],nidx[a2];out.append(dict(country_a=c1,country_b=c2,grid_a=a1,grid_b=a2,contact_faces=count,definition='W108 4-neighbor land cells; not surveyed boundary',historical_border_known=False,crossing_rights=False))
  nei[c1].append((c2,count));nei[c2].append((c1,count))
 elif a1 in nidx or a2 in nidx:other.append(dict(grid_a=a1,grid_b=a2,contact_faces=count,condition='reserved_or_unallocated_neighbor_do_not_assign'))
save('present-land-contact.tsv',out);save('unresolved-grid-contact.tsv',other)
echeck={(min(x['grid_a'],x['grid_b']),max(x['grid_a'],x['grid_b'])):x['contact_faces'] for x in out}
unres=tab(r5/'geo-unresolved-contact-edges.tsv');assert all(echeck[(int(x['from_grid']),int(x['to_grid']))]==int(x['edge_count']) for x in unres)
# A candidate charter formation at year of transition, B continuity with state formation earlier (date unknown).
# No new event ID for same potential occurrence. Keep existing IDs, supplement design semantics only.
forms={'SP':'元首・内閣・代表機関の権限配分','PR':'選出議会と議会に責任を負う行政','CO':'複数代表の合議・議決と交代','CM':'象徴元首と議会・行政の権限分離','CA':'選任行政・代表監督・職務交代','PE':'選挙元首と議会・司法の独立'}
territ={'F':'構成地域の同意・固有権と共同財源','D':'地方裁量と共通機関の分担','U':'共通立法・地方執行の権限区分','S':'小規模共同事務と地域自治の範囲'}
found=[];links=[];temporal=[];legacy_dates=[]
for c in sorted(d):
 q=d[c];geo=g[c];f=q['governance_form_id'];t=q['territorial_form_id'];earlyid=c+'-HD01';midid=c+'-HD02';lateid=c+'-HD03'
 if c in oldplan:
  e0,e1,e2=[old[c+s] for s in ['-HD01','-HD02','-HD03']]
  y=int(oldplan[c]['year']); rel=y-2301
  lo,hi=e1['relative_year_range'];assert lo<=rel<=hi
  earlylo,earlyhi=e0['relative_year_range'];late_lo,late_hi=e2['relative_year_range']
  assert earlyhi<rel<late_lo
  pre=e0['event'];transition=e1['event'];modern=e2['event'];why=oldplan[c]['why'];date_source='authored_new_year_option_inside_preserved_range'
  legacy_dates.append(dict(country_id=c,event_id=midid,original_start=lo,original_end=hi,proposed_relative_year=rel,original_range_retained=True))
 else:
  e0,e1,e2=[new[c+s] for s in ['-HD01','-HD02','-HD03']]
  rel=e1['relative_year_candidate'];y=2301+rel
  earlylo=earlyhi=e0['relative_year_candidate'];late_lo=late_hi=e2['relative_year_candidate'];assert earlyhi<rel<late_lo
  pre=e0['title']+'：'+e0['description'];transition=e1['title']+'：'+e1['description'];modern=e2['title']+'：'+e2['description'];why='既存の制度転換年案を再利用、建国そのものか改革かは別判定';date_source='preserved_transition_year_candidate'
 # Historical entity IDs are template placeholders for predecessor research, not actual entities.
 # One candidate founding-instrument reference anchored to existing milestone, no duplicate event.
 rows=dict(country_id=c,name=q['name'],predecessor_research_slot='PRE-RESEARCH-'+c,predecessor_context_record=earlyid,predecessor_context=pre,predecessor_polity_id='',predecessor_territory_version='',founding_option='A:新国家成立と仮定 / B:既存政体の制度改革',proposed_transition_event_id=midid,proposed_transition_year=y,source=date_source,year_method=why,year_start_world_day=rel*365,year_end_exclusive=(rel+1)*365,month='',day='',founding_date_confirmed='',founding_authority='',predecessor_succession_record='',founding_instrument_candidate=transition,constitutional_condition=forms[f],territorial_condition=territ[t],modern_implementation_candidate=modern,modern_record_id=lateid,government=q['governance_form'],territory=q['territorial_form'],present_territory_ref='W108:'+str(q['grid_index']),present_continent=geo['original_continent_label'],present_forum_candidate=geo['forum_candidate'],present_land_contact_countries=';'.join(f'{k}:{n}' for k,n in sorted(nei[c])),present_contact_count=len(nei[c]),historic_border_version='',political_ancestry_verified=False,formal_founding=False,formal_border=False)
 found.append(rows)
 refs=q['history_legacy_context'];near=q['nearest_history_survey']
 candidates=[(x,'legacy_context_not_ancestry') for x in refs] if refs else ([(near,'nearest_survey_only')] if near else [])
 if not candidates:links.append(dict(country_id=c,region_id='',comparison_event_id='',country_record=earlyid,relation='no_region_candidate',proposed_question='先に地理・生活圏資料を調べる',causal_edge_created=False))
 for region,kind in candidates:
  assert region in reg
  # nearest is never evidence of ancestry. Event E3 is a thematic investigation anchor only.
  er=region+'-E3';assert er in we
  links.append(dict(country_id=c,region_id=region,comparison_event_id=er,country_record=earlyid,relation=kind,proposed_question=reg[region]['cooperation']+' と '+pre+' の比較。伝承・資料・経路・当時の所属を照合',causal_edge_created=False))
 temporal.append(dict(country_id=c,early_start=earlylo,early_end=earlyhi,transition_proposal=rel,modern_start=late_lo,modern_end=late_hi,strict_order=earlyhi<rel<late_lo,formal=False))
save('founding-177-proposals.tsv',found);save('legacy37-year-options.tsv',legacy_dates);save('historical-context-links.tsv',links);save('chronology-check.tsv',temporal)
# 17 individually outlined documentary transfer hypotheses; no actual inferred causality.
# use direct modern exemplar from fixed regional ledger; cultural link is a draft inquiry, not ancestry.
notes={
'CV01':'峠市の水利・通行協約を後代の地区契約の写本が引き継いだか。山麓の市場台帳と水分配の実記録を突き合わせる。',
'CV02':'上下流の分水と代表制の伝承を地方議会の記録と照合。後代の連邦制度とは別に自治主体の継続を探る。',
'CV03':'平野の織物市の帳簿規格を異なる評議市が保持したか。市場・舟運・職人の記録で連結仮説を検証。',
'CV04':'山間・河口の季節協定が後の共同議会で参照されたか。旧暦の写本と契約の翻訳を照合する。',
'CV05':'多都市の規格と川帳が交通教育に伝わったか。工房・地域政体と後代の中央行政を同一視しない。',
'CV06':'自治市会の計量・金融記録を後の議会連邦が参照したか。自治市の権利と共同通貨を区別。',
'CV07':'古い内海の交換帳が歴史都市の議会・保存制度に伝わったか。内陸水運や他国港も含め地理を照合。',
'CV08':'水位標と配水の協約が地域代表の議決にどう再解釈されたか。水源と地域の行政文書を比較。',
'CV09':'高地と沿岸の地形別協約から平地・高地の代表制度に受け継がれた規範があるか。移動可能性は未確認。',
'CV10':'森林・草地・川の交換圏の職人記録が後の地域連邦に参照されたか。港の存在と国外経由を独立照合。',
'CV11':'平原の自治連合の代表慣行を後の連邦憲章の議論が参照したか。古い自治連合と現存国の人格は別。',
'CV12':'港市共同帳簿と内陸の教育・交易協定の写本連鎖を照合。現存共和国の通行権には転用しない。',
'CV13':'河川交流圏の水上輸送と都市別規範が後の地域自治の資料に残ったか。複数都市の正本を比較。',
'CV14':'移住と自治の記録を後代の土地・市場・居住制度が参照したか。家系や所有権を自動移転しない。',
'CV15':'内陸沿岸の地域協約が近代の連邦形成に影響したか。別々の自治主体の同意を調査。',
'CV16':'海岸市場と内陸の季節交易記録が後の自治の協定に引用されたか。航路・季節・契約当事者を分離。',
'CV17':'列島の共同救援・航路記録が立憲議会の共同事務に受け継がれた可能性を比較。島の所有権は別資料。'}
transfer=[]
for region,x in reg.items():
 exemplar=x['direct_modern_example'].split(':')[0]; assert exemplar in d
 transfer.append(dict(hypothesis_id='TRACE-'+region,source_event=region+'-E3',destination_record=exemplar+'-HD02',country_id=exemplar,proposed_transmission=notes[region],chronologically_possible=we[region+'-E3']['time_relative_world_year']<next(t['transition_proposal'] for t in temporal if t['country_id']==exemplar),intermediate_archive_and_entities='',confidence='hypothesis_only',causal_edge_created=False))
assert len(transfer)==17 and all(x['chronologically_possible'] for x in transfer);save('civilization-transmission-17.tsv',transfer)
# Reuse prior exchange and bridge records exactly, state conditions separate. 
intl=[]
for e in oldex:
 intl.append(dict(id=e['id'],from_region=e['from_region'],to_region=e['to_region'],title=e['name'],source_status='preserved_exchange_candidate',content=e['content'],route_proven=False,treaty_effect=False))
for e in bridge:
 intl.append(dict(id=e['id'],from_region=e['from'],to_region=e['to'],title='文明圏接続候補',source_status='preserved_bridge_hypothesis',content=e['why'],route_proven=False,treaty_effect=False))
save('civilization-exchanges-16.tsv',intl)
# Separate current boundary scenarios for unresolved pairs from historical rights; bespoke question for each.
questions={
('N09','P005'):'島内の共同施設・港湾分担と自治の交渉。現在格子の共有は過去の同一国家を意味しない。',
('N09','P017'):'島の地区共同事務と選任行政の成立を別史で記録。住民の通行資格は条約に分離。',
('N11','P111'):'島の読書・工房交流の記録、公共資料の共有と自治を調べる。',
('N20','P015'):'島内の地域共同生活と連邦構成地域の境界、土地利用の権利を別に記録。',
('P011','P012'):'761年の二市交流：両記録の開催者・参加者・会場・伝承資料を照合。同一事件か別事件か未確定。',
('P063','P147'):'備蓄と水利の地域間協議の記録。現在国域の接触を過去交易の証拠にしない。',
('P069','P147'):'峠道と通行の共同維持を双方の自治史で照合。自動的な国境通過権なし。',
('P070','P145'):'沿岸小地域の市場・記録と憲章の成立前後の土地利用を調査。港未確定。',
('P116','P117'):'同一陸塊の異なる地区・連邦権限を比較。双方の合意と住民の保有権を分離。',
('P124','P143'):'山間の共同水利・地域自治の記録と当時の領域を照合。',
('P125','P143'):'山間・沿岸の道路と共用施設の費用分担を双方の文書で検討。',
('P125','P144'):'都市間の水供給と商業規格の交流、共同施設の管理主体を比較。',
('P125','P145'):'小規模共同事務と儀礼記録役の権限、隣接地域の取引記録を照会。',
('P125','P146'):'選挙行政の発足期の公共設備・共同事務の記録と現在格子を分離。',
('P143','P144'):'山地・沿岸と低地の給水、交通の連携。政治的編入や領域承継は資料がある場合のみ。'}
pairs=[]
for x in unres:
 k=(x['from_id'],x['to_id']);assert k in questions,k
 pairs.append(dict(pair_id='PAIR-'+k[0]+'-'+k[1],country_a=k[0],country_b=k[1],present_contact_faces=x['edge_count'],history_question=questions[k],candidate_related_event_ids='P011-HD01;P012-HD01' if k==('P011','P012') else '',historic_contact_verified=False,treaty_or_crossing_right=False))
save('cross-border-15-proposals.tsv',pairs)
# Year-level creative proposals, independently authored two-sided perspectives.
# They neither assert that contemporary grid existed nor establish treaty rights.
joint=[];jointsrc=tab(p/'bilateral-15-authored.tsv');assert len(jointsrc)==15
trans={x['country_id']:x['proposed_transition_year'] for x in found}
for n,x in enumerate(jointsrc,1):
 k=(x['country_a'],x['country_b']);y=int(x['year']);assert k in questions and max(trans[c] for c in k)<y<2301
 joint.append(dict(event_id='BIL-DRAFT-%02d'%n,**x,world_day_start=(y-2301)*365,world_day_exclusive=(y-2301+1)*365,month='',day='',historic_boundary_verified=False,effect_instrument_id='',attributed_perspectives=2,adopted=False))
save('bilateral-event-15-drafts.tsv',joint)
check={'country_proposals':len(found),'legacy_year_options':len(legacy_dates),'preserved_transition_years':len(card),'strict_order':sum(x['strict_order'] for x in temporal),'present_land_contact_pairs':len(out),'present_land_contact_faces':sum(x['contact_faces'] for x in out),'countries_contact_another_country':sum(bool(nei[c]) for c in d),'countries_no_direct_land_contact':sum(not nei[c] for c in d),'non_country_contact_pairs':len(other),'unresolved_pairs_matched':len(unres),'region_context_country_count':len(set(x['country_id'] for x in links if x['region_id'])),'region_context_rows':sum(bool(x['region_id']) for x in links),'region_legacy_context_country_count':sum(bool(q['history_legacy_context']) for q in d.values()),'region_nearest_only_country_count':sum(not q['history_legacy_context'] and bool(q['nearest_history_survey']) for q in d.values()),'region_no_candidate_country_count':sum(not q['history_legacy_context'] and not q['nearest_history_survey'] for q in d.values()),'transmission_hypotheses':len(transfer),'exchange_candidates':len(intl),'country_bilateral_candidates':len(pairs),'new_joint_event_drafts':len(joint),'joint_event_perspective_records':sum(x['attributed_perspectives'] for x in joint),'actual_foundings_adopted':0,'actual_historic_territory_versions':0,'new_confirmed_causal_edges':0,'ratified_treaties':0,'production_authorization':False}
dump('audit.json',check)
dump('source-hashes.json',{str(f.relative_to(b)):{'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size} for f in sorted(used)})
print(json.dumps(check,ensure_ascii=False,indent=2))
