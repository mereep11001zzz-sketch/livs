"""Civil fixture boundary; identity != semantic feasibility != execution."""
import math
from adapter import Oracle,fail,digest,as_int
def result(code,**kw):return dict(code=code,production_authorization=False,actual_execution=False,**kw)
def member(r):return dict(**r['ref'],payload_sha256=r['payload_sha256'])
def num(x):return type(x) in (int,float) and math.isfinite(x)
class CivilOracle(Oracle):
 def _records(self,refs,kinds,principal,at):
  if tuple(r.get('kind') for r in refs)!=kinds:return fail('GATE_TYPE'),None
  rs=[self.resolve(r,principal,at) for r in refs]
  for x in rs:
   if x['code']!='IDENTITY_RESOLVED_FIXTURE':return fail(x['code']),None
  if len({(r['world'],r['branch']) for r in refs})!=1:return fail('GATE_SCOPE'),None
  return None,rs
 def storage_gate(self,storage,stock,principal='fixture:reader',at=100):
  err,rs=self._records((storage,stock),('StorageAssessment','ContentState'),principal,at)
  if err:return err
  a,b=[x['payload']['record'] for x in rs]
  if a['container']!=b['container']:return fail('CONTAINER_REVISION_MISMATCH')
  if a['result']!='compatible_candidate' or a['opening_assessment']!='fits' or a['shape_assessment']!='fits':return fail('STORAGE_ASSESSMENT_NOT_CLEAR')
  if b['unit']!='kg' or b['capacity_unit']!='kg':return fail('STOCK_UNIT_UNRESOLVED')
  v=[a['item_mass_kg'],a['current_payload_kg'],a['max_payload_kg'],b['quantity'],b['usable_capacity']]
  if not all(num(x) and x>=0 for x in v):return fail('STOCK_UNKNOWN')
  if a['current_payload_kg']!=b['quantity'] or a['max_payload_kg']!=b['usable_capacity']:return fail('STOCK_PROJECTION_MISMATCH')
  ext=a['oriented_item_extent_m'];inside=a['internal_extent_m']
  if ext is None or inside is None:return fail('STORAGE_EXTENT_UNKNOWN')
  if any(ext[x]>inside[x] for x in ('x_m','y_m','z_m')):return fail('STORAGE_EXTENT_EXCEEDED')
  if b['quantity']+a['item_mass_kg']>b['usable_capacity']:return fail('STORAGE_OVER_CAPACITY')
  return result('STORAGE_CANDIDATE_ONLY',remaining_mass_kg=round(b['usable_capacity']-b['quantity']-a['item_mass_kg'],9),reserved=False,physical_fit_verified=False)
 def articulation_gate(self,joint,installation,principal='fixture:reader',at=100):
  err,rs=self._records((joint,installation),('ArticulationState','PartInstallation'),principal,at)
  if err:return err
  a,b=[x['payload']['record'] for x in rs]
  if a['object']!=b['body'] or a['component']!=b['part']:return fail('INSTALL_COMPONENT_MISMATCH')
  if b['state']!='installed' or as_int(a['at']['world_time_us'])<as_int(b['effective_from']['world_time_us']):return fail('INSTALL_NOT_EFFECTIVE')
  if a['physical_state']!='clear':return fail('JOINT_OBSTRUCTED_OR_UNKNOWN')
  if not all(num(a[x]) for x in ('minimum','maximum','actual_value')) or not a['minimum']<=a['actual_value']<=a['maximum']:return fail('JOINT_RANGE_INVALID')
  # This establishes bounded state consistency; fixed joint is never movement authorization.
  return result('JOINT_STATE_CANDIDATE_ONLY',motion_authorized=False,contact_verified=False)
 def operation_gate(self,operation,condition,chain,principal='fixture:reader',at=100):
  kinds=('ObjectOperationManifest','ObjectCondition','Command','Receipt','CommitEvent','CommitBundleManifest','Snapshot','CheckpointManifest')
  err,rs=self._records((operation,condition,*chain),kinds,principal,at)
  if err:return err
  op,co,cmd,receipt,event,bundle,snap,check=[x['payload']['record'] for x in rs]
  if op['scope']!='civilian' or op['kind']!='clean':return fail('OPERATION_OUTSIDE_CIVIL_FIXTURE')
  if op['state']!='committed':return fail('OPERATION_NOT_COMMITTED')
  if co['object']!=op['object'] or op['object'] not in op['expected_revisions']:return fail('OPERATION_OBJECT_REVISION_MISMATCH')
  if as_int(co['at']['world_time_us'])<as_int(event['time']['world_time_us']):return fail('CONDITION_PRECEDES_COMMIT')
  linked=self.journal_chain(*chain,principal=principal,at=at)
  if linked['code']!='JOURNAL_LINKED_FIXTURE':return linked
  if op['receipt']!=receipt or op['commit_bundle']!=bundle:return fail('OPERATION_EMBEDDED_RECEIPT_BUNDLE_MISMATCH')
  intent={k:op[k] for k in ('operation_id','object','scope','kind','expected_revisions')}
  h=digest(intent)
  if cmd['payload_hash']!=h:return fail('OPERATION_INTENT_MISMATCH')
  links=[l for l in self.registry.get('civil_operation_links',[]) if l['operation']==member(rs[0])]
  if len(links)!=1:return fail('OPERATION_LINK_UNRESOLVED_OR_AMBIGUOUS')
  l=links[0]
  if l['journal']!=[member(x) for x in rs[2:]] or l['condition']!=member(rs[1]) or l['intent_sha256']!=h:return fail('OPERATION_EVIDENCE_MISMATCH')
  return result('CIVIL_OPERATION_JOURNAL_LINKED_FIXTURE',operation_id=op['operation_id'],commit_seq=event['commit_seq'],condition_effect_verified=False,material_posting_verified=False,actual_object_changed=False)
