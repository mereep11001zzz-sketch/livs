import json,pathlib,sys
p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '../../parallel-r01')
old=p/'readback/restored/root/GAP-EVIDENCE-UPDATE.json'
d=json.loads(old.read_text())
groups={
 'climate':('W07 W10 N03 N04 N05 N06 N07 N08 U08 U11','../climate/README.md; REMAP-BOUNDARY.md; COUPLING-BOUNDARY.json'),
 'supply':('N02 N04 N06 O05 O08 A10 S09 S14','../supply/README.md'),
 'representative':('W03 W04 L03 L07 L08 L16 O04 O07 A01 A03 A11 U07 U10 U11','../representative/README.md'),
 'contract':('W01 W02 W04 W05 W10 S05 T02 T04 T08 U06 U09 U11','../contract/README.md'),
 'clock':('W01 A01 A04 A07 A08 A09 T01 T02 T04 T05 T08','CLOCK-BOUNDARY.md')}
for r in d['rows']:
 k=r['gap_id'].replace('GAP-','')
 r['r02_evidence']=[{'track':g,'source':l,'status':'limited_design_evidence_only'} for g,(ids,l) in groups.items() if k in ids.split()]
 r['r02_closed']=False
d['r02_evidence_linked']=sum(bool(r['r02_evidence']) for r in d['rows'])
d['r02_newly_closed']=0;d['r02_new_skill_recognized']=0
d['r02_skill_note']='125 candidate inventory, prior 3 limited-scope recognitions unchanged; no new qualification.'
pathlib.Path('GAP-EVIDENCE-UPDATE.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print('99 retained,',d['r02_evidence_linked'],'linked, 0 closed')
