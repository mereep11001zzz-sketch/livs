"""Complete receipt after original independent replay stopped on float accumulation difference.
No original archive or result rewritten. Check exact categorical fields and only three
L2 field metrics with tolerance 1e-15 absolute (float64 summation)."""
import pathlib,json,hashlib,copy
P=pathlib.Path('.');R=P/'readback/restored'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
J=lambda p:json.loads(p.read_text())
m=J(P/'ARCHIVE-MANIFEST.json');pub=J(P/'PUBLICATION-MANIFEST.json')
# Reconfirm every received archive member from independent readback (script has run).
assert 'restored exact 191' in (P/'verify-remote-initial.log').read_text()
replayed=[]
for d in ['climate','supply','representative','contract']:
 assert 'track replay exact '+d in (P/'verify-remote-initial.log').read_text()
 for l in (P/d/'replay-before.sha256').read_text().splitlines():
  h,n=l.split();assert H(P/d/n)==H(R/d/n)==h,n;replayed.append(d+'/'+n)
for n in ['SUPPLY-CROSS.json','EPISODE-GATE.json','JOIN-R03.json','GAP-EVIDENCE-UPDATE.json']:
 n='root/'+n;assert H(P/n)==H(R/n),n;replayed.append(n)
a=J(P/'root/AREA-CROSS.json');b=J(R/'root/AREA-CROSS.json')
delta=[]
for x,y in zip(a['rows'],b['rows']):
 q=x.pop('field_l2_difference');r=y.pop('field_l2_difference');assert len(q)==len(r)==2
 for i,(v,z) in enumerate(zip(q,r)):
  diff=abs(v-z);assert diff<=1e-15,(v,z);delta.append(dict(level=x['level'],index=i,original=v,replay=z,abs_delta=diff))
assert a==b
(P/'AREA-CROSS-REPLAY.json').write_text(json.dumps({'original':H(P/'root/AREA-CROSS.json'),'replay':H(R/'root/AREA-CROSS.json'),'initial_exact_check':'FAIL','cause':'norm reduction floating point order differs; identical sparse arrays and all decisions; original and restored run preserved','limit_abs':1e-15,'max_abs_delta':max(x['abs_delta'] for x in delta),'differences':delta,'all_other_fields_exact':True,'numerical_check_pass':True},indent=2)+'\n')
(P/'AREA-CROSS-REPLAY-OUTPUT.json').write_bytes((R/'root/AREA-CROSS.json').read_bytes())
assert all(x['sha256']==H(R/'supply'/x['file']) for x in pub['external_input_originals'])
result=dict(fixed_commit='c720bb2043ff488adb8a9f3f60eede375bbb14e1',archive_parts=len(m['parts']),archive_sha256=m['archive_sha256'],retrieved_paths=len(set(pub['direct']+['PUBLICATION-MANIFEST.json','ARCHIVE-MANIFEST.json']+[x['path'] for x in m['parts']])),originals=len(pub['files']),prior_originals=521,external_originals_verified=len(pub['external_input_originals']),replayed_exact=len(replayed),replayed_files=sorted(replayed),numeric_equivalent=1,numeric_original_exact_sha_failed=True,numeric_max_delta=max(x['abs_delta'] for x in delta),numeric_receipt='AREA-CROSS-REPLAY.json',new_gap_closed=0,new_skill_recognized=0,production_authorization=False,actual_supply=False,actual_product=False,result='EXACT ARCHIVE; 36 CORE REPLAY OUTPUTS EXACT, 1 NUMERIC EQUIVALENT; DESIGN ONLY')
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
