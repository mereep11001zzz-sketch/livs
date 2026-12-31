#!/usr/bin/env python3
"""Design-only: JSON Schema shapes and limited individual-record semantic checks.
No game runtime, persistent storage, data generation, distributed protocols or replay tests.
"""
from pathlib import Path
import hashlib, json, csv
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

p=Path(__file__).resolve().parent
basepath=p/'reference/world-contract.schema.json'
base_bytes=basepath.read_bytes()
git_blob=hashlib.sha1(b'blob '+str(len(base_bytes)).encode()+b'\x00'+base_bytes).hexdigest()
assert git_blob=='a87c3b55caf084c3c4673dfc04279b43cf854605', git_blob
base=json.loads(base_bytes)
sup=json.loads((p/'supplement.schema.json').read_text())
Draft202012Validator.check_schema(base)
Draft202012Validator.check_schema(sup)
registry=Registry().with_resource(base['$id'],Resource.from_contents(base))
validator=Draft202012Validator(sup,registry=registry)
fixtures=json.loads((p/'design-fixtures.json').read_text())['fixtures']
def key(ref):
    c=ref['context']
    return c['world_id'],c['branch_id'],ref['id']
def semantic(value):
    """Narrow local checks, not full cross-record validation."""
    t=value['record_type']; r=value['record']
    if t=='WorldBaseline':
        return r['status']!='active' or (r['baseline_approval_ref'] is not None and all(x['status']=='verified_design' for x in r['baseline_sources']))
    if t=='EntityLifecycle':
        if r['change_kind']=='mint':
            return r['before_revision'] is None and r['after_revision']=='0'
        if r['before_revision'] is None: return False
        return int(r['after_revision'])==int(r['before_revision'])+1
    if t=='HistoryFactLink':
        if r['related'] and r['fact_kind'] in ('biological_parent','adoptive_parent','marriage','cohabitation') and key(r['subject'])==key(r['related']): return False
        i=r['occurrence']
        if i['precision']=='unknown':
            return i['earliest_us'] is None and i['latest_exclusive_us'] is None and bool(i['unknown_reason'])
        return i['earliest_us'] is not None and i['latest_exclusive_us'] is not None and int(i['earliest_us'])<int(i['latest_exclusive_us'])
    if t=='EntryProposal':
        keys=[key(v) for v in r['expected_revisions']]
        return len(keys)==len(set(keys)) and ((r['status']=='committed') == (r['assignment_ref'] is not None))
    if t=='ControlLease':
        a=r['effective_from']; b=r['effective_until']
        return b is None or int(a['world_time_us'])<int(b['world_time_us'])
    if t=='ClockState':
        time=r['time']; d=int(r['rate_denominator'])
        return int(time['world_min'])==int(time['world_time_us'])//60000000 and d>0 and 0<=int(r['remainder'])<d
    if t=='PendingDecision':
        a=r['proposed_at']; b=r['deadline']
        return b is None or int(a['world_time_us'])<int(b['world_time_us'])
    if t=='CommitBundleManifest':
        e=r['commit_event']; receipt=r['receipt']
        return r['context']==e['context']==receipt['context'] and e['command_id']==receipt['command_id'] and e['commit_seq']==receipt['commit_seq'] and receipt['status'] in ('committed','interrupted')
    if t=='CheckpointManifest':
        required={'entities','identity_registry','history','receipts','authority','clock','active_reservations','inflight_actions','pending_decisions','rule_bundle','data_bundle','knowledge_projection_refs'}
        kinds=[i['kind'] for i in r['components']]
        return r['context']==r['snapshot']['context'] and required<=set(kinds) and len(kinds)==len(set(kinds))
    return False

out=[]
for row in fixtures:
    valid=validator.is_valid(row['value'])
    passed=valid==row['expected_shape']
    out.append({'fixture':row['id'],'check':'schema_shape','expected':row['expected_shape'],'observed':valid,'pass':passed})
    if valid:
        expected=row.get('expected_semantic',True)
        result=semantic(row['value'])
        out.append({'fixture':row['id'],'check':'limited_local_semantics','expected':expected,'observed':result,'pass':result==expected})
requirements=list(csv.DictReader((p/'requirements.tsv').open(),delimiter='\t'))
cases=list(csv.DictReader((p/'acceptance-cases.tsv').open(),delimiter='\t'))
req={r['要求ID'] for r in requirements}
seen={k for c in cases for k in c['対応要求'].split(',')}
assert req==seen and len(req)==len(requirements)==29
assert len(cases)==len({c['試験ID'] for c in cases})==52
assert all(c['状態'].startswith('未実施') for c in cases)
results={'scope':'design fixtures only; not implementation acceptance', 'base_git_blob':git_blob,'base_top_level_records':len(base['oneOf']),'base_defs':len(base['$defs']),'supplement_records':len(sup['oneOf']),'shape_checks':sum(r['check']=='schema_shape' for r in out),'limited_semantic_checks':sum(r['check']=='limited_local_semantics' for r in out),'pass':sum(r['pass'] for r in out),'fail':sum(not r['pass'] for r in out),'requirement_count':len(req),'acceptance_candidates':len(cases),'acceptance_candidates_executed':0,'checks':out}
(p/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in results.items() if k!='checks'},ensure_ascii=False))
assert all(r['pass'] for r in out)
