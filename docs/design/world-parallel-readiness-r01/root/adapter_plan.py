"""Non-self types: locator candidates only. No invented runtime record_id or revision.
All fields must exist in fixed schema; source-derived locators do not imply authority."""
import json
from pathlib import Path
from contract_registry import CAT, deref
P=Path(__file__).parent
# Explicit named-field locators based on fixed required fields. Even when unique
# in a fixture, authority must issue a record ID/revision before a PayloadRef.
draft={
'WorldBaseline':('context,lineage_id,baseline_release_id','baseline registry'),
'EntityLifecycle':('context,entity_id,commit_seq,change_kind,after_revision','lifecycle event journal; same-commit ordinal if necessary'),
'HistoryFactLink':('context,fact_id','history authority'),
'EntryProposal':('context,proposal_id','entry/assignment authority'),
'ControlLease':('context,lease_id,lease_epoch','controller lease registry'),
'ClockState':('context,time','shared world clock snapshot authority'),
'PendingDecision':('context,decision_id','autonomy decision registry'),
'CommitBundleManifest':('context,commit_event','commit journal'),
'CheckpointManifest':('context,checkpoint_id','checkpoint registry'),
'PlanetGeometry':('context,planet_id','baseline geometry authority'),
'FramePose':('context,frame_record,pose_version','frame graph authority'),
'SpatialPlacement':('context,entity,placement_version','placement authority'),
'BoundaryLayer':('context,layer_id,geometry_version','geography layer registry'),
'ParcelChange':('context,commit_ref,operation,previous_parcels,new_parcels','land change journal; ordinal if needed'),
'SpatialEdge':('context,edge_id,effective_from','network authority'),
'RightTerms':('context,right','rights registry'),
'OrgRoleGrant':('context,grant_id','organization authority'),
'AuthorityDecision':('context,decision_id','decision registry'),
'ContractRevision':('context,contract,previous_revision,effective_commit_ref','contract journal; proposed vs effective disambiguation'),
'CurrencyDefinition':('context,currency,effective_from','currency authority'),
'AccountBalanceView':('context,account,as_of_seq','ledger projection authority'),
'FundsHold':('context,hold_id','funds hold registry'),
'FXQuote':('context,quote,issued_at','quote registry'),
'SettlementManifest':('context,settlement_id','settlement journal'),
'MaterialDefinition':('context,material,material_version','typed material/asset registry'),
'ObjectDesignBinding':('context,blueprint,design_source','asset binding/version registry'),
'MassBreakdown':('context,object,geometry_ref,rule_ref','physical projection authority'),
'ComponentSlot':('context,blueprint,slot_id','design slot registry'),
'PartInstallation':('context,body,slot_id,effective_from,authority_commit','part lifecycle authority'),
'ArticulationState':('context,object,component,joint_id,at','joint state authority'),
'ContactAssessment':('context,object_a,object_b,geometry_a,geometry_b,pose_a,pose_b,query_kind,start,end','query/measurement registry; sequence if repeated'),
'StorageAssessment':('context,item,container,condition_ref','assessment registry; trial ID required'),
'ContentState':('context,container,content_design,at','content stock authority'),
'ObjectCondition':('context,object,component,at','condition journal'),
'AffordanceBoundary':('context,object,interaction_id','affordance registry'),
'SupplyPort':('context,object,port_id','port registry'),
'ObjectOperationManifest':('context,operation_id','operation journal'),
'DesignRef':('commit,path,raw_key,catalog_version','source catalogue only; never a live identity'),
'DesignAggregate':('source,zone_ref,metric,scenario,period,unit,denominator_ref','design aggregate catalogue only'),
'DesignMap':('source,context,mapping_version','mapping registry; authority on actual generation receipt'),
'Command':('context,command_id','command journal; payload hash immutable'),
'Receipt':('context,command_id,payload_hash,status,commit_seq','receipt journal; pending/committed distinction'),
'FactRef':('fact,subject,effective_from','fact link registry; not the fact identity itself'),
'KnowledgeRef':('observer,observation_ref,belief_ref','knowledge projection registry'),
'CommitEvent':('context,commit_seq','commit journal, authority epoch/region from canonical ledger'),
'Snapshot':('context,commit_seq,state_hash','snapshot registry; not current-head guarantee'),
'Migration':('context,from_version,to_version,input_hash,output_hash','migration journal'),
'Branch':('context,parent_branch,fork_seq,fork_hash','branch registry'),
'BioClock':('individual,bio_time_us','bio-clock snapshot authority; not independent person')
}
nonself=[c for c in CAT.values() if not c['has_native_self']]
assert {c['kind'] for c in nonself}==set(draft)
out=[]
for c in nonself:
 ks,authority=draft[c['kind']];fields=ks.split(',')
 d,_=deref(c['definition'],c['contract']);assert all(x in d['required'] for x in fields)
 out.append(dict(contract=c['contract'],kind=c['kind'],locator_required_fields=fields,expected_authoritative_owner_candidate=authority,identity_status='ADAPTER_REQUIRED',revision_status='AUTHORITY_MINT_OR_EXPLICIT_MAP_REQUIRED',note='locator field coverage only; uniqueness, exact revision, provenance, access and source-authority mapping not proven'))
(P/'ADAPTER-LOCATORS.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print('49 adapter candidate locator fields checked in fixed schemas; no live mapping')
