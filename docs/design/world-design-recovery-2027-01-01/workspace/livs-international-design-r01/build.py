from pathlib import Path
import csv,json,hashlib,collections as C,datetime
import numpy as np
P=Path(__file__).parent;B=P.parent;S=P/'source'
def t(p):return list(csv.DictReader((B/p).read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def j(path):return json.loads(path.read_text())
def write(name,rows):
 with (P/name).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def h(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
g='livs-history-society-r05/';l='livs-founding-history-r02/';f='livs-founding-history-r01/';m='livs-modern-geography-r01/';w='livs-world-chronology-r02/';a='livs-history-society-audit-r01/';r='livs-region-seat-site-r01/'
countries={x['country_id']:x for x in t(g+'all-177-index.tsv')};geo={x['country_id']:x for x in t(g+'geo-177-crosswalk.tsv')};line={x['country_id']:x for x in t(l+'countries-177-lineage.tsv')};region={x['country_id']:x for x in t(r+'177-region-ledger.tsv')}
legacy={x['country_id']:x for x in t('livs-history-society-r01/source/international.tsv')};org={x['id']:x for x in j(S/'legacy-organizations.json')};cur=j(S/'legacy-currency-registry.json');unions=j(S/'legacy-currency-unions.json')
orig={'legacy-international-readme.md':'1a79d8aec18c9e3663c4447109743382319c8107','legacy-organizations.json':'75d45913d700df9c7bc7c42cb50c8d9d4ee11a37','legacy-bilateral.json':'0bf581167a3b8a51f4cafd845a4d0c0ae82f7504','legacy-currency-unions.json':'35628bbba98bec75766ec133fe5bafb539125198','legacy-currency-registry.json':'b9785471fe521d11b47e3bf6045c0797b37a03f7'}
for path,sha in orig.items():
 b=(S/path).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==sha
io_bytes=(B/'livs-history-society-r01/source/international.tsv').read_bytes()
assert hashlib.sha1(f'blob {len(io_bytes)}\0'.encode()+io_bytes).hexdigest()=='0d7602e0f133251af124b6f654467b393b3e400a'
assert len(countries)==177 and len(legacy)==172 and len(org)==19
assert set(countries)-set(legacy)=={'P143','P144','P145','P146','P147'}
def version(co):return int(line[co]['proposed_regime_transition_year'])
def approval(co):
 x=countries[co]['government']
 return {'議会共和制':'内閣交渉・議会承認・批准権限者','大統領制':'大統領交渉・議会承認・批准権限者','合議・評議会制':'評議会決議・選任代表・批准権限者','立憲君主・議会制':'議会信任内閣・議会承認・憲章上の批准権限者','半大統領制':'大統領・内閣の担当権限分担・議会承認・批准権限者','行政主導・選任制':'選任行政・代表評議機関・批准権限者'}[x]
def day(y,mo=1,d=1):
 assert 1<=mo<=12 and 1<=d<=[31,28,31,30,31,30,31,31,30,31,30,31][mo-1]
 return (y-2301)*365+sum([31,28,31,30,31,30,31,31,30,31,30,31][:mo-1])+d-1
# 13 charters, date proposals after present-state candidate version; not actual ratification.
charter=[];newprofiles={
'P143':(['participation_candidate','participation_candidate','observer_candidate','observer_candidate','participation_candidate','participation_candidate','participation_candidate'],'山浜水利・道路自治、給水観測と救援協力を優先'),
'P144':(['participation_candidate','participation_candidate','participation_candidate','observer_candidate','participation_candidate','participation_candidate','participation_candidate'],'共同給水・地域商工の契約照会、通商規格を優先'),
'P145':(['participation_candidate','participation_candidate','observer_candidate','observer_candidate','participation_candidate','participation_candidate','participation_candidate'],'小自治の共同貯留・市場・備蓄制度を優先'),
'P146':(['participation_candidate','participation_candidate','observer_candidate','open_invitation','participation_candidate','participation_candidate','participation_candidate'],'沿岸設備と内陸の補給・救援の協力を優先'),
'P147':(['participation_candidate','observer_candidate','participation_candidate','observer_candidate','participation_candidate','participation_candidate','participation_candidate'],'内陸の水利・生活支援・陸路の自治交流を優先')}
charterdocs=[]
for row in (P/'charters.txt').read_text().splitlines():
 oid,y0,fs,hq,title,structure,vote,mandate,budget,play=row.split('|');y=int(y0);founders=fs.split(',')
 assert all(version(c)<y for c in founders) and hq in founders
 if oid.startswith('IO'):assert all(legacy[c][oid]=='participation_candidate' for c in founders)
 else:assert all(c in org[oid]['invitation_scope'] for c in founders)
 doc=dict(organization_id=oid,version='v0.1-draft',name=org[oid]['name_ja'],title=title,scope=org[oid]['scope'],purpose=org[oid]['purpose'],founder_negotiation_candidates=founders,headquarters_country_candidate=hq,headquarters_seat_candidate=countries[hq]['seat_name'],headquarters_seat_id_candidate=countries[hq]['seat_id'],structure=structure,voting_rule=vote,mandate=mandate,operational_budget_categories=budget,player_experience=play,proposed_opening_year=y,signing_year_candidate=y+1,minimum_effective_year_candidate=y+3,entry_condition='本文版ハッシュ、代表権限、全創設参加候補の国内批准・拠出意思、実事務局を別確認。非批准国には拘束なし',withdrawal='365世界日通知候補。既存債務・受託物・継続契約・保護情報は経過措置。離脱だけで通貨や国境は変えない',staff='役職・権限・雇用・資金を個別台帳化、実員未設定',funding='承認枠内の各国拠出・事務予算、実金額未確定。徴税権なし',adopted=False)
 doc['text_sha256']=h(doc);charterdocs.append(doc)
 charter.append(dict(organization_id=oid,name=doc['name'],charter_title=title,scope=doc['scope'],founder_candidates=fs,headquarters_country=hq,headquarters_seat_candidate=doc['headquarters_seat_candidate'],opening_year=y,signature_year_candidate=y+1,earliest_effective_year=y+3,mandate=mandate,voting_rule=vote,funding_condition=doc['funding'],text_sha256=doc['text_sha256'],actual_legal_adoption=False,actual_headquarters=False))
assert len(charter)==13
write('13-charters.tsv',charter);(P/'13-charter-texts.json').write_text(json.dumps(charterdocs,ensure_ascii=False,indent=2)+'\n')
bychar={x['organization_id']:x for x in charter}
members=[];rf=[]
for co,x in countries.items():
 for ni in range(1,8):
  oid=f'IO{ni:02}';status=legacy[co][oid] if co in legacy else newprofiles[co][0][ni-1];ct=bychar[oid]
  founders=ct['founder_candidates'].split(','); earliest=max(ct['opening_year'],version(co)+1)
  members.append(dict(country_id=co,name=x['name'],organization_id=oid,participation_status_candidate=status,profile_source='W84/W101 legacy preserve' if co in legacy else 'new_5_individual_candidate',founder_negotiation_candidate=co in founders,earliest_discussion_year=earliest,earliest_accession_year=max(ct['earliest_effective_year'],version(co)+1),domestic_approval_route=approval(co),condition='invitation_discussion_only; separate consent, ratification, budget or observer rules',actual_member=False,actual_vote=False))
 previous=legacy[co]['geographic_forum'] if co in legacy else ''
 forum=previous or 'RF02';founder=co in bychar[forum]['founder_candidates'].split(',')
 rf.append(dict(country_id=co,name=x['name'],geography_label_candidate=region[co]['proposed_label'],prior_forum_invitation=previous,proposed_forum_invitation=forum,profile_source='old_invitation_preserved' if previous else 'new_invitation_only_not_membership',founder_negotiation_candidate=founder,earliest_discussion_year=max(version(co)+1,bychar[forum]['opening_year']),actual_member=False,domestic_approval_route=approval(co)))
assert len(members)==1239 and len(rf)==177
write('177-7-IO-profiles.tsv',members);write('177-RF-invitation-profiles.tsv',rf)
for oid in [x for x in org if x.startswith('RF')]:
 assert set(x['country_id'] for x in rf if x['prior_forum_invitation']==oid)==set(org[oid]['invitation_scope'])
# 6 currency unions, all old member/codes preserved, 40 distinct domestic approval paths.
unby={x['id']:x for x in unions};curby={x['currency_id']:x for x in cur['currencies']};curass={x['country_id']:x for x in cur['country_assignments']}
currdocs=[];curmembers=[];currows=[]
for s0 in (P/'currency-authored.txt').read_text().splitlines():
 uid,open0,clearing0,issue0,hq,title,history,authority,priority,order=s0.split('|');start,clear,issue=map(int,[open0,clearing0,issue0]);mem=order.split(',');u=unby[uid]
 assert set(mem)==set(u['members']) and hq in mem and all(version(co)<start for co in mem)
 doc=dict(currency_id=uid,organization_id='CO-'+uid,issuer_id=curby[uid]['issuer_candidate_id'],name=u['name'],code=u['code'],symbol=u['symbol'],minor_unit_exponent=u['minor'],members=mem,version='v0.1-draft',title=title,negotiation_year=start,clearing_trial_year=clear,issue_target_year=issue,headquarters_candidate_country=hq,headquarters_seat_candidate=countries[hq]['seat_name'],history=history,authority=authority,priority=priority,governance='各批准国1代表、事務規程3分の2。発行・資本・変更・加盟離脱の権限は全加盟国の明示批准を要する。発行主体のみ発行可能、残高・所有権・発行記録を保存',monetary_transition='共同決済清算の実証→準備金・決済流動性・旧債権債務照合→同一版批准→発行日案。換算率・外貨準備・金融安定性未検証、未批准国に法貨は成立しない',fiscal_boundary='国内税率・財政・福祉・通関・査証は独立。ローカル税財源の拠出は別承認',accounting='整数最小単位、発行と消却を別イベントとして記録。移転の純計増減0、通貨交換の各通貨元帳と明示レート。資産裏付け未確定',exit='365世界日の通知候補、旧通貨契約・現金・預金・債務・圏外決済の経過措置と清算を承認。当事国の通貨再設定は別版',actual_legal_tender=False)
 doc['text_sha256']=h(doc);currdocs.append(doc)
 currows.append(dict(currency_id=uid,code=u['code'],name=u['name'],issuer_id=doc['issuer_id'],countries=';'.join(mem),count=len(mem),negotiation_candidate_year=start,clearing_trial_candidate_year=clear,issue_candidate_year=issue,headquarters_country=hq,headquarters_seat_candidate=doc['headquarters_seat_candidate'],authority=authority,history=history,text_sha256=doc['text_sha256'],actual_issuer=False,actual_exchange_rate=False,adopted=False))
 # Draft schedule nights are year-granular; no claim of actual domestic enactment.
 for n,co in enumerate(mem):
  approval_y=start+2+(clear-start-4)*n//max(len(mem)-1,1);assert version(co)<start<approval_y<clear<issue
  assert curass[co]['primary_currency_id']==uid and countries[co]['currency_code']==u['code']
  curmembers.append(dict(country_id=co,name=countries[co]['name'],currency_id=uid,code=u['code'],current_version_candidate_year=version(co),consultation_candidate_year=start,domestic_approval_candidate_year=approval_y,ratification_candidate_year=approval_y+1,clearing_trial_candidate_year=clear,issue_effect_candidate_year=issue,government=countries[co]['government'],approval_route=approval(co),currency_legal_tender=False,subject_to_same_text_sha256=doc['text_sha256'],source_prior_id_preserved=True))
assert len(curmembers)==40 and len({x['country_id'] for x in curmembers})==40
assert len(currows)==6 and len(curby)==138
write('6-shared-currency-charters.tsv',currows);write('40-currency-member-schedules.tsv',curmembers);(P/'6-shared-currency-charter-texts.json').write_text(json.dumps(currdocs,ensure_ascii=False,indent=2)+'\n')
dossiers={}
for path in (B/'livs-history-society-r01').glob('country-dossier-*.jsonl'):
 for row in path.read_text().splitlines():
  x=json.loads(row);dossiers[x['country_id']]=x
curledger=[]
for co,x in countries.items():
 if co in curass:cid=curass[co]['primary_currency_id'];code=curass[co]['display_code'];name=curass[co]['currency_name_ja'];issuer=curby[cid]['issuer_candidate_id'];minor=curby[cid]['minor_unit_exponent']
 else:d=dossiers[co]['currency'];cid=d['id'];code=d['code'];name=d['name'];issuer='ISS-'+cid;minor=2
 assert code==x['currency_code']
 curledger.append(dict(country_id=co,name=x['name'],currency_id=cid,code=code,currency_name=name,issuer_candidate_id=issuer,minor_unit_exponent=minor,shared=cid.startswith('CU'),old_code_preserved=True,actual_legal_tender=False,actual_fx_rate=False))
assert len(set(x['currency_id'] for x in curledger))==143 and len(set(x['code'] for x in curledger))==143
write('177-currency-ledger.tsv',curledger)
print('charters',len(charter),'members',len(members),'currency',len(curmembers))
# Independently re-derive current 4-neighbour land contact, preserve legacy 359 pairs.
terr=np.load(B/g/'geo-source/territory.npz')['territorial_index_candidate'];land=np.load(B/g/'geo-source/territory.npz')['physical_land_candidate'].astype(bool)
grid={int(x['stable_grid_index']):x['country_id'] for x in geo.values()}
contact=C.Counter()
for axis in (0,1):
 nxt=np.roll(terr,-1,axis); ln=np.roll(land,-1,axis);ok=land&ln&(terr!=nxt)&np.isin(terr,list(grid))&np.isin(nxt,list(grid))
 if axis==0:ok[-1,:]=False
 aa=terr[ok].astype(np.int64);bb=nxt[ok].astype(np.int64);v,n=np.unique(np.minimum(aa,bb)*256+np.maximum(aa,bb),return_counts=True)
 for k,cnt in zip(v,n):contact[tuple(sorted((grid[int(k//256)],grid[int(k%256)])))]+=int(cnt)
prev_contact={tuple(sorted([x['country_a'],x['country_b']])):int(x['contact_faces']) for x in t(f+'present-land-contact.tsv')};assert dict(contact)==prev_contact and len(contact)==327 and sum(contact.values())==28180
oldpairs={tuple(sorted(x['parties'])):x for x in j(S/'legacy-bilateral.json')};assert len(oldpairs)==359
oldborder={k for k,x in oldpairs.items() if 'border_local_transport' in x['discussion_domains']};assert len(oldborder)==316
bil=t(f+'bilateral-event-15-drafts.tsv');bymap={tuple(sorted((x['country_a'],x['country_b']))):x for x in bil};assert len(bymap)==15 and set(bymap)<=set(contact)
allpairs=[]
for key in sorted(set(oldpairs)|set(contact)|set(bymap)):
 aa,bb=key;old=oldpairs.get(key);ev=bymap.get(key);domains=list(old['discussion_domains']) if old else []
 if key in contact and 'border_local_transport' not in domains:domains.append('border_local_transport')
 if ev:domains.append('specific_15_treaty_discussion')
 allpairs.append(dict(pair_id=old['id'] if old else 'BI-'+aa+'-'+bb,country_a=aa,name_a=countries[aa]['name'],country_b=bb,name_b=countries[bb]['name'],legacy_candidate=bool(old),old_border_agenda=key in oldborder,current_contact_faces=contact.get(key,0),current_border_candidate=key in contact,geometry_category='current_and_legacy_border' if key in contact and key in oldborder else ('new_current_border' if key in contact else ('old_border_geometry_not_current' if key in oldborder else 'nonborder_agenda_preserved')),prior_basis=';'.join(old['basis']) if old else '',discussion_domains=';'.join(domains),individual_treaty_event=ev['event_id'] if ev else '',minimum_modern_version_year=max(version(aa),version(bb)),actual_bilateral_relation=False,signed=False,ratified=False,effective=False,crossing_rights=False))
write('bilateral-integrated-pairs.tsv',allpairs)
# Concrete fifteen distinct texts and event plan. Every year/day is a draft, not an enacted treaty.
auth={x[0]:x[1:] for x in [v.split('|') for v in (P/'treaty-authored.txt').read_text().splitlines() if v]}
assert len(auth)==len(bil)==15
treaties=[];trdocs=[];tsteps=[]
for x in bil:
 key=x['event_id'];aa,bb=x['country_a'],x['country_b'];y=int(x['year']);title,scope,performance,lim=auth[key];assert y>max(version(aa),version(bb))
 ty='TR-'+key.replace('BIL-DRAFT-','');sig=(y+1,4,1);dom=(y+2,7,1);rat=(y+3,10,1);eff=(y+4,1,1);assert day(*sig)<day(*dom)<day(*rat)<day(*eff)<0
 doc=dict(treaty_id=ty,version='v0.1-draft',name=title,prior_discussion_event_id=key,parties=[aa,bb],discussion_year=y,perspective_a=x['perspective_a'],perspective_b=x['perspective_b'],scope=scope,performance_conditions=performance,limitation=lim,signature_candidate_date=list(sig),domestic_approval_candidate_date=list(dom),ratification_candidate_date=list(rat),earliest_effective_candidate_date=list(eff),approval_authorities={aa:approval(aa),bb:approval(bb)},rights='対象本文の各条款・附属書の範囲に限定。国内法・権限・財源・実施設が必要',withdrawal_notice_world_days=365,withdrawal_legacy_commitment='発効中に成立済みの適法契約・受領物・費用義務を経過措置に記録',document_dispute='担当機関の照会→当事者間協議→明示合意がある場合のみ調停。強制権を付与しない',conditions_preexisting=x['condition'],actual_route=False,signed=False,ratified=False,effective=False)
 doc['text_sha256']=h(doc);trdocs.append(doc)
 treaties.append(dict(treaty_id=ty,title=title,discussion_event_id=key,country_a=aa,country_b=bb,discussion_year=y,signature_candidate='-'.join(map(str,sig)),domestic_approval_candidate='-'.join(map(str,dom)),ratification_candidate='-'.join(map(str,rat)),effect_candidate='-'.join(map(str,eff)),effect_world_day=day(*eff),text_sha256=doc['text_sha256'],performance_conditions=performance,limitations=lim,actual_signed=False,actual_ratified=False,actual_effective=False))
 for co in [aa,bb]:
  for phase,date in [('signature',sig),('domestic_approval',dom),('ratification',rat)]:
   tsteps.append(dict(treaty_id=ty,country_id=co,phase=phase,year=date[0],month=date[1],day=date[2],world_day=day(*date),required_version=doc['text_sha256'],required_domestic_authority=approval(co),actual_record=False))
 tsteps.append(dict(treaty_id=ty,country_id='joint',phase='effective_if_all_gates',year=eff[0],month=eff[1],day=eff[2],world_day=day(*eff),required_version=doc['text_sha256'],required_domestic_authority='双方の批准・有効日・条約条件',actual_record=False))
write('15-treaty-design-candidates.tsv',treaties);write('105-treaty-lifecycle-candidates.tsv',tsteps);(P/'15-treaty-texts.json').write_text(json.dumps(trdocs,ensure_ascii=False,indent=2)+'\n')
# Older exchanges and bridges: preserve source time, geography sensitivity, route/capacity still unverified.
exchange=t(w+'exchange-ledger.tsv');bridge=t(w+'bridge-drafts.tsv');topo={x['id']:x for x in t(m+'exchange-16-current-topology.tsv')};sea={x['id']:x for x in t(m+'sea-route-comparison.tsv') if x['profile']=='open_ocean'};landroutes={x['id']:x for x in t(m+'land-route-comparison.tsv') if x['profile']=='grade06'}
exc=[]
for x in exchange+bridge:
 k=x['id'];q=topo[k];connected=q['current_land_connected']=='True';profile='grade06' if connected else 'open_ocean'
 if connected:
  rd=landroutes.get(k);km=rd['distance_km'] if rd and rd['path_found']=='1' else '';status='land_grade06_candidate' if km else 'land_grade06_no_shape'
 else:
  rd=sea.get(k);km=rd['distance_km'] if rd else '';status=rd['status'] if rd else 'unverified'
 exc.append(dict(exchange_id=k,from_region=q['region_a'],to_region=q['region_b'],legacy_year=x.get('year',''),bridge_relative_year_candidate=x.get('proposed_relative_year',''),description=x.get('name',x.get('why','')),record_content=x.get('content',x.get('why','')),modern_shape_status=status,modern_shape_distance_km=km,shape_profile=profile,actual_ancient_route=False,actual_ancient_exchange=False,actual_treaty=False))
assert len(exc)==16
write('16-historical-exchange-audit.tsv',exc)
print('bilateral',len(allpairs),'old',len(oldpairs),'contact',len(contact),'oldborder retained',len(oldborder&set(contact)),'new current',len(set(contact)-oldborder),'old border missing',len(oldborder-set(contact)),'treaties',len(treaties),'exchange',[(x['exchange_id'],x['modern_shape_status'],x['modern_shape_distance_km']) for x in exc])
notes=dict(s.split('|',1) for s in (P/'currency-member-notes.txt').read_text().splitlines())
assert set(notes)=={x['country_id'] for x in curmembers}
for x in curmembers:x['individual_accession_issue']=notes[x['country_id']]
write('40-currency-member-schedules.tsv',curmembers)
# Per-world founding charters and RF budgets: operating resources must be approved/available.
funds=[]
for x in charterdocs:
 # Example cost allocation policy, no actual amounts/treasury.
 funds.append(dict(organization_id=x['organization_id'],budget_period='one world year',draft_budget_rule='annual_authorized_cost = approved_staff + approved_facility + approved_contract + approved_reserve; member_appropriation_sum>=authorized_cost before commitments',contribution_weight_proposal='50% equal approved participant share + 50% based on verified assessable capacity; observer fee only if separately agreed',budget_categories=x['operational_budget_categories'],rule='world institution has no domestic tax authority; no auto transfer; material capacity and contract obligation checked',approval_required=True,actual_budget_amount=None,actual_staff_count=None))
write('13-budget-governance-candidates.tsv',funds)
settle=[]
for x in cur['international_settlement_candidates']:
 q=curby[x['currency_id']];settle.append(dict(currency_id=x['currency_id'],name=q['name_ja'],code=q['code'],purpose=x['use'],denomination_for_contract_only=True,global_legal_tender=False,actual_liquidity=False,actual_exchange_rate=False))
write('5-international-settlement-candidates.tsv',settle)
# Country-specific 5 new profile reason attached as separate explanatory record; not automatic RF membership.
write('5-new-country-international-rationales.tsv',[dict(country_id=co,name=countries[co]['name'],geographic_region=region[co]['proposed_label'],forum_invitation_candidate='RF02',currency_code=countries[co]['currency_code'],prior_missing_W101=True,individual_reason=v[1],actual_member=False) for co,v in newprofiles.items()])
# Synthetic scenario fixtures: criteria and counterexamples of lifecycle; no execution against game runtime.
checks=[]
def test(name,actual,expected):
 checks.append(dict(check=name,actual=str(actual),expected=str(expected),pass_check=actual==expected,scope='synthetic_design_contract'))
def effect(t, now, signatures, domestic, ratifies, version_hash, rights=True):
 required=set(t['parties'])
 return bool(rights and version_hash==t['text_sha256'] and required<=set(signatures) and required<=set(domestic) and required<=set(ratifies) and now>=day(*t['earliest_effective_candidate_date']))
for x in trdocs:
 parts=x['parties'];d=day(*x['earliest_effective_candidate_date']);ha=x['text_sha256'];tid=x['treaty_id']
 test(tid+' signed_only',effect(x,d,parts,[],[],ha),False)
 test(tid+' domestic_only',effect(x,d,parts,parts,[],ha),False)
 test(tid+' one_ratifies',effect(x,d,parts,parts,parts[:1],ha),False)
 test(tid+' wrong_version',effect(x,d,parts,parts,parts,'other'),False)
 test(tid+' before_effect',effect(x,d-1,parts,parts,parts,ha),False)
 test(tid+' at_effect',effect(x,d,parts,parts,parts,ha),True)
 test(tid+' authority_missing',effect(x,d,parts,parts,parts,ha,False),False)
def shared_issue(t,day_now,approved,clearing_ready,reserve_verified,issuer,hash0):
 return day_now>=day(t['issue_target_year']) and set(t['members'])<=set(approved) and clearing_ready and reserve_verified and issuer==t['issuer_id'] and hash0==t['text_sha256']
for x in currdocs:
 members0=x['members'];d=day(x['issue_target_year']);hh=x['text_sha256'];iss=x['issuer_id'];u=x['currency_id']
 for k,args,expected in [
 ('one_missing',(d,members0[:-1],True,True,iss,hh),False),('before_issue',(d-1,members0,True,True,iss,hh),False),('clearing_missing',(d,members0,False,True,iss,hh),False),('reserve_missing',(d,members0,True,False,iss,hh),False),('wrong_issuer',(d,members0,True,True,'other',hh),False),('wrong_hash',(d,members0,True,True,iss,'other'),False),('all_ready',(d,members0,True,True,iss,hh),True)]:
  test(u+' '+k,shared_issue(x,*args),expected)
# Distinct guards from F09/F10/F07/F02.
def vote_status(status,authority,active):return status=='member' and authority and active
def tariff_right(active,eligible,origin,exact_version):return active and eligible and origin and exact_version
def migration_permission(application,approved,route,capacity):return application and approved and route and capacity
def shipment(src,count,budget,route,recipient):
 if not (budget and route and recipient and 0<count<=src):return (src,0)
 return (src-count,count)
test('observer_no_vote',vote_status('observer',True,True),False);test('member_no_authority',vote_status('member',False,True),False);test('member_authorized_vote',vote_status('member',True,True),True)
test('common_currency_no_tariff',tariff_right(False,True,True,True),False);test('effective_agreement_eligible_tariff',tariff_right(True,True,True,True),True);test('wrong_origin',tariff_right(True,True,False,True),False)
test('membership_no_entry',migration_permission(True,False,True,True),False);test('permit_no_route',migration_permission(True,True,False,True),False);test('permit_route_no_capacity',migration_permission(True,True,True,False),False);test('all_entry_conditions',migration_permission(True,True,True,True),True)
test('relief_no_route',shipment(100,30,True,False,True),(100,0));test('relief_no_budget',shipment(100,30,False,True,True),(100,0));test('relief_no_recipient',shipment(100,30,True,True,False),(100,0));test('relief_finite_inventory',shipment(100,130,True,True,True),(100,0));test('relief_conservation',shipment(100,30,True,True,True),(70,30))
def post_withdrawal(contract_day,effective,notice,notice_days,now):
 exit_day=notice+notice_days
 return effective<=contract_day<exit_day and contract_day<=now
test('withdrawal_prior_contract_survives',post_withdrawal(400,100,300,365,700),True)
test('withdrawal_new_contract_not_covered',post_withdrawal(700,100,300,365,700),False)
assert all(x['pass_check'] for x in checks)
write('synthetic-guard-checks.tsv',checks)
# Verify all new candidates preserved ID, date ordering, participation status, and no actual adoption.
assert all(x['earliest_accession_year']>version(x['country_id']) for x in members)
assert all(not x['actual_member'] for x in members+rf) and all(not x['actual_effective'] for x in treaties)
assert all(x['ratification_candidate_year']<x['clearing_trial_candidate_year']<x['issue_effect_candidate_year'] for x in curmembers)
audit=dict(world_countries=177,original_io_and_rf=13,currency_cooperation_authorities=6,world_io=7,regional_forums=6,old_IO_profiles_preserved=172*7,new_IO_profiles=35,total_IO_profiles=1239,regional_forum_invitation_profiles=177,new_RF02_invitation_proposals=5,old_currency_codes=138,currency_codes=143,shared_currency_group_count=6,shared_currency_member_count=40,independent_currency_country_count=137,international_settlement_candidates=5,legacy_bilateral_discussions=359,current_land_contacts=327,current_contact_faces=sum(contact.values()),legacy_border_intersection=len(oldborder&set(contact)),new_current_border_pairs=len(set(contact)-oldborder),integrated_bilateral_discussion_pairs=len(allpairs),specific_treaty_texts=15,treaty_lifecycle_records=len(tsteps),previous_exchange_records=14,bridge_proposals=2,modern_exchange_land_grade06=sum(x['modern_shape_status']=='land_grade06_candidate' for x in exc),modern_exchange_land_grade06_no_shape=sum(x['modern_shape_status']=='land_grade06_no_shape' for x in exc),modern_exchange_sea_shapes=sum(x['shape_profile']=='open_ocean' and bool(x['modern_shape_distance_km']) for x in exc),synthetic_contract_checks=len(checks),synthetic_pass=sum(x['pass_check'] for x in checks),actual_treaty_effective=0,actual_io_members=0,actual_currency_legal_adoption=0,actual_headquarters=0,actual_funding=False,actual_fx=False,actual_route=False,production_authorization=False)
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
inputs=[g+'all-177-index.tsv',g+'geo-177-crosswalk.tsv',g+'geo-source/territory.npz',l+'countries-177-lineage.tsv',r+'177-region-ledger.tsv','livs-history-society-r01/source/international.tsv',f+'present-land-contact.tsv',f+'bilateral-event-15-drafts.tsv',w+'exchange-ledger.tsv',w+'bridge-drafts.tsv',m+'exchange-16-current-topology.tsv',m+'sea-route-comparison.tsv',m+'land-route-comparison.tsv']
# Keep only five dossier rows used by the new currency ledger in source snapshot? For standalone replay, retain all 15 files as original.
inputs+= [str(x.relative_to(B)) for x in sorted((B/'livs-history-society-r01').glob('country-dossier-*.jsonl'))]
(P/'source-hashes.json').write_text(json.dumps({k:hashlib.sha256((B/k).read_bytes()).hexdigest() for k in inputs},indent=2)+'\n')
(P/'legacy-git-source-hashes.json').write_text(json.dumps(dict(commit='ee9915224f9f28dfdd195f54ce4dc89c84675bfe',git_blob_sha1={**orig,'livs-history-society-r01/source/international.tsv':'0d7602e0f133251af124b6f654467b393b3e400a'}),indent=2)+'\n')
print(json.dumps(audit,ensure_ascii=False,indent=2))
