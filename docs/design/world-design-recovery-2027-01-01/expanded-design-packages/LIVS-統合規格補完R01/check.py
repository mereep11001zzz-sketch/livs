"""Design-only boundary checks. Pinned old shapes plus scoped semantic rules.
Not a server, authorization service, runtime, or complete reference resolver."""
from pathlib import Path
from decimal import Decimal
from collections import Counter
import json, copy, hashlib
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
ROOT=Path(__file__).resolve().parent
def load(p): return json.loads(p.read_text())
schemas={p.stem:load(p) for p in (ROOT/'schemas').glob('*.json')}
registry=Registry()
for s in schemas.values(): registry=registry.with_resource(s['$id'],Resource.from_contents(s))
validators={k:Draft202012Validator(s,registry=registry) for k,s in schemas.items()}
def ctx(c): return (c['world_id'],c['branch_id'])
def ident(r): return (*ctx(r['context']),r['id'])
def exact(r): return (*ident(r),r['context']['schema_version'],r['revision'])
def payload(r): return tuple(r[k] for k in ('contract','record_id','version','revision'))
def dec(x):
    d=Decimal(str(x))
    if not d.is_finite() or d<0: raise ValueError('nonnegative finite amount required')
    return d
def tick(x): return int(x['world_time_us'])
def result(code,**detail): return dict(code=code,**detail)
def need(e,*keys): return all(k in e for k in keys)
def check(package,inputs,e=None):
    e=e or {}; rows=inputs if isinstance(inputs,list) else [inputs]
    for row in rows:
        if not validators[package].is_valid(row): return result('SHAPE')
        r=row['record']
        if r['context']!=r['self']['context']: return result('CONTEXT')
    if len({ctx(x['record']['context']) for x in rows})!=1: return result('BRANCH')
    if len({exact(x['record']['self']) for x in rows})!=len(rows): return result('DUPLICATE_RECORD')
    by={x['kind']:x['record'] for x in rows}
    r=rows[0]['record']; k=rows[0]['kind']
    try:
        if k=='FulfillmentCore':
            a,b,c=map(dec,[r['target'],r['committed'],r['remaining']])
            if b+c!=a: return result('QUANTITY_BALANCE')
            if r['state']=='partial' and not (0<b<a and c>0): return result('PARTIAL_QUANTITY')
            if r['state']=='complete' and (a<=0 or b!=a): return result('COMPLETE_QUANTITY')
            if r['state']=='pending' and b!=0: return result('PENDING_EFFECT')
        elif k=='AllocationCore':
            for x in rows:
                z=x['record']; a,u,v=map(dec,[z['allocated'],z['used'],z['released']])
                if u+v>a or a>dec(z['claim']['quantity']): return result('ALLOCATION_BALANCE')
                if z['status']=='consumed' and not(u>0 and u+v==a): return result('CONSUMED_QUANTITY')
                if z['status'] in ('released','expired') and not(u==0 and v==a): return result('RELEASE_QUANTITY')
                if z['status']=='held' and (u!=0 or v!=0 or a==0): return result('HOLD_QUANTITY')
                if z['status']=='active' and a-u-v<=0: return result('ACTIVE_REMAINDER')
            if len(rows)>1 or 'pool' in e:
                if 'pool' not in e: return result('POOL_UNRESOLVED')
                return capacity(rows,e['pool'],e.get('requests',[]),e.get('checkpoint'))
        elif k=='PresentationCore':
            return projection(r,e.get('reception'),e)
        elif k=='ReceptionCore':
            return projection(by['PresentationCore'],r,e)
        elif k=='ActionAttemptCore':
            s,t=r['start'],r['end']; st=r['state']
            if st in ('proposed','admitted') and (s is not None or t is not None): return result('PREEXEC_ACTUAL_TIME')
            if st=='executing' and (s is None or t is not None): return result('EXECUTION_TIME')
            if st in ('completed','failed','interrupted') and (s is None or t is None): return result('TERMINAL_TIME')
            if t is not None and (s is None or tick(t)<tick(s)): return result('TIME_ORDER')
            if s is not None and (tick(s)<tick(r['command']['submitted_at']) or tick(s)>tick(r['as_of'])): return result('TIME_ORDER')
            if t is not None and tick(t)>tick(r['as_of']): return result('TIME_ORDER')
            if 'OutcomeCore' in by: return receipt(r,by['OutcomeCore'],e)
        elif k=='FacilityUseAssessmentCore':
            if not need(e,'purpose_ref','mode','required','na_reasons'): return result('APPLICABILITY_UNRESOLVED')
            if payload(e['purpose_ref'])!=payload(r['purpose']): return result('PURPOSE_REF')
            req=set(e['required'])
            if e['mode']=='in_person': req.add('physical')
            elif e['mode'] not in ('remote','information'): return result('MODE')
            fields={'physical','rights','reservation','supply','condition'}
            if not req<=fields: return result('APPLICABILITY_UNRESOLVED')
            if any(r[f]=='not_applicable' and (f in req or not e['na_reasons'].get(f)) for f in fields): return result('REQUIRED_CONDITION')
            if r['result']=='eligible' and any(r[f]!='allowed' for f in req): return result('REQUIRED_CONDITION')
        elif k=='RuntimeMeasurement':
            if not need(e,'criterion','proof_ref','build','platform'): return result('CRITERION_UNRESOLVED')
            if payload(e['proof_ref'])!=payload(r['proof']) or e['build']!=r['build'] or e['platform']!=r['platform']: return result('EVIDENCE_SCOPE')
            c=e['criterion']
            if c['metric']=='fps_min':
                if r['observed_fps'] is None or 'threshold' not in c: return result('CRITERION_UNRESOLVED')
                if r['result'] in ('pass','limited_pass') and dec(r['observed_fps'])<dec(c['threshold']): return result('FPS_THRESHOLD')
            elif c['metric']=='functional':
                if c.get('assertion_passed') is not True and r['result'] in ('pass','limited_pass'): return result('FUNCTIONAL_ASSERTION')
            else: return result('CRITERION_UNRESOLVED')
        elif k=='RepairRecordCore':
            a=[ident(x) for x in r['removed']]; b=[ident(x) for x in r['installed']]
            if len(set(a))!=len(a) or len(set(b))!=len(b): return result('DUPLICATE_PART')
            if set(a)&set(b): return result('PART_EFFECT_OVERLAP')
            if not need(e,'before_ref','after_ref','before_parts','after_parts'): return result('PART_LEDGER_UNRESOLVED')
            if payload(e['before_ref'])!=payload(r['before']) or payload(e['after_ref'])!=payload(r['after']): return result('PART_LEDGER_REF')
            before={tuple(x) for x in e['before_parts']}; after={tuple(x) for x in e['after_parts']}
            if not set(a)<=before or set(b)&before or (before-set(a))|set(b)!=after: return result('PART_LEDGER_EFFECT')
        elif k=='EnergyTransferCore':
            if not need(e,'commodity','port_ref','quantity_kind','unit'): return result('UNIT_UNRESOLVED')
            if payload(e['port_ref'])!=payload(r['port']): return result('PORT_REF')
            units={'electric_energy':{'J','kWh'},'liquid_supply':{'L','m3'},'mass_supply':{'kg'}}
            if e['quantity_kind']!='amount' or r['unit']!=e['unit'] or r['unit'] not in units.get(e['commodity'],set()): return result('UNIT_DIMENSION')
            q,d=map(dec,[r['quantity'],r['actual_delivery']])
            if d>q or (r['state']=='partial' and not 0<d<q) or (r['state']=='delivered' and d!=q): return result('DELIVERY_QUANTITY')
        elif k=='RegionalHandoffBundle':
            t=r['transfer']
            if not need(e,'checkpoint_ref','checkpoint_watermark','source_active','destination_active'): return result('SEQUENCE_UNRESOLVED')
            if payload(e['checkpoint_ref'])!=payload(r['checkpoint']): return result('CHECKPOINT_REF')
            if t['source_region']==t['destination_region'] or int(t['next_epoch'])!=int(t['old_epoch'])+1: return result('AUTHORITY_EPOCH')
            if r['state']!=t['status']: return result('TRANSFER_STATE')
            if r['state']=='committed':
                if r['commit_seq']!=t['commit_seq']: return result('COMMIT_SEQUENCE')
                if int(e['checkpoint_watermark'])<int(t['commit_seq']): return result('CHECKPOINT_ORDER')
                if e['source_active'] or not e['destination_active']: return result('DUAL_OR_MISSING_AUTHORITY')
        elif k=='PopulationRepresentationCore':
            return population(rows,e)
        else: return result('UNSUPPORTED')
    except (ValueError,TypeError,KeyError,ArithmeticError): return result('INVALID_EVIDENCE')
    return result('OK')
def projection(p,reception,e):
    has=any(p[x] is not None for x in ('audio','subtitle','fragment','voice_profile'))
    if p['access']!='allowed' and has: return result('ACCESS_DENIED')
    if p['status']=='silent' and not need(e,'audio_mode'): return result('SILENT_SCOPE_UNRESOLVED')
    if reception is None: return result('RECEPTION_UNRESOLVED')
    if exact(p['reception'])!=exact(reception['self']) or exact(p['utterance'])!=exact(reception['utterance']): return result('RECEPTION_REF')
    if reception['access']!='allowed' or reception['perception'] not in ('available','partial'):
        return result('ACCESS_DENIED') if has or p['access']=='allowed' else result('OK')
    if not need(e,'player_ref','listener_ref','access_revision','current_access_revision','render_sources'): return result('PROJECTION_BINDING_UNRESOLVED')
    if exact(e['player_ref'])!=exact(p['player']) or exact(e['listener_ref'])!=exact(reception['listener']): return result('PROJECTION_BINDING')
    if e['access_revision']!=e['current_access_revision']: return result('ACCESS_STALE')
    if p['fragment'] is None or reception['fragment'] is None or payload(p['fragment'])!=payload(reception['fragment']): return result('FRAGMENT_MISMATCH')
    for field in ('audio','subtitle','voice_profile'):
        if p[field] is not None:
            source=e['render_sources'].get(field)
            if source is None or payload(source['output'])!=payload(p[field]) or payload(source['fragment'])!=payload(reception['fragment']): return result('RENDER_SOURCE')
    if p['status']=='silent' and (e['audio_mode']!='disabled' or p['audio'] is not None): return result('SILENT_SCOPE')
    if p['status']=='voice_ready' and p['audio'] is None: return result('VOICE_MISSING')
    return result('OK',full_voice=(p['status']=='voice_ready'))
def receipt(a,o,e):
    c=a['command']; r=o['receipt']
    if exact(o['attempt'])!=exact(a['self']): return result('ATTEMPT_REF')
    if c['command_id']!=r['command_id'] or c['payload_hash']!=r['payload_hash']: return result('COMMAND_RECEIPT_MISMATCH')
    if ctx(c['context'])!=ctx(r['context']) or ctx(c['context'])!=ctx(a['context']): return result('BRANCH')
    if c['actor_id']!=a['actor']['id'] or exact(a['lease']['individual'])!=exact(a['actor']) or c['controller_id']!=a['lease']['controller_id']: return result('CONTROLLER_BINDING')
    if not need(e,'commits','authority'): return result('COMMIT_UNRESOLVED')
    auth=e['authority']
    if (c['authority_region'],c['authority_epoch'])!=(auth['region'],auth['epoch']): return result('AUTHORITY_EPOCH')
    matches=[x for x in e['commits'] if x['receipt']==r]
    if len(matches)!=1: return result('COMMIT_UNRESOLVED')
    m=matches[0]
    if exact(m['event'])!=exact(o['event']) or exact(m['attempt'])!=exact(a['self']) or exact(m['outcome'])!=exact(o['self']) or payload(m['outcome_ref'])!=payload(r['outcome_ref']): return result('COMMIT_CAUSALITY')
    if o['state']=='success' and a['state']!='completed': return result('OUTCOME_STAGE')
    if o['state'] in ('success','partial') and r['status']!='committed': return result('UNCOMMITTED_EFFECT')
    if len({x['effect_id'] for x in e['commits']})!=len(e['commits']): return result('DUPLICATE_EFFECT')
    return result('OK',effect_count=len(e['commits']))
def population(rows,e):
    if len({tick(x['record']['as_of']) for x in rows})!=1: return result('SNAPSHOT_SCOPE')
    seen=set(); total=0
    for x in rows:
        r=x['record']; ids=[ident(z) for z in r['explicit_ids']]
        if len(ids)!=int(r['explicit_count']) or int(r['explicit_count'])+int(r['anonymous_count'])!=int(r['total_count']): return result('POPULATION_BALANCE')
        if len(set(ids))!=len(ids): return result('POPULATION_DUPLICATE')
        total+=int(r['total_count'])
        # same snapshot and disjoint region/cohort partition only
        if seen&set(ids): return result('POPULATION_DUPLICATE')
        seen.update(ids)
    if not need(e,'snapshot_time','world_total','regions','ledger_refs'): return result('POPULATION_SCOPE_UNRESOLVED')
    if any(tick(x['record']['as_of'])!=e['snapshot_time'] for x in rows): return result('SNAPSHOT_SCOPE')
    if set(e['regions'])!={x['record']['region']['id'] for x in rows} or len(e['regions'])!=len(rows): return result('REGION_PARTITION')
    if any(payload(e['ledger_refs'][x['record']['region']['id']])!=payload(x['record']['source_ledger']) for x in rows): return result('POPULATION_LEDGER_REF')
    if total!=e['world_total']: return result('POPULATION_TOTAL')
    return result('OK',total=total,explicit=len(seen))
def capacity(rows,pool,requests,checkpoint=None):
    # artificial reservation admission, not production concurrency
    if pool['basis']!='time_slot': return result('POOL_BASIS')
    if len(requests)!=len(rows): return result('REQUEST_UNRESOLVED')
    by={r['reservation']['id']:r for r in requests}
    if len(by)!=len(requests) or len({x['command_id'] for x in requests})!=len(requests) or len({x['order'] for x in requests})!=len(requests): return result('REQUEST_IDENTITY')
    holds=[]; receipts={}; charge=0
    if checkpoint:
        holds=copy.deepcopy(checkpoint['holds']);receipts=copy.deepcopy(checkpoint['receipts']);charge=checkpoint['charge']
    for x in sorted(rows,key=lambda x:by.get(x['record']['reservation']['id'],{}).get('order',0)):
        r=x['record']; cl=r['claim']; req=by.get(r['reservation']['id'])
        if req is None or exact(req['reservation'])!=exact(r['reservation']) or exact(req['event'])!=exact(r['event']) or exact(req['allocation'])!=exact(r['self']): return result('REQUEST_CAUSALITY')
        if exact(cl['resource'])!=exact(pool['resource']) or cl['unit']!=pool['unit'] or req['authority']!=pool['authority']: return result('POOL_REFERENCE')
        if r['status']!='held': return result('NON_HOLD')
        cid=req['command_id']; digest=hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
        if cid in receipts:
            if receipts[cid]['hash']!=digest: return result('RETRY_PAYLOAD_MISMATCH')
            continue
        start,end=int(cl['start_us']),int(cl['end_us'])
        if start>=end: return result('INTERVAL')
        provisional=holds+[dict(start=start,end=end,quantity=str(dec(r['allocated'])),command=cid)]
        points=sorted({i for h in provisional for i in (h['start'],h['end'])})
        if any(sum(dec(h['quantity']) for h in provisional if h['start']<=p<h['end'])>dec(pool['capacity']) for p in points):
            receipts[cid]=dict(code='CAPACITY_DENIED',hash=digest)
        else:
            holds=provisional; receipts[cid]=dict(code='HELD',hash=digest)
    ledger=dict(holds=holds,receipts=receipts,charge=charge,fulfillment=0)
    return result('CAPACITY_DENIED' if any(v['code']=='CAPACITY_DENIED' for v in receipts.values()) else 'OK',ledger=ledger)
