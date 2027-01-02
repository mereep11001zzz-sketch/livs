import json, pathlib, hashlib, csv, math, subprocess, tempfile
from pathlib import Path
E=Path('evidence')
checks=[]
def ck(name,v):checks.append(dict(name=name,pass_=bool(v)))
def rows(name):return [json.loads(x) for x in (E/name/'trace.jsonl').read_text().splitlines()]
def ticks(rs):return [x for x in rs if x['advanced']]
def st(name):return json.loads((E/name/'task-stats.json').read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=['A-main19','A-contention19','A-important19','A-cross19','A-cross-uncontrolled19','B-other19']
for name in names:
 rs=rows(name);ts=ticks(rs);final=st(name)
 ck(name+' sequential physical tick', [x['tick'] for x in ts]==list(range(1,len(ts)+1)))
 ck(name+' exact shared clock', all(x['clock'][1]==x['tick'] and x['clock'][2]==5832819600+24*x['tick'] for x in rs))
 ck(name+' same body IDs',all(x['bodies'][2]['id']=='liv:w131-aya' and x['bodies'][5]['id']=='liv:w131-ren' and x['bodies'][3]['id']!=x['bodies'][4]['id'] and x['design']=='design:household-box:v1' for x in rs))
 ck(name+' one hold per actor',all(not x['slots'][0][0] or not x['slots'][1][0] or x['slots'][0][0]!=x['slots'][1][0] for x in rs))
 ck(name+' pose finite',all(math.isfinite(n) for x in ts for b in x['bodies'] for n in b['pose']))
 ck(name+' force bounds',all(math.hypot(*x['cmd'][:2])<=1200 and math.hypot(*x['cmd'][2:])<=1200 for x in ts))
 ck(name+' clock state digest',digest(E/name/'state.txt')==(E/name/'state.txt.sha256').read_text().strip())
 r=json.loads((E/name/'render-stats.json').read_text());ck(name+' zero render diff',r['color_diff']==r['depth_diff']==r['native_diff']==0)
 ck(name+' ledger physical count',len(list(csv.DictReader((E/name/'render-ledger.tsv').open(),delimiter='\t')))==len(ts)+1)
main=rows('A-main19');m=st('A-main19')
design=json.loads(Path('input/R19-instance-design.json').read_text())
ck('same explicit versioned design two stable instance ids',design['instances'][0]['id']!=design['instances'][1]['id'] and all(x['design']==design['design_id'] and x['slot']==1 for x in design['instances']))
for inst in design['instances']:
 ck('actual trace stable instance '+str(inst['id']),all(x['bodies'][inst['ledger_body_index']]['id']==inst['entity_id'] and x['design']==inst['design'] for x in main))
ck('two independent simultaneous grants',any(x['codes']==[0,0] and x['slots'][0][0]==1 and x['slots'][1][0]==2 for x in main))
ck('two actual simultaneous drives and contacts',sum(x['action']=='F' and all(v>0 for v in x['drive_N']) and any(x['pair_contacts'][2:4]) and any(x['pair_contacts'][8:10]) for x in main)>0)
ck('two independent receipts',sorted(p['receipt'] for p in m['proofs'] if p['receipt'])==[190031,190032])
ck('receipt exact duplicate',sum(x['result']=='duplicate' for x in main)==1)
ck('cross actor release denial',any(x['action']=='R' and x['actor']==2 and x['rc']<0 and x['slots'][0][0]==1 for x in main))
ck('local invisible and visible cues',any(x['action']=='O' and x['cues']==[0,0] for x in main) and any(x['action']=='O' and x['cues'][0]==1 for x in main))
con=rows('A-contention19');c=st('A-contention19')
ck('exclusive competing batch one winner',any(sorted(x['codes'])==[0,1] and x['slots'][0][0] and not x['slots'][1][0] for x in con))
ck('routine alternative without prompt',any(x['action']=='A' and x['actor']==2 and x['rc']==0 and x['plans'][1][1]==102 and x['plans'][1][9]==0 for x in con))
ck('routine alternative actual receipt',any(p['actor']==2 and p['object']==102 and p['receipt']==190033 for p in c['proofs']))
ck('handoff after release new grant',any(x['slots'][0][0]==2 and x['slots'][0][2]==1004 for x in con))
ck('stale old release cannot alter handoff',any(x['action']=='R' and x['actor']==1 and x['slots'][0][0]==2 and x['slots'][0][2]==1004 for x in con))
important=rows('A-important19');i=st('A-important19')
ck('important one consult pending',sum(x['action']=='A' and x['rc']==1 for x in important)==2 and max(x['plans'][0][9] for x in important)==1)
ck('original important plan retained',all(x['plans'][0][0] in (0,19001) for x in important))
ck('Ren acts while Aya pending',any(x['action']=='F' and x['plans'][0][7] and x['drive_N'][1]>0 for x in important))
ck('expired approval cannot revive',any(x['action']=='V' and x['rc']<0 and x['plans'][0][0]==19001 and not x['plans'][0][7] for x in important))
ck('Ren independent receipt',any(p['receipt']==190032 and p['actor']==2 for p in i['proofs']))
cross=rows('A-cross19');unc=rows('A-cross-uncontrolled19')
ck('swept predictor actual yield',any(x['result']=='yield_both' and x['requested']!=x['cmd'] and x['predicted_gap_mm']<450 for x in cross))
ck('yield/alternate avoids actual capsule contact',sum(sum(x['pair_contacts'][:2]) for x in cross)==0)
ck('uncontrolled actual capsule contact',sum(sum(x['pair_contacts'][:2]) for x in unc)>0)
ck('wrong world no task',all(not x['plans'][0][0] and not x['plans'][1][0] for x in rows('B-other19')))
for p in sorted(E.glob('r19-*')):
 if not p.is_dir() or p.name.startswith(('r19-split-','r19-join-')):continue
 rs=json.loads((p/'render-stats.json').read_text())
 ck(p.name+' render exact',not (rs['color_diff'] or rs['depth_diff'] or rs['native_diff']))
 for f in ['state.txt','physics19.bin','physics10.bin','slot.bin','trace.jsonl','render-ledger.tsv']:
  ck(p.name+' identical '+f,digest(p/f)==digest(E/'A-main19'/f))
# replay tests separate external executable and actual serialized state, including pending consult
def split(name, cut, label, scenario=0):
 raw=(Path('input')/(name+'-r19.txt')).read_text().splitlines()
 p=E/('r19-split-'+label);q=E/('r19-join-'+label);a=Path('input')/('r19-prefix-'+label+'.txt');b=Path('input')/('r19-suffix-'+label+'.txt')
 a.write_text('\n'.join(raw[:cut])+'\n');b.write_text('\n'.join(raw[cut:])+'\n')
 args=['build/livs_w142_r19','--r19','w142-r19/FX01-original.glb','input/A-alt78.glb','input/A-alt78-fixture.tsv']
 tail=['0','0','1','0','1',str(scenario),'2']
 subprocess.run(args+[str(a),'-',str(p)]+tail,check=True,stdout=subprocess.DEVNULL)
 subprocess.run(args+[str(b),str(p/'state.txt'),str(q)]+tail,check=True,stdout=subprocess.DEVNULL)
 target=E/(name+'19')
 for f in ['state.txt','physics19.bin','physics10.bin','slot.bin','render-last.ppm']:
  ck(label+' restored '+f,digest(q/f)==digest(target/f))
 ck(label+' joined trace',(p/'trace.jsonl').read_bytes()+(q/'trace.jsonl').read_bytes()==(target/'trace.jsonl').read_bytes())
split('A-main',4,'claims')
split('A-important',4,'consult')
split('A-contention',12,'handoff')
checks.sort(key=lambda x:x['name'])
passed=sum(x['pass_'] for x in checks)
result={'passed':passed,'total':len(checks),'checks':checks}
(E/'r19-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(passed,len(checks),[x['name'] for x in checks if not x['pass_']])
if passed!=len(checks):raise SystemExit(1)
