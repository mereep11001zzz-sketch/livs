"""Independent synthetic ledger inputs. Explicit fixture-issued IDs; never LIVE IDs."""
import copy,json
from adapter import P,CATS,OWNERS,PLANS,locator,digest
from contract_registry import make_wrapper,VAL
SPEC=[
('WorldBaseline','baseline-release-fixture','fixture:baseline-issued','11'),
('PlanetGeometry','planet-baseline-fixture','fixture:planet-issued','4'),
('ClockState','clock-sample-fixture','fixture:clock-issued','17'),
('ControlLease','lease-entry-fixture','fixture:lease-issued','5'),
('SpatialPlacement','placement-entry-fixture','fixture:placement-issued','6'),
('FramePose','frame-pose-fixture','fixture:frame-issued','3'),
('ComponentSlot','cabinet-slot-fixture','fixture:slot-issued','2'),
('ContactAssessment','cabinet-contact-fixture','fixture:contact-issued','8'),
('Command','command-alpha-fixture','fixture:command-alpha-issued','1'),
('Receipt','receipt-alpha-pending','fixture:receipt-alpha-issued','1'),
('Receipt','receipt-alpha-committed','fixture:receipt-alpha-issued','2'),
('CommitEvent','event-alpha-fixture','fixture:event-alpha-issued','1'),
('CommitBundleManifest','bundle-alpha-fixture','fixture:bundle-alpha-issued','1'),
('Snapshot','snapshot-alpha-fixture','fixture:snapshot-alpha-issued','3'),
('CheckpointManifest','checkpoint-alpha-fixture','fixture:checkpoint-alpha-issued','1'),
('Command','command-beta-fixture','fixture:command-beta-issued','1'),
('Receipt','receipt-beta-committed','fixture:receipt-beta-issued','2'),
('CommitEvent','event-beta-fixture','fixture:event-beta-issued','1'),
('CommitBundleManifest','bundle-beta-fixture','fixture:bundle-beta-issued','1'),
('Snapshot','snapshot-beta-fixture','fixture:snapshot-beta-issued','1'),
('CheckpointManifest','checkpoint-beta-fixture','fixture:checkpoint-beta-issued','1')]
def t(us,tick):return {'world_time_us':str(us),'world_min':str(us//60_000_000),'tick_id':str(tick)}
def fixture():
    source={key:make_wrapper(CATS[k],0) for k,key,id,rev in SPEC}
    def r(key):return source[key]['record']
    r('baseline-release-fixture').update(baseline_release_id='test-release-independent',status='draft')
    r('planet-baseline-fixture').update(planet_id='fixture:planet-design',radius_m=1250000,geometry_kind='sphere_candidate',status='candidate')
    r('clock-sample-fixture').update(time=t(60_000_000,101),rate_numerator='288',rate_denominator='37',remainder='0',presence_count='1',offline_policy='stop',run_state='running')
    r('lease-entry-fixture').update(lease_id='fixture:control-lease',lease_epoch='7',controller_id='fixture:controller',effective_from=t(0,0),effective_until=t(120_000_000,120),status='active')
    p=r('placement-entry-fixture');p.update(physical_status='unlocated',placement_version='3',location_reason='synthetic fixture; not actual placement')
    ident=[1.,0.,0.,0.,1.,0.,0.,0.,1.]
    r('frame-pose-fixture')['frame_record']['basis_row_major']=ident
    r('frame-pose-fixture')['rotation_parent_from_child_row_major']=ident
    r('cabinet-slot-fixture').update(slot_id='fixture:cabinet-hinge',nonhazardous_scope='civilian')
    r('cabinet-contact-fixture').update(start=t(60_000_000,101),end=t(60_000_000,101),signed_gap_m=0.0)
    for suffix,seq,us in [('alpha',41,60_000_000),('beta',42,61_000_000)]:
        cmd=r(f'command-{suffix}-fixture');cmd.update(command_id=f'fixture:command-{suffix}',authority_region='fixture:region',authority_epoch='7',controller_id='fixture:controller',payload_hash=digest({'fixture_intent':suffix}),submitted_at=t(us-1,99))
        rc=r(f'receipt-{suffix}-committed');rc.update(command_id=cmd['command_id'],payload_hash=cmd['payload_hash'],status='committed',commit_seq=str(seq))
        ev=r(f'event-{suffix}-fixture');ev.update(command_id=cmd['command_id'],commit_seq=str(seq),time=t(us,101),receipt_ref=f'fixture:receipt-{suffix}-issued',rule_bundle_hash='a'*64)
        b=r(f'bundle-{suffix}-fixture');b.update(commit_event=copy.deepcopy(ev),receipt=copy.deepcopy(rc))
        sn=r(f'snapshot-{suffix}-fixture');sn.update(commit_seq=str(seq),time=t(us,101),rule_bundle_hash=ev['rule_bundle_hash'],receipt_hash=digest(rc))
        cp=r(f'checkpoint-{suffix}-fixture');cp.update(checkpoint_id=f'fixture:checkpoint-{suffix}',snapshot=copy.deepcopy(sn))
    pending=r('receipt-alpha-pending');pending.update(command_id=r('command-alpha-fixture')['command_id'],payload_hash=r('command-alpha-fixture')['payload_hash'],status='pending',commit_seq=None)
    reg={'owners':{},'issues':[]}
    for k,key,id,rev in SPEC:
        c=CATS[k];payload=source[key];assert VAL[c['contract']].is_valid(payload),list(VAL[c['contract']].iter_errors(payload))
        owner=OWNERS[k]
        if owner not in reg['owners']:reg['owners'][owner]={'world':'world:fixture','branch':'branch:fixture','region':'fixture:region','epoch':'7','kinds':[]}
        if k not in reg['owners'][owner]['kinds']:reg['owners'][owner]['kinds'].append(k)
        reg['issues'].append(dict(world='world:fixture',branch='branch:fixture',contract=c['contract'],kind=k,record_id=id,version='0.1.0',revision=rev,source_key=key,payload_sha256=digest(payload),locator=locator(c['contract'],k,payload),owner=owner,region='fixture:region',epoch='7',status='issued',valid_from='0',valid_until='1000',readers=['fixture:reader']))
    by={row['source_key']:row for row in reg['issues']}
    def member(key):return {k:by[key][k] for k in ('world','branch','contract','kind','record_id','version','revision','payload_sha256')}
    journal=[]
    for suffix in ('alpha','beta'):
        journal.append(dict(world='world:fixture',branch='branch:fixture',region='fixture:region',epoch='7',command_id=r(f'command-{suffix}-fixture')['command_id'],commit_seq=r(f'event-{suffix}-fixture')['commit_seq'],members=[member(f'{x}-{suffix}-{y}') for x,y in [('command','fixture'),('receipt','committed'),('event','fixture'),('bundle','fixture')]],checkpoint=[member(f'{x}-{suffix}-fixture') for x in ('snapshot','checkpoint')]))
    return source,reg,journal
def pin(source,registry,journal):
    return dict(mode='synthetic-only',production_authorization=False,digests={k:digest(v) for k,v in [('source',source),('registry',registry),('journal',journal)]})
if __name__=='__main__':
    source,registry,journal=fixture()
    for name,obj in [('fixture-original-payloads',source),('fixture-authority-registry',registry),('fixture-commit-ledger',journal),('fixture-trust-pin',pin(source,registry,journal))]:
        (P/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    print(len(registry['issues']),'exact external fixture issues')
