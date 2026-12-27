import csv, pathlib, json, hashlib, sys
root=pathlib.Path(__file__).resolve().parent
src=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else root.parent/'world-playable-foundation-r01/w142-root/catalog-status.csv'
r=list(csv.DictReader(src.open()))
roles={
'A01':'V02 P01',
'A02':'V01 V05 V11 V12',
'A03':'V03 V04',
'A04':'M02',
'A05':'M01 M03 M05 M06',
'A06':'M04 M08',
'A07':'M07 SW55',
'A08':'V10 M09 M10 M11 M12',
'A09':'M13 E07 E08',
'A10':'M15 M16 M17',
'A11':'M18 M19 SW19 SW20 SW21 SW22',
'A12':'M20 M21 M22 SW23 SW12',
'A13':'M23 M24',
'A14':'M14 M25 E02 E03',
'A15':'E06 E09 E10 SW24',
'A16':'V08 E01 E04 E13 E21',
'A17':'E05 E15 E16 E17 E18 SW01 SW02 SW03 SW04 SW05 SW06 SW07 SW08 SW10 SW43 SW46 SW59',
'A18':'SW13 SW14 SW15 SW44 SW50',
'A19':'SW11 SW16 SW17 SW18 SW48 SW49 SW51',
'A20':'E14 SW26 SW27 SW28 SW29 SW30 SW31 SW32 SW54 SW56 SW57 SW58',
'A21':'SW25 SW33 SW34 SW35 SW36 SW37 SW38 SW45 SW53',
'A22':'V09 SW39 SW40 SW41 SW42 SW47 SW52',
'A23':'E11 E12',
'A24':'E19 P03 P05 P06 P07',
'A25':'V06 P02 P04 SW09',
'A26':'V07 E20 P08',
}
assign={}
for a, ids in roles.items():
    for i in ids.split():
        assert i not in assign, ('duplicate', i)
        assign[i]=a
source_ids=[x['id'] for x in r]
assert len(source_ids)==125 and len(set(source_ids))==125
assert set(assign)==set(source_ids), ('missing',set(source_ids)-set(assign),'unknown',set(assign)-set(source_ids))
assert len(roles)==26
headers=['ID','能力名','区分','主担当','下流依存条件','必須合格条件','従来状態','限定認定（従来）','独立検証担当']
with (root/'担当割当.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(headers)
    for x in r:
        w.writerow([x['id'],x['name'],x['scope'],assign[x['id']],x['dependencies'],x['acceptance'],x['broad_status'],x['limited_qualification'],'統括＋別専門職' if assign[x['id']]=='A25' else 'A25'])
out=list(csv.DictReader((root/'担当割当.csv').open(encoding='utf-8-sig')))
assert [x['ID'] for x in out]==source_ids
for a,b in zip(r,out):
    assert b['従来状態']==a['broad_status']
    assert b['限定認定（従来）']==a['limited_qualification']
    assert b['必須合格条件']==a['acceptance']
    assert b['下流依存条件']==a['dependencies']
    assert b['主担当']!=b['独立検証担当']
report={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'source_count':len(r),'assignment_count':len(out),'distinct_ids':len(set(x['ID'] for x in out)),'primary_roles':len(roles),'role_counts':{a:len(ids.split()) for a,ids in roles.items()},'unassigned':[],'duplicate':[],'limited_existing':sum(bool(x['limited_qualification']) for x in r),'changed_acceptance_count':0,'new_skill_certification_count':0,'scope':'担当台帳の整合のみ。実際の26職種稼働やスキル認定ではない。'}
(root/'割当検査.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(report,ensure_ascii=False))
