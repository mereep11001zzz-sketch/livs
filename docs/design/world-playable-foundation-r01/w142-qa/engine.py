from common import *
import subprocess,sys,math,struct,shutil
import numpy as np
from PIL import Image
r=[];d=ROOT/'w142-engine';binary=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else d/'build/livs_block';asset=d/'FX01-original.glb'
q=P/('engine-runs-'+binary.name);q.mkdir(exist_ok=True)
base=json.loads((P/'engine-precontract.json').read_text())['inputs']+['wait 151']
# add probes at 37° BEFORE A90, and several on closed B. Coordinates are valid integers.
def contact(a,n,xyz,rad,height=2050):
  t=math.radians(a);x,y,z=xyz;x-=3000*n;u=math.cos(t)*x-math.sin(t)*z;v=math.sin(t)*x+math.cos(t)*z;dsq=sum(max(0,-c,c-ub)**2 for c,ub in ((u,950),(y,height)))+max(0,abs(v)-20)**2
  return dsq<=rad*rad+1e-8
extra=[]
for n,deg in [(0,37),(1,0)]:
 for x,y,z,rr in [(475,2035,0,5),(475,1000,24,5),(475,1000,26,5),(954,1000,24,5),(953,1000,23,5),(600,-6,0,5),(401,200,2,4),(975,2020,0,20),(1,2055,0,5)]:
   th=math.radians(deg);p3=(round(x*math.cos(th)+z*math.sin(th))+n*3000,y,round(-x*math.sin(th)+z*math.cos(th)))
   extra.append((f'probe {["A","B"][n]} {p3[0]} {p3[1]} {p3[2]} {rr}',contact(deg,n,p3,rr)))
base[2:2]=[x[0] for x in extra]
# Additional blocked movement deliberately approaches A at 37°, then move back separately if needed.
def invoke(tag,lines,save='-',cad=0,detail=0,stdin=False,a=asset):
  out=q/tag
  if out.exists():shutil.rmtree(out)
  f=q/(tag+'.txt');f.write_text('\n'.join(lines)+'\n')
  cmd=[str(binary),str(a),'--input' if stdin else '--run','-' if stdin else str(f),str(save),str(out),str(cad),str(detail)]
  p=subprocess.run(cmd,input=f.read_text() if stdin else None,text=True,capture_output=True,timeout=120)
  (q/(tag+'.log')).write_text(json.dumps({'command':[x.replace(str(ROOT),'$ROOT') for x in cmd],'returncode':p.returncode})+'\nstdout:\n'+p.stdout+'\nstderr:\n'+p.stderr)
  return p,out
def trace(d):return [json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines()]
def state(d):return (d/'state.txt').read_bytes()
def checks(tag,p,dir):
  ck(r,tag+' actual native invocation',p.returncode==0,{'returncode':p.returncode,'stderr':p.stderr[-300:]})
  if p.returncode:raise RuntimeError(tag+' failed')
  tr=trace(dir);run=json.loads((dir/'run.json').read_text());ge=json.loads((dir/'geometry.json').read_text());first=json.loads((dir/'render-first.json').read_text());last=json.loads((dir/'render-last.json').read_text())
  ck(r,tag+' trace exact consecutive authoritative tick',all(row['tick']==run['start_tick']+i+1 for i,row in enumerate(tr)) and run['end_tick']==run['start_tick']+len(tr))
  ck(r,tag+' actual render tags equal same engine state',first['tick']==run['start_tick'] and last['tick']==run['end_tick'] and all(last[x]==tr[-1][x] for x in ('A','B','player','peer','plan','arrivals','contacts')))
  ck(r,tag+' native actual geometry proof',ge['asset_pin']==sha(asset) and ge['tick']==run['end_tick'] and all(a['A_corner_error_m']<1e-6 and a['B_corner_error_m']<1e-6 and not a['short_2020_contact'] and a['aligned_2050_contact'] for a in ge['angles']))
  ck(r,tag+' actual synthetic count',run['synthetic_draw_calls']==len(tr)*run['synthetic_cadence']//60)
  return tr
p,ref=invoke('base',base);t=checks('base',p,ref)
door=[i for i in t if i['action'].startswith('door_')]
expected=['accepted_changed','duplicate_accepted_changed','denied_request_conflict','denied_permission','denied_revision','accepted_changed']
ck(r,'own heldout action outcomes exact', [i['result'] for i in door]==expected,[(i['tick'],i['result']) for i in door])
for row,(cmd,expect) in zip([x for x in t if x['action'].startswith('probe_')],extra):
    ck(r,'own actual contact '+cmd,(row['result']=='contact')==expect,{'actual':row['result'],'expected':expect,'tick':row['tick']})
ck(r,'A only exact independent ID/revisions',t[-1]['A']=={'id':'object:w141-fx01-A','angle':90,'revision':2} and t[-1]['B']=={'id':'object:w141-fx01-B','angle':0,'revision':0},[t[-1]['A'],t[-1]['B']])
ck(r,'autonomous actual progress during idle',t[118]['plan']==0 and t[119]['plan']==1 and t[-1]['plan']==2 and t[-1]['arrivals']==1,{'t119':t[118],'t120':t[119],'final':t[-1]})
# Actual process restart at independent non-default angle 37.
split=2+len(extra)
p,a=invoke('split-a',base[:split]);ta=checks('split-a',p,a)
ck(r,'save at 37° A/B independent',ta[-1]['A']['angle']==37 and ta[-1]['B']['angle']==0)
p,b=invoke('split-b',base[split:],a/'state.txt');tb=checks('split-b',p,b)
ck(r,'fresh split process exact state + full concatenated trace + visual endpoint',state(b)==state(ref) and ta+tb==t and (b/'render-last.ppm').read_bytes()==(ref/'render-last.ppm').read_bytes())
# Restart during autonomous errand by splitting long waiting interval at exact tick 150.
p,a2=invoke('split-auto-a',base[:-1]+[f'wait {150-len(t)+151}']);ta2=checks('split-auto-a',p,a2)
ck(r,'saved autonomous underway',ta2[-1]['tick']==150 and ta2[-1]['plan']==1)
p,b2=invoke('split-auto-b',[f'wait {len(t)-150}'],a2/'state.txt');tb2=checks('split-auto-b',p,b2)
ck(r,'autonomous resume exact full trace/state',ta2+tb2==t and state(b2)==state(ref))
for tag,ca,de,stdin in [('cad60',60,0,False),('cad120',120,0,False),('detail60',60,1,False),('stdin0',0,0,True)]:
 p,o=invoke(tag,base,cad=ca,detail=de,stdin=stdin);tr=checks(tag,p,o)
 ck(r,tag+' identical authoritative state and tick trace',state(o)==state(ref) and tr==t)
 a1=np.array(Image.open(ref/'render-last.ppm'));a2=np.array(Image.open(o/'render-last.ppm'));n=int(np.count_nonzero(np.any(a1!=a2,axis=2)))
 ck(r,tag+' image detail actually changes (or stays exact if same setting)',(n>0)==bool(de),{'changed_pixels':n})
# Invalid inputs should not produce an accepted state.
for i,line in enumerate(['door C 37 req aya 0','wait -2','move 2 0','probe A 100 100 100 -5','door A 91 req aya 0','door A 37 req aya -1']):
 p,o=invoke('negative-input'+str(i),[line]);ck(r,'invalid input '+line,p.returncode!=0 and not(o/'state.txt').exists(),p.stderr.strip())
raw=state(ref)
for i,broken in enumerate([raw[:80],raw.replace(b'object:w141-fx01-B',b'object:w141-fx01-A'),raw.replace(b'LIVS-BLOCK 1',b'LIVS-BLOCK 2')]):
 f=q/f'broken-state-{i}.txt';f.write_bytes(broken);Path(str(f)+'.sha256').write_text(sha(f)+'\n')
 p,o=invoke('negative-save'+str(i),['wait 1'],f);ck(r,'malformed save '+str(i),p.returncode!=0 and not(o/'state.txt').exists(),p.stderr.strip())
# Syntactically canonical tampering of A revision; structurally parseable but contradicts request record.
s=raw.decode().splitlines();print('saved line shapes',s[:5],flush=True)
for k,line in enumerate(s):
 if line.startswith('object:w141-fx01-A '):
    flds=line.split();flds[4]='3';s[k]=' '.join(flds)
f=q/'canonical-inconsistent.txt';f.write_text('\n'.join(s)+'\n');Path(str(f)+'.sha256').write_text(sha(f)+'\n')
p,o=invoke('negative-canonical-save',['wait 1'],f);ck(r,'semantic save revision contradicts accepted event history',p.returncode!=0 and not(o/'state.txt').exists(),{'code':p.returncode,'stderr':p.stderr.strip(),'scope':'if only canonical formatting checked, no tamper resistance'})
# Replayed file digest must reject wrong content or missing checksum; no authenticity claim.
f=q/'wrong-digest.txt';f.write_bytes(raw);Path(str(f)+'.sha256').write_text('0'*64+'\n')
p,o=invoke('negative-wrong-digest',['wait 1'],f);ck(r,'wrong state digest rejected',p.returncode!=0 and not(o/'state.txt').exists(),p.stderr.strip())
# Byte-change a legal material property, preserving chunk length and geometry.
raw=asset.read_bytes();n,_=struct.unpack_from('<II',raw,12);j=raw[20:20+n]
obj=json.loads(j)
j2=None
for k in ['roughnessFactor','metallicFactor']:
 for mat in obj.get('materials',[]):
  if k in mat.get('pbrMetallicRoughness',{}):
   import re
   pat=rb'("'+k.encode()+rb'"\s*:\s*)([0-9.]+)'
   mm=re.search(pat,j)
   if mm:
    old=mm.group(2);new=(b'1' if old[:1]==b'0' else b'0')+old[1:]
    j2=j[:mm.start(2)]+new+j[mm.end(2):]
    break
 if j2 is not None:break
if j2 is not None:
 bad=q/'changed-valid-material.glb';bad.write_bytes(raw[:20]+j2+raw[20+n:]);p,o=invoke('negative-asset-pin',['wait 1'],a=bad)
 ck(r,'changed legal GLB despite same geometry must reject source SHA',p.returncode!=0 and not (o/'state.txt').exists(),{'old':sha(asset),'new':sha(bad),'code':p.returncode,'stderr':p.stderr.strip()})
else:unknown(r,'source material mutation','no fixed scalar found')
unknown(r,'actual Windows interactive runtime and FPS','Native Cloud line input, synthetic cadence, CPU frame output only')
unknown(r,'full SQLite W141 action linkage','matching subset; separate runtime state; no exact event-store bridge')
unknown(r,'whole physical body and production door height','sphere fixture and two test heights; not real body/frame/hardware')
write('engine',r)
