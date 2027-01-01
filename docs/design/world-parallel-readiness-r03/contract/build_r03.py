"""New explicit fixture-issued civil F04 records; old rows are preserved verbatim."""
import copy,json
from adapter import P,CATS,OWNERS,PLANS,locator,digest
from contract_registry import make_wrapper,VAL
from build_fixture import pin,t
L=lambda n:json.loads((P/'prior'/n).read_text())
SPEC=[
 ('MaterialDefinition','oak-material','fixture:issued-oak','1'),
 ('ObjectDesignBinding','chair-design','fixture:issued-chair-design','1'),
 ('MassBreakdown','chair-mass','fixture:issued-chair-mass','1'),
 ('PartInstallation','chair-seat-install','fixture:issued-seat-install','1'),
 ('ArticulationState','chair-joint','fixture:issued-chair-joint','1'),
 ('StorageAssessment','cabinet-book-trial','fixture:issued-book-trial','1'),
 ('ContentState','cabinet-content','fixture:issued-cabinet-content','1'),
 ('ObjectCondition','chair-condition','fixture:issued-chair-condition','1'),
 ('AffordanceBoundary','chair-sit','fixture:issued-chair-sit','1'),
 ('SupplyPort','sink-water','fixture:issued-sink-port','1'),
 ('ObjectOperationManifest','chair-clean-proposed','fixture:issued-chair-clean','1'),
 ('ObjectOperationManifest','chair-clean-committed','fixture:issued-chair-clean','2'),
 ('Command','command-gamma-fixture','fixture:command-gamma-issued','1'),
 ('Receipt','receipt-gamma-committed','fixture:receipt-gamma-issued','2'),
 ('CommitEvent','event-gamma-fixture','fixture:event-gamma-issued','1'),
 ('CommitBundleManifest','bundle-gamma-fixture','fixture:bundle-gamma-issued','1'),
 ('Snapshot','snapshot-gamma-fixture','fixture:snapshot-gamma-issued','1'),
 ('CheckpointManifest','checkpoint-gamma-fixture','fixture:checkpoint-gamma-issued','1')]
NEW_KINDS={k for k,_,_,_ in SPEC if k not in ['Command','Receipt','CommitEvent','CommitBundleManifest','Snapshot','CheckpointManifest']}
def fixture():
 s=L('fixture-original-payloads.json');r=L('fixture-authority-registry.json');j=L('fixture-commit-ledger.json')
 for k,n,id,rev in SPEC:s[n]=make_wrapper(CATS[k],0)
 def b(n):return s[n]['record']
 ctx={'world_id':'world:fixture','branch_id':'branch:fixture','schema_version':'0.1.0'}
 def live(id,rev='1'):return dict(context=copy.deepcopy(ctx),id='fixture:'+id,revision=rev)
 def payload(kind,n,rev='1'):return dict(contract=CATS[kind]['contract'],record_id=n,version='0.1.0',revision=rev)
 chair=live('chair-A');book=live('book-A');cabinet=live('cabinet-A');seat=live('seat-A');blueprint=live('chair-design-A')
 b('oak-material').update(material=live('oak-A'),category='solid')
 b('chair-design').update(blueprint=blueprint,dimensions_m={'x_m':.5,'y_m':.9,'z_m':.5},scope='civilian',binding_status='candidate')
 mass=b('chair-mass');mass.update(object=chair,total_mass_kg=5.,status='complete_nominal',center_of_mass_m={'x_m':0.,'y_m':0.5,'z_m':0.})
 mass['terms'][0].update(mass_kg=5.,centroid_local_m=mass['center_of_mass_m'])
 b('chair-seat-install').update(body=chair,slot_id='fixture:chair-seat-slot',part=seat,state='installed',effective_from=t(60_000_000,101))
 b('chair-joint').update(object=chair,component=seat,joint_id='fixture:chair-seat-fixed',kind='fixed',unit='rad',minimum=0.,maximum=0.,actual_value=0.,at=t(60_000_000,101))
 b('cabinet-book-trial').update(item=book,container=cabinet,oriented_item_extent_m={'x_m':.2,'y_m':.3,'z_m':.04},internal_extent_m={'x_m':.5,'y_m':.4,'z_m':.3},item_mass_kg=.6,current_payload_kg=3.,max_payload_kg=5.,shape_assessment='fits',opening_assessment='fits',result='compatible_candidate')
 b('cabinet-content').update(container=cabinet,quantity=3.,unit='kg',usable_capacity=5.,capacity_unit='kg',at=t(60_000_000,101))
 b('chair-condition').update(object=chair,at=t(62_000_000,102))
 b('chair-sit').update(object=chair,interaction_id='fixture:sit-chair-A')
 b('sink-water').update(object=live('sink-A'),port_id='fixture:sink-water-in',state='disconnected',network_connection=None)
 op=b('chair-clean-proposed');op.update(operation_id='fixture:chair-clean-op',object=chair,scope='civilian',kind='clean',expected_revisions=[chair],state='proposed')
 intent={k:copy.deepcopy(op[k]) for k in ('operation_id','object','scope','kind','expected_revisions')}
 cmd=b('command-gamma-fixture');cmd.update(command_id='fixture:command-gamma',authority_region='fixture:region',authority_epoch='7',controller_id='fixture:controller',payload_hash=digest(intent),submitted_at=t(61_999_999,101))
 rc=b('receipt-gamma-committed');rc.update(command_id=cmd['command_id'],payload_hash=cmd['payload_hash'],status='committed',commit_seq='43')
 ev=b('event-gamma-fixture');ev.update(command_id=cmd['command_id'],commit_seq='43',time=t(62_000_000,102),receipt_ref='fixture:receipt-gamma-issued',rule_bundle_hash='a'*64)
 bundle=b('bundle-gamma-fixture');bundle.update(commit_event=copy.deepcopy(ev),receipt=copy.deepcopy(rc))
 sn=b('snapshot-gamma-fixture');sn.update(commit_seq='43',time=t(62_000_000,102),rule_bundle_hash=ev['rule_bundle_hash'],receipt_hash=digest(rc))
 cp=b('checkpoint-gamma-fixture');cp.update(checkpoint_id='fixture:checkpoint-gamma',snapshot=copy.deepcopy(sn))
 b('chair-clean-committed').update(copy.deepcopy(op));b('chair-clean-committed').update(receipt=copy.deepcopy(rc),commit_bundle=copy.deepcopy(bundle),state='committed')
 for k,n,id,rev in SPEC:
  c=CATS[k];o=OWNERS[k];payload0=s[n]
  assert VAL[c['contract']].is_valid(payload0),(n,list(VAL[c['contract']].iter_errors(payload0)))
  if o not in r['owners']:r['owners'][o]={'world':'world:fixture','branch':'branch:fixture','region':'fixture:region','epoch':'7','kinds':[]}
  if k not in r['owners'][o]['kinds']:r['owners'][o]['kinds'].append(k)
  r['issues'].append(dict(world='world:fixture',branch='branch:fixture',contract=c['contract'],kind=k,record_id=id,version='0.1.0',revision=rev,source_key=n,payload_sha256=digest(payload0),locator=locator(c['contract'],k,payload0),owner=o,region='fixture:region',epoch='7',status='issued',valid_from='0',valid_until='1000',readers=['fixture:reader']))
 by={x['source_key']:x for x in r['issues']}
 def member(n):return {k:by[n][k] for k in ('world','branch','contract','kind','record_id','version','revision','payload_sha256')}
 gamma=[f'{x}-gamma-{y}' for x,y in [('command','fixture'),('receipt','committed'),('event','fixture'),('bundle','fixture'),('snapshot','fixture'),('checkpoint','fixture')]]
 j.append(dict(world='world:fixture',branch='branch:fixture',region='fixture:region',epoch='7',command_id=cmd['command_id'],commit_seq='43',members=[member(x) for x in gamma[:4]],checkpoint=[member(x) for x in gamma[4:]]))
 # Explicit independently pinned linkage to operation provenance, not inferred from equal ID or receipt.
 r['civil_operation_links']=[dict(operation=member('chair-clean-committed'),journal=[member(x) for x in gamma],intent_sha256=digest(intent),condition=member('chair-condition'))]
 return s,r,j
if __name__=='__main__':
 s,r,j=fixture()
 for n,o in [('fixture-original-payloads',s),('fixture-authority-registry',r),('fixture-commit-ledger',j),('fixture-trust-pin',pin(s,r,j))]:(P/(n+'.json')).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
 print(len(r['issues']),'issues;',len(NEW_KINDS),'new F04 types')
