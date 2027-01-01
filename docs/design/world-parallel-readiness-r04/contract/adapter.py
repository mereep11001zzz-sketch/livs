"""Synthetic external-authority adapter. Exact original schemas are unmodified.
This is not a live registry; no IDs are derived or allocated by this module."""
import copy, json, sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'source'))
from contract_registry import CAT, VAL, canonical, digest
PLANS={(r['contract'],r['kind']):r for r in json.loads((P/'source/ADAPTER-LOCATORS.json').read_text())}
# Explicit dispatch allowlist. Other types must never resolve by generic fallback.
OWNERS={
 'WorldBaseline':'baseline','PlanetGeometry':'geometry','ClockState':'clock',
 'ControlLease':'lease','CommitBundleManifest':'journal','CheckpointManifest':'checkpoint',
 'SpatialPlacement':'placement','FramePose':'frame','ComponentSlot':'design-slot',
 'ContactAssessment':'measurement','Command':'command','Receipt':'receipt',
 'CommitEvent':'journal','Snapshot':'snapshot',
 'MaterialDefinition':'material','ObjectDesignBinding':'design-binding','MassBreakdown':'mass-projection',
 'PartInstallation':'part-lifecycle','ArticulationState':'articulation','StorageAssessment':'storage-assessment',
 'ContentState':'stock','ObjectCondition':'condition','AffordanceBoundary':'affordance',
 'SupplyPort':'supply-port','ObjectOperationManifest':'object-operation',
 'EntityLifecycle':'lifecycle-journal','HistoryFactLink':'history-link','EntryProposal':'entry-registry',
 'PendingDecision':'autonomy-decisions','BoundaryLayer':'boundary-registry','ParcelChange':'parcel-journal',
 'SpatialEdge':'network-registry','RightTerms':'rights-registry','OrgRoleGrant':'organization-registry',
 'AuthorityDecision':'authority-decisions','ContractRevision':'contract-journal',
 'CurrencyDefinition':'currency-registry','AccountBalanceView':'balance-projection','FundsHold':'hold-registry',
 'FXQuote':'quote-registry','SettlementManifest':'settlement-journal','DesignRef':'design-catalogue',
 'DesignAggregate':'design-catalogue','DesignMap':'mapping-registry','FactRef':'fact-link-registry',
 'KnowledgeRef':'knowledge-projection','Migration':'migration-journal','Branch':'branch-registry',
 'BioClock':'bio-clock-projection'}
CATS={c['kind']:c for c in CAT.values() if c['kind'] in OWNERS}
EXPECTED_CTX_KEYS=('world_id','branch_id','schema_version')
CATALOGUE={'DesignRef','DesignAggregate'}
def context_for(k,b):
    if k in CATALOGUE:return None
    if k=='FactRef':
        if b['fact']['context']!=b['subject']['context']:return None
        return b['fact']['context']
    if k=='KnowledgeRef':
        return b['observer']['context']
    if k=='BioClock':return b['individual']['context']
    return b['context']
def locator(urn,kind,wrapper):
    return {k:wrapper['record'][k] for k in PLANS[urn,kind]['locator_required_fields']}
def key(r):return tuple(r[k] for k in ('world','branch','contract','record_id','version','revision'))
def scope(r): return (r['world'],r['branch'],r['contract'],r['kind'],r['version'])
def as_int(x):
    if not isinstance(x,str) or not x.isascii() or not x.isdecimal() or (len(x)>1 and x[0]=='0'):raise ValueError('counter')
    return int(x)
def fail(code):return {'code':code,'production_authorization':False}
class Oracle:
    def __init__(self,trust,registry,source,journal):
        # 'trust' is externally pinned test evidence, not values from the adapter caller.
        self.trust=copy.deepcopy(trust);self.registry=copy.deepcopy(registry)
        self.source=copy.deepcopy(source);self.journal=copy.deepcopy(journal)
    def preflight(self):
        if not isinstance(self.trust.get('digests'),dict):return 'TRUST_DIGEST_MISMATCH'
        if self.trust.get('mode')!='synthetic-only' or self.trust.get('production_authorization') is not False:return 'NOT_SYNTHETIC'
        if any(digest(getattr(self,k))!=self.trust['digests'].get(k) for k in ('source','registry','journal')):return 'TRUST_DIGEST_MISMATCH'
        return 'OK'
    def verify_row(self,row,req,principal,at):
        k=row['kind'];c=CATS.get(k)
        if not c or c['contract']!=row['contract']:return fail('UNSUPPORTED_TYPE')
        if row['owner']!=OWNERS[k]:return fail('WRONG_OWNER')
        owner=self.registry['owners'].get(row['owner'])
        if owner is None or k not in owner['kinds']:return fail('AUTHORITY_UNKNOWN')
        if (row['region'],row['epoch'])!=(owner['region'],owner['epoch']):return fail('AUTHORITY_EPOCH_OR_REGION')
        if (row['world'],row['branch'])!=(owner['world'],owner['branch']):return fail('AUTHORITY_SCOPE')
        if type(at) is not int or not (as_int(row['valid_from'])<=at<as_int(row['valid_until'])):return fail('AUTHORITY_TIME')
        if principal not in row['readers']:return fail('ACCESS_DENIED')
        if row['status']!='issued':return fail('IDENTITY_NOT_ISSUED')
        if req['kind']!=k:return fail('TYPE_MISMATCH')
        if req.get('region')!=row['region'] or req.get('epoch')!=row['epoch']:return fail('REQUEST_AUTHORITY_MISMATCH')
        payload=self.source.get(row['source_key'])
        if payload is None:return fail('SOURCE_UNRESOLVED')
        if digest(payload)!=row['payload_sha256']:return fail('PAYLOAD_DIGEST_MISMATCH')
        if not VAL[row['contract']].is_valid(payload):return fail('SOURCE_SCHEMA_INVALID')
        if payload.get(c['tag'])!=k:return fail('SOURCE_TYPE_MISMATCH')
        b=payload['record'];ctx=context_for(k,b)
        if k in CATALOGUE:
            # The catalogue issuance lives only in an isolated namespace, not a live Liv/world record.
            if row.get('scope_type')!='catalogue-only' or (row['world'],row['branch'])!=('world:design-catalogue','branch:catalogue-fixture'):
                return fail('CATALOGUE_SCOPE_MISMATCH')
            ver=b['catalog_version'] if k=='DesignRef' else b['source']['catalog_version']
            if ver!=row['version']:return fail('SOURCE_CONTEXT_MISMATCH')
        elif ctx is None or tuple(ctx[k] for k in EXPECTED_CTX_KEYS)!=(row['world'],row['branch'],row['version']):return fail('SOURCE_CONTEXT_MISMATCH')
        if locator(row['contract'],k,payload)!=row['locator']:return fail('SOURCE_LOCATOR_MISMATCH')
        if k=='Command' and (b['authority_region'],b['authority_epoch'])!=(row['region'],row['epoch']):return fail('COMMAND_AUTHORITY_MISMATCH')
        return {'code':'CATALOGUE_RECORD_RESOLVED_FIXTURE' if k in CATALOGUE else 'IDENTITY_RESOLVED_FIXTURE','catalogue_only':k in CATALOGUE,'ref':{k:row[k] for k in ('world','branch','contract','kind','record_id','version','revision')},'source_key':row['source_key'],'payload_sha256':row['payload_sha256'],'payload':copy.deepcopy(payload),'authority':{'owner':row['owner'],'region':row['region'],'epoch':row['epoch']},'production_authorization':False}
    def resolve(self,req,principal='fixture:reader',at=100):
        pre=self.preflight()
        if pre!='OK':return fail(pre)
        if not isinstance(req,dict):return fail('INCOMPLETE_REFERENCE')
        if req.get('kind') not in CATS:return fail('UNSUPPORTED_TYPE')
        if not all(k in req for k in ('world','branch','contract','record_id','version','revision','kind')):return fail('INCOMPLETE_REFERENCE')
        if not all(isinstance(req[k],str) and req[k] for k in ('world','branch','contract','record_id','version','revision')):return fail('INCOMPLETE_REFERENCE')
        try:as_int(req['revision'])
        except ValueError:return fail('INCOMPLETE_REFERENCE')
        exact=[r for r in self.registry['issues'] if key(r)==key(req)]
        if len(exact)>1:return fail('AMBIGUOUS_IDENTITY')
        if not exact:return fail('REFERENCE_UNRESOLVED')
        row=exact[0]
        # A locator may repeat over revisions, but must not identify different IDs at an identical revision.
        collision=[r for r in self.registry['issues'] if scope(r)==scope(row) and r['revision']==row['revision'] and r['locator']==row['locator']]
        if len(collision)!=1:return fail('AMBIGUOUS_LOCATOR')
        return self.verify_row(row,req,principal,at)
    def adapt_source(self,urn,kind,source_key,wrapper,principal='fixture:reader',at=100):
        pre=self.preflight()
        if pre!='OK':return fail(pre)
        c=CATS.get(kind)
        if not c or c['contract']!=urn:return fail('UNSUPPORTED_TYPE')
        if not VAL[urn].is_valid(wrapper):return fail('SOURCE_SCHEMA_INVALID')
        if wrapper.get(c['tag'])!=kind:return fail('SOURCE_TYPE_MISMATCH')
        found=[r for r in self.registry['issues'] if r['contract']==urn and r['kind']==kind and r['source_key']==source_key]
        if len(found)>1:return fail('AMBIGUOUS_SOURCE')
        if not found:return fail('IDENTITY_NOT_ISSUED')
        row=found[0]
        if digest(wrapper)!=row['payload_sha256']:return fail('PAYLOAD_DIGEST_MISMATCH')
        return self.resolve(row,principal,at)
    def journal_chain(self,command,receipt,event,bundle,snapshot,checkpoint,principal='fixture:reader',at=100):
        expected=('Command','Receipt','CommitEvent','CommitBundleManifest','Snapshot','CheckpointManifest')
        refs=(command,receipt,event,bundle,snapshot,checkpoint)
        if tuple(r.get('kind') for r in refs)!=expected:return fail('JOURNAL_TYPE')
        results=[self.resolve(r,principal,at) for r in refs]
        for r in results:
            if r['code']!='IDENTITY_RESOLVED_FIXTURE':return fail(r['code'])
        if len({(r['world'],r['branch']) for r in refs})!=1:return fail('JOURNAL_SCOPE')
        c,r,e,b,s,p=[x['payload']['record'] for x in results]
        if r['status']!='committed' or r['commit_seq'] is None:return fail('RECEIPT_NOT_COMMITTED')
        if c['command_id']!=r['command_id'] or c['payload_hash']!=r['payload_hash']:return fail('COMMAND_RECEIPT_MISMATCH')
        if e['command_id']!=c['command_id'] or e['commit_seq']!=r['commit_seq'] or e['receipt_ref']!=receipt['record_id']:return fail('COMMIT_CAUSALITY')
        if as_int(e['time']['world_time_us'])<as_int(c['submitted_at']['world_time_us']):return fail('COMMIT_PRECEDES_COMMAND')
        if b['commit_event']!=e or b['receipt']!=r:return fail('BUNDLE_MISMATCH')
        # Explicit causal ledger keyed by exact resolved record refs and payload digests.
        candidates=[j for j in self.journal if j['command_id']==c['command_id'] and j['world']==command['world'] and j['branch']==command['branch']]
        if len(candidates)!=1:return fail('JOURNAL_AMBIGUOUS_OR_UNRESOLVED')
        j=candidates[0]
        if (j['region'],j['epoch'])!=(c['authority_region'],c['authority_epoch']):return fail('JOURNAL_AUTHORITY')
        if j['commit_seq']!=e['commit_seq'] or j['members']!=[{**rr['ref'],'payload_sha256':rr['payload_sha256']} for rr in results[:4]]:return fail('JOURNAL_EVIDENCE_MISMATCH')
        # Watermark alone cannot prove inclusion. Synthetic exact checkpoint has independent prefix membership.
        if as_int(s['commit_seq'])<as_int(e['commit_seq']):return fail('SNAPSHOT_WATERMARK')
        if s['rule_bundle_hash']!=e['rule_bundle_hash'] or as_int(s['time']['world_time_us'])<as_int(e['time']['world_time_us']):return fail('SNAPSHOT_CAUSALITY')
        if p['snapshot']!=s:return fail('CHECKPOINT_MISMATCH')
        if j['checkpoint']!=[{**rr['ref'],'payload_sha256':rr['payload_sha256']} for rr in results[4:]]:return fail('CHECKPOINT_EVIDENCE_MISMATCH')
        if digest(r)!=s['receipt_hash']:return fail('SNAPSHOT_RECEIPT_PREFIX_MISMATCH')
        return {'code':'JOURNAL_LINKED_FIXTURE','command_id':c['command_id'],'commit_seq':e['commit_seq'],'snapshot_watermark':s['commit_seq'],'production_authorization':False,'actual_execution':False}
