from pathlib import Path
import json,csv,hashlib,collections
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
def read(p):return json.loads(p.read_text())
def tab(p):return list(csv.DictReader(open(p),delimiter='\t'))
c=tab(D/'world-cities-r01/countries.tsv');hubs={a['hub_id']:a for a in tab(D/'world-cities-r01/urban-centers.tsv')}
protos={x['id']:x for x in read(D/'world-nations-r01/nations-review.json')['countries']}
# Separate axes: head of state and executive accountability vs regional distribution of power.
forms={
'PR':dict(ja='議会共和制',head='議会等による儀礼的元首選出候補',executive='議会の信任を要する首相・内閣',selection='parliament_confidence',legislature='elected',participation='議会選挙・地方選挙・請願',removal='不信任・責任手続と交代'),
'PE':dict(ja='大統領制',head='直接選挙の大統領',executive='大統領と任命された政府、議会とは別の任期/信任',selection='direct_presidential',legislature='elected',participation='大統領選挙・議会選挙・地方参加',removal='任期・憲法上の解任手続'),
'SP':dict(ja='半大統領制',head='直接選挙の大統領',executive='大統領と議会に責任を持つ首相・内閣の権限を分ける',selection='dual_executive',legislature='elected',participation='大統領・議会・地域選挙',removal='大統領と内閣の異なる任期/責任手続'),
'CM':dict(ja='立憲君主・議会制',head='憲章で権限を限定された世襲の象徴的元首',executive='議会信任に基づく首相・内閣',selection='parliament_confidence',legislature='elected',participation='議会選挙・地方選挙・請願',removal='内閣不信任、元首は法に基づく継承'),
'CO':dict(ja='合議・評議会制',head='議長又は共同評議会',executive='代表評議会の複数者による合議',selection='council_collective',legislature='regional_mixed',participation='地域代表選出・議会/評議会',removal='代表任期・評議会の信任/解任'),
'CA':dict(ja='行政主導・選任制',head='制度による元首職選任候補',executive='議会・選任機関を介して選任された執行部、強い行政権を制度で定義',selection='assembly_appointment',legislature='elected_and_appointed',participation='制度上認められた選挙・代表・請願・審査',removal='法定任期・選任機関の責任/解任手続')
}
territorial={
'F':dict(ja='連邦制',regional_authority='構成地域の固有権限と連邦の共有権限を憲章で定義',local='地域と自治体の権限は両レベルの規則',amendment='国の議決+構成地域の承認'),
'D':dict(ja='地方自治・分権型',regional_authority='国の基本法と地域自治憲章による委任/保障された権限',local='自治体が担当する分野を個別定義',amendment='自治範囲に関する地域協議又は承認'),
'U':dict(ja='単一・中央集権型',regional_authority='国の行政権限を地域機関が執行; 地域自治の範囲は法律で定義',local='国法に沿った自治体委任',amendment='国の法定手続'),
'S':dict(ja='小規模単一・共同自治型',regional_authority='小規模地域・島嶼の共同自治や統合行政',local='共同事務・協約、地域の役割',amendment='国の法定手続と必要な地域合意')
}
# 30 previous prototype directions retained verbatim, concrete institutional forms are new candidates.
manual=[
('SP','F'),('PR','D'),('PR','F'),('CO','D'),('CM','D'),('CA','U'),('PR','D'),('CM','D'),('CO','F'),('PR','F'),('CM','D'),('PR','D'),('PR','D'),('SP','D'),('PE','D'),('PE','F'),('CO','D'),('CO','F'),('PE','U'),('PR','F'),('PE','F'),('PE','D'),('PR','D'),('SP','D'),('CO','D'),('PE','F'),('PR','D'),('CM','F'),('SP','D'),('CM','D')]
# Alternative government seats separate from preexisting economic primary city. All are existing hub IDs;
# names are proposals only, not yet adopted by WORLD73 city ledger.
alts={
 'N01':('N01-U04','ノルヴィグ','Norvig'),
 'N02':('N02-U03','ラザル','Razar'),
 'N03':('N03-U06','アーシャナ','Arshana'),
 'N04':('N04-U03','ソナデル','Sonadel'),
 'N06':('N06-U03','ヨウレン','Youren'),
 'N07':('N07-U03','ハンユル','Hanyul'),
 'N17':('N17-U02','ナシェラ','Nashera'),
 'N18':('N18-U03','ムロンバ','Muromba'),
 'N21':('N21-U03','フェアリッジ','Fairidge'),
 'N23':('N23-U04','グレイハーバー','Greyharbor'),
 'N26':('N26-U06','カンポ・ルゼル','Campo Luzel'),
 'N28':('N28-U06','グレイウォルド','Greywold')
}
def rng(id):
 return np.random.default_rng(int.from_bytes(hashlib.sha256(('LIVS-W80:'+id).encode()).digest()[:8],'little'))
rows=[]
for i,x in enumerate(c):
 id=x['id'];p=int(x['population']);area=float(x['land_km2']);rr=rng(id)
 if i<30:form,terr=manual[i]
 else:
  form=str(rr.choice(list(forms),p=[.27,.24,.15,.13,.10,.11]))
  if p<100000 or area<500:terr=str(rr.choice(['S','U','D'],p=[.65,.25,.10]))
  elif area>50000 and p>2000000:terr=str(rr.choice(['F','D','U'],p=[.44,.32,.24]))
  else:terr=str(rr.choice(['F','D','U','S'],p=[.08,.43,.43,.06]))
 chambers=2 if terr=='F' or (p>3_000_000 and rr.random()<.50) else 1
 # Legislative representative composition, selection and executive are distinct.
 alt=alts.get(id)
 seat,ja,en=alt if alt else (x['primary_hub'],x['primary_city_ja'],x['primary_city_en'])
 assert hubs[seat]['country_id']==id
 # Different centers of administration, finance, judiciary may follow. No administrative land/building capacities asserted.
 h=hubs[seat]
 # Constitutional threshold proposals, not actual enactment. Council/compact options may allow community ratification.
 amd='国議会の特別多数（候補2/3）＋地域承認' if terr=='F' else ('国議会の特別多数（候補2/3）＋住民承認手続候補' if form in ['PR','CM','CO'] else '国議会の特別多数（候補2/3）＋公布/審査手続')
 rows.append(dict(country_id=id,country_ja=x['country_ja'],population=p,urban_population=int(x['urban_population']),constitutional_form_id=form,constitutional_form_ja=forms[form]['ja'],territorial_form_id=terr,territorial_form_ja=territorial[terr]['ja'],head_of_state=forms[form]['head'],executive_selection=forms[form]['selection'],executive=forms[form]['executive'],legislature_chambers=chambers,legislature_composition=forms[form]['legislature'],participation=forms[form]['participation'],removal=forms[form]['removal'],constitutional_amendment=amd,regional_authority=territorial[terr]['regional_authority'],local_authority=territorial[terr]['local'],government_seat_id=seat,government_seat_ja=ja,government_seat_en=en,government_seat_coord=[float(h['longitude']),float(h['latitude'])],primary_economic_hub=x['primary_hub'],seat_is_primary=(seat==x['primary_hub']),prior_political_direction=protos[id]['political_direction'] if id in protos else None,basis='WORLD69 political direction preserved; constitutional structure proposed' if id in protos else 'reproducible diverse design prior; geography only broad scale, national history must replace this assumption',public_services_or_actual_rights_verified=False,sovereignty_or_constitution_adopted=False,capital_adopted=False))
assert len(rows)==172 and sum(r['population'] for r in rows)==500_000_000
assert len(set(x['government_seat_id'] for x in rows))==172 and len(set(x['government_seat_ja'] for x in rows))==172
count=collections.Counter(x['constitutional_form_id'] for x in rows);tc=collections.Counter(x['territorial_form_id'] for x in rows)
v=dict(status='fictional constitutional and administrative candidates, not actual law or sovereign governments',countries=172,population=500_000_000,urban_population=sum(x['urban_population'] for x in rows),constitutional_models=dict(count),territorial_models=dict(tc),government_seats=172,government_seats_separate_from_primary_economic_hub=sum(not x['seat_is_primary'] for x in rows),prior_political_directions_preserved=30,real_world_government_assignments_imported=False,actual_law_or_capital_adopted=False,actual_public_services_verified=False)
(P/'governance-templates.json').write_text(json.dumps(dict(forms=forms,territorial=territorial),ensure_ascii=False,indent=2)+'\n')
(P/'country-governance-candidates.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
(P/'review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
with (P/'country-governance-candidates.tsv').open('w') as f:
 fields=['country_id','country_ja','constitutional_form_id','constitutional_form_ja','territorial_form_id','territorial_form_ja','legislature_chambers','government_seat_id','government_seat_ja','primary_economic_hub','seat_is_primary','population','prior_political_direction']
 w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',extrasaction='ignore');w.writeheader();w.writerows(rows)
print(v)
