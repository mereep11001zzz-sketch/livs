"""W141 narrow FX01 door extension, transaction and replay path reused from exact W140 source."""
import json,math,hashlib,importlib.util,copy
from pathlib import Path
P=Path(__file__).resolve().parent
SRC=P/'source';contract=json.load(open(P/'acceptance.json'));fx=next(x for x in json.load(open(SRC/'w131-fixtures.json'))['fixtures'] if x['id']=='FX01')
raw=(SRC/'w131-fixtures.json').read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==contract['fixture']['source_blob']
assert hashlib.sha256((SRC/'ledger.py').read_bytes()).hexdigest()=='e85736e1f0a246e6784e8ece7d84bc6a192b49173a483c417bbaed853defec2d'
leaf=next(p for p in fx['parts'] if p['id']=='leaf');assert leaf['size']==[.95,.04,2.02] and fx['hinge_xy']==[.05,.075] and fx['rotation_deg']==[0,90]
spec=importlib.util.spec_from_file_location('w140_exact',SRC/'ledger.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
old_apply=base.apply;old_invariants=base.invariants
A=contract['fixture']['door_A'];B=contract['fixture']['door_B'];AYA,REN,MIO,SORA,_,EMI,KAI,TOMO=base.SEED['actors']
L=.95;HALF=.02;EPS=1e-9
SEED=copy.deepcopy(base.SEED)
SEED['doors']={A:{'design_id':'FX01','hinge_mm':[0,0],'angle_deg':0,'locked':False,'owner':AYA,'grants':[REN],'revision':0},
 B:{'design_id':'FX01','hinge_mm':[3000,0],'angle_deg':0,'locked':False,'owner':SORA,'grants':[REN],'revision':0}}
SEED['obstacles']={};SEED['obstacle_owner']=AYA
SEED['door_contract_sha256']=hashlib.sha256((P/'acceptance.json').read_bytes()).hexdigest()
# Deliberate fixture-extension seam: exact W140 transactional methods call module globals at runtime.
base.SEED=SEED;base.GENESIS=base.sha({'kind':'fixture-genesis-v1','seed':SEED})
need=base.need;fields=base.fields;intp=base.intp;valid_id=base.valid_id
def marker_native(angle_deg):
 a=math.radians(angle_deg);return [L*math.cos(a),0,-L*math.sin(a)]
def local_distance(x,y,theta):
 c=math.cos(theta);s=math.sin(theta);u=x*c+y*s;v=-x*s+y*c
 return math.hypot(max(0.,-u,u-L),max(0.,abs(v)-HALF))
def min_sweep_distance(x,y,deg0,deg1):
 """Continuous point-to-rotating-rectangle minimum by all piece boundaries and stationary angles.
 Analytic candidate enumeration, evaluated in double precision. Units meters."""
 a,b=sorted(map(math.radians,(deg0,deg1)));r=math.hypot(x,y)
 if r==0:return 0.
 phi=math.atan2(y,x);deltas=[0.,math.pi/2,math.pi,3*math.pi/2]
 if L<=r:
  d=math.acos(max(-1,min(1,L/r)));deltas.extend([d,-d])
 if HALF<=r:
  for sign in (-1,1):
   d=math.asin(sign*HALF/r);deltas.extend([d,math.pi-d])
 # For both-outside pieces nearest point is a fixed rectangle corner in local coords.
 for u,v in ((0,HALF),(0,-HALF),(L,HALF),(L,-HALF)):
  d=math.atan2(v,u);deltas.extend([d,d+math.pi])
 candidates=[a,b]
 for delta in deltas:
  theta=phi-delta
  for k in range(-2,3):
   t=theta+2*math.pi*k
   if a-1e-12<=t<=b+1e-12:candidates.append(min(b,max(a,t)))
 return min(local_distance(x,y,t) for t in candidates)
def door_collisions(s,door_id,a,b):
 d=s['doors'][door_id];hx,hy=d['hinge_mm'];hit=[]
 for oid,o in sorted(s['obstacles'].items()):
  if not o['enabled']:continue
  x=(o['east_mm']-hx)/1000;y=(o['north_mm']-hy)/1000
  if min_sweep_distance(x,y,a,b)<=o['radius_mm']/1000+EPS:hit.append(oid)
 return hit
def invariants(s):
 old_invariants(s)
 assert set(s['doors'])=={A,B}
 for did,d in s['doors'].items():
  assert d['design_id']=='FX01' and intp(d['angle_deg']) and 0<=d['angle_deg']<=90 and intp(d['revision']) and d['revision']>=0
  assert d['owner'] in s['actors'] and all(g in s['actors'] for g in d['grants'])
  assert d['hinge_mm']==SEED['doors'][did]['hinge_mm'] and type(d['locked']) is bool
 for oid,o in s['obstacles'].items():
  assert valid_id(oid) and all(intp(o[k]) for k in ('east_mm','north_mm','radius_mm')) and 0<o['radius_mm']<=1000 and type(o['enabled']) is bool
def door(s,did):
 need(isinstance(did,str) and did in s['doors'],'unknown_door_id');return s['doors'][did]
def owner_permission(d,a):need(a==d['owner'],'door_owner_required')
def operator_permission(d,a):need(a==d['owner'] or a in d['grants'],'door_permission_denied')
def revision(d,p):need(intp(p['expected_revision']) and p['expected_revision']==d['revision'],'stale_or_invalid_revision')
DOOR_OPS={'set_door_angle','set_door_lock','grant_door','revoke_door','place_obstacle','remove_obstacle'}
def apply(prior,c,last_now):
 if c['action'] not in DOOR_OPS:return old_apply(prior,c,last_now)
 s=copy.deepcopy(prior);a=c['actor'];p=c['payload'];t=c['now_min'];op=c['action']
 try:
  need(c['world_id']==s['world_id'] and c['branch_id']==s['branch_id'],'scope_mismatch')
  base.actor_ok(s,a);need(t>=last_now,'late_event')
  if op=='set_door_angle':
   fields(p,['door_id','target_deg','expected_revision']);d=door(s,p['door_id']);operator_permission(d,a);revision(d,p)
   v=p['target_deg'];need(intp(v) and 0<=v<=90,'invalid_angle')
   need(not d['locked'],'door_locked')
   if v!=d['angle_deg']:
    collisions=door_collisions(s,p['door_id'],d['angle_deg'],v)
    if collisions:return prior,{'status':'denied','reason':'door_contact','door_id':p['door_id'],'blocking_obstacle_ids':collisions}
    d['angle_deg']=v;d['revision']+=1
  elif op=='set_door_lock':
   fields(p,['door_id','locked','expected_revision']);d=door(s,p['door_id']);owner_permission(d,a);revision(d,p)
   need(type(p['locked']) is bool,'invalid_lock')
   if p['locked']!=d['locked']:
    need(not p['locked'] or d['angle_deg']==0,'cannot_lock_open');d['locked']=p['locked'];d['revision']+=1
  elif op in ('grant_door','revoke_door'):
   fields(p,['door_id','grantee','expected_revision']);d=door(s,p['door_id']);owner_permission(d,a);revision(d,p);base.actor_ok(s,p['grantee'])
   before=set(d['grants']);g=set(before);g.add(p['grantee']) if op=='grant_door' else g.discard(p['grantee'])
   if g!=before:d['revision']+=1;d['grants']=sorted(g)
  elif op=='place_obstacle':
   fields(p,['obstacle_id','east_mm','north_mm','radius_mm']);need(a==s['obstacle_owner'],'obstacle_permission_denied')
   oid=p['obstacle_id'];need(valid_id(oid),'invalid_obstacle_id');need(oid not in s['obstacles'] or not s['obstacles'][oid]['enabled'],'obstacle_id_active')
   need(all(intp(p[k]) for k in ('east_mm','north_mm','radius_mm')) and abs(p['east_mm'])<=100000 and abs(p['north_mm'])<=100000 and 0<p['radius_mm']<=1000,'invalid_obstacle_geometry')
   s['obstacles'][oid]={k:p[k] for k in ('east_mm','north_mm','radius_mm')};s['obstacles'][oid]['enabled']=True
   for did,d in s['doors'].items():need(oid not in door_collisions(s,did,d['angle_deg'],d['angle_deg']),'obstacle_on_current_leaf')
  else:
   fields(p,['obstacle_id']);need(a==s['obstacle_owner'],'obstacle_permission_denied');oid=p['obstacle_id'];need(isinstance(oid,str) and oid in s['obstacles'] and s['obstacles'][oid]['enabled'],'unknown_or_inactive_obstacle')
   s['obstacles'][oid]['enabled']=False
  invariants(s);return s,{'status':'accepted','reason':'ok'}
 except (base.Denial,TypeError) as e:return prior,{'status':'denied','reason':str(e) if isinstance(e,base.Denial) else 'payload_type'}
base.invariants=invariants;base.apply=apply
# These identity aliases call the exact W140 functions, not a new storage implementation.
create=base.create;submit=base.submit;verify=base.verify;anchor=base.anchor;cmd=base.cmd;LedgerError=base.LedgerError
