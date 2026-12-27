"""WORLD136 independent QA. Evidence-only, no adoption."""
import numpy as np, hashlib, collections, csv, gzip, json, subprocess, math, io, argparse
from pathlib import Path
P=Path(__file__).resolve().parent; ROOT=P.parent; REPO=ROOT/'livs-geo-cache'
BASE='e4be438e4eb3d927fdfd96f58a1dc3d82614053e'; OLD='45781b1303f221d1689632aa636aaeecbb51374d'; G2='016a599d8882dd12ab385d0799194a40fc4fdd41'
PREFIX='docs/design/world-reference-body-and-world-r01/'
R=[]
def ck(name,ok,detail=None): R.append(dict(test=name,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def pending(name,detail):R.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(REPO),*args])
def tree(ref):
 return {p.split('\t')[1]:p.split('\t')[0].split()[2] for p in git('ls-tree','-r',ref).decode().splitlines()}
T=tree(BASE)
def fixed(local,repo=None,ref=BASE):
 p=Path(local);b=p.read_bytes(); path=repo or PREFIX+str(p.relative_to(ROOT));bt=T[path] if ref==BASE else git('ls-tree',ref,path).decode().split()[2]
 ck('fixed '+path,blob(b)==bt,{'blob':bt,'sha256':hashlib.sha256(b).hexdigest()});return b
def rows(p):
 p=Path(p);op=gzip.open if p.suffix=='.gz' else open
 with op(p,'rt',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def read(p):return json.loads(Path(p).read_text())
def manifest(lane,pinned=False):
 d=ROOT/lane; p=d/'integrity-sha256.txt'
 if not p.exists(): pending(lane+' manifest','unfrozen');return
 if pinned:fixed(p)
 for l in p.read_text().splitlines():
  h,path=l.split(maxsplit=1);f=d/path.strip().lstrip('*')
  ck(lane+' manifest '+path, f.is_file() and sha(f)==h)
  if pinned and f.is_file():fixed(f)
def finish(name='crosscheck.json'):
 tally=collections.Counter(r['result'] for r in R)
 (P/name).write_text(json.dumps(dict(fixed_parent=BASE,scope='independent design evidence, not game/actual world adoption',summary=dict(tally),results=R),ensure_ascii=False,indent=2)+'\n');print(tally)
R=read(P/'lanes.json')['results'];R=[x for x in R if not x['test'].startswith('district')]
frows=rows(ROOT/'w136-food/seasonal.csv')
exec((P/'district-check.py').read_text())
finish('lanes-final.json')
