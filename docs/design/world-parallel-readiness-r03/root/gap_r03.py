from pathlib import Path
import json
P=Path(__file__).resolve().parent; R=P.parents[1]/'parallel-r02'
d=json.loads((R/'root/GAP-EVIDENCE-UPDATE.json').read_text())
groups={
 'climate':('W07 W10 N03 N04 N05 N06 N07 N08 U08 U11','../climate/README.md; AREA-CROSS.json'),
 'supply':('N02 N04 N06 O05 O08 A10 S09 S14','../supply/README.md; SUPPLY-CROSS.json'),
 'representative':('W03 W04 L03 L07 L08 L16 O04 O07 A01 A03 A11 U07 U10 U11','../representative/README.md'),
 'contract':('W01 W02 W03 W04 W05 W10 O04 O06 S05 T02 T04 T08 U06 U09 U11','../contract/README.md'),
 'episode':('W01 W02 W04 W05 A01 A03 A11 T01 T02 T04 T08','EPISODE-BOUNDARY.md')}
for r in d['rows']:
 k=r['gap_id'].replace('GAP-','')
 r['r03_evidence']=[{'track':g,'source':l,'status':'limited_design_evidence_only'} for g,(ids,l) in groups.items() if k in ids.split()]
 r['r03_closed']=False
d['r03_evidence_linked']=sum(bool(r['r03_evidence']) for r in d['rows'])
d['r03_newly_closed']=0;d['r03_new_skill_recognized']=0
d['r03_skill_note']='125 candidate inventory, prior 3 limited-scope recognitions unchanged; no new qualification.'
assert len(d['rows'])==99
(P/'GAP-EVIDENCE-UPDATE.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print('99 retained',d['r03_evidence_linked'],'linked 0 closed')
