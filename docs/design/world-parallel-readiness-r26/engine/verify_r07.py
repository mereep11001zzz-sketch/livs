#!/usr/bin/env python3
import hashlib,json,subprocess,pathlib,sys,shutil
P=pathlib.Path(__file__).resolve().parent
B=P/'build/livs_w142_r07'
I=P/'input'; E=P/'evidence'; N=E/'audit'; N.mkdir(exist_ok=True)
checks=[]
def ck(label,ok,detail=None):
    checks.append(dict(name=label,pass_=bool(ok),detail=detail))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p): return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def run(name,asset,tsv,cmd,state='-',expected=0):
    out=N/name
    if out.exists(): shutil.rmtree(out)
    ret=subprocess.run([str(B),'--fixture-registry',str(asset),str(tsv),str(cmd),str(state),str(out)],capture_output=True,text=True)
    (N/(name+'.stdout.txt')).write_text(ret.stdout);(N/(name+'.stderr.txt')).write_text(ret.stderr)
    ck(name+' exit',ret.returncode==expected,ret.stderr.strip())
    return out,ret
oracle=json.loads((I/'CONTACT-ORACLE.json').read_text())
for v in oracle['variants']:
    n=v['layout']; a=I/(n+'.glb'); m=I/(n+'-fixture.tsv'); c=I/(n+'-contact-walk.txt'); pc=I/(n+'-contact-probes.txt')
    walk=E/(n+'-walk'); probes=E/(n+'-probes')
    reg=(walk/'registry.tsv').read_text().splitlines()[5:]
    ck(n+' registered 33 unique parts',len(reg)==33 and len(set(x.split('\t')[0] for x in reg))==33)
    roles=[x.split('\t')[2] for x in reg]
    ck(n+' roles exact',roles.count('SOLID')==32 and roles.count('DIAGNOSTIC')==1)
    pr=[x for x in rows(probes) if x['action']=='probe']
    exp=v['probes']; mism=[i for i,(x,y) in enumerate(zip(pr,exp)) if sorted(x['hits'])!=sorted(y['solid_contacts'])]
    ck(n+' each probe exact',len(pr)==len(exp) and not mism,dict(probes=len(pr),hit_rows=sum(bool(x['hits']) for x in pr),mismatch=mism))
    end=rows(walk)[-1]
    ck(n+' actual walk stopped',end['player']==([3800,700] if n.startswith('A') else [4350,3200]) and end['contacts']==3,end)
    # Same layout replay from origin, final state and trace.
    for suffix,command,old in [('walk',c,walk),('probes',pc,probes)]:
        rr,_=run(n+'-repeat-'+suffix,a,m,command)
        for fn in ('registry.tsv','state.txt','state.txt.sha256','trace.jsonl','render-first.ppm','render-last.ppm'):
            ck(n+' repeat '+suffix+' '+fn,sha(rr/fn)==sha(old/fn),sha(rr/fn))
    # Split existing walk script at half; compare reopened tail and state to continuous run.
    commands=[x for x in c.read_text().splitlines() if x.strip() and not x.startswith('#')]
    k=len(commands)//2; first=N/(n+'-first.cmd');second=N/(n+'-second.cmd')
    first.write_text('\n'.join(commands[:k])+'\n');second.write_text('\n'.join(commands[k:])+'\n')
    p,_=run(n+'-split-first',a,m,first); q,_=run(n+'-split-resume',a,m,second,p/'state.txt')
    ck(n+' reopened exact continuous trace',rows(p)+rows(q)==rows(walk))
    ck(n+' reopened exact state',sha(q/'state.txt')==sha(walk/'state.txt'))
    ck(n+' reopened exact registry',sha(q/'registry.tsv')==sha(walk/'registry.tsv'))
    ck(n+' reopened exact render',sha(q/'render-last.ppm')==sha(walk/'render-last.ppm'))
    # Rejections: mutated manifest; never accept identity, role or geometry drift.
    base=m.read_text().splitlines()
    variants={}
    variants['duplicate']=base+[base[4]]
    variants['omitted']=base[:-1]
    role=base.copy();role[4]=role[4].replace('SOLID','DIAGNOSTIC');variants['role']=role
    bound=base.copy();r=bound[4].split();r[2]=str(int(r[2])-2);bound[4]=' '.join(r);variants['bounds']=bound
    floor=base.copy();r=floor[4].split();r[3]='-2';floor[4]=' '.join(r);variants['floor']=floor
    wrong=base.copy();wrong[3]='ASSET '+'0'*64;variants['asset']=wrong
    for tag,ls in variants.items():
        nm=N/(n+'-'+tag+'.tsv');nm.write_text('\n'.join(ls)+'\n')
        run(n+'-reject-'+tag,a,nm,c,expected=1)
    corrupt=N/(n+'-corrupt.state');corrupt.write_bytes((walk/'state.txt').read_bytes()+b'\n');shutil.copyfile(walk/'state.txt.sha256',str(corrupt)+'.sha256')
    run(n+'-reject-state-digest',a,m,second,corrupt,1)
    other='B-full-test-room' if n.startswith('A') else 'A-alt78'
    run(n+'-reject-cross-layout',a,m,second,E/(other+'-walk')/'state.txt',1)
res={'scope':'W142 CPU static furniture registry candidate only','PASS':sum(x['pass_'] for x in checks),'FAIL':sum(not x['pass_'] for x in checks),'checks':checks}
(E/'candidate-results.json').write_text(json.dumps(res,indent=2,ensure_ascii=False)+'\n')
print(res['PASS'],res['FAIL'])
for x in checks:
    if not x['pass_']: print('FAIL',x)
sys.exit(bool(res['FAIL']))
