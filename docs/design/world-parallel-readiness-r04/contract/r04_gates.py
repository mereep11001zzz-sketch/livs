"""Civil candidate gates; all returned outcomes strictly non-authoritative."""
from civil_gates import CivilOracle
from adapter import fail,as_int
from fractions import Fraction
import math
def ok(code,**kw):return {'code':code,'production_authorization':False,'actual_execution':False,**kw}
def time(t):return as_int(t['world_time_us'])
class R04Oracle(CivilOracle):
 def bodies(self,refs,kinds):
  if tuple(r.get('kind') for r in refs)!=tuple(kinds):return fail('GATE_TYPE_MISMATCH')
  results=[self.resolve(r) for r in refs]
  for a in results:
   if a['code'] not in ('IDENTITY_RESOLVED_FIXTURE','CATALOGUE_RECORD_RESOLVED_FIXTURE'):return fail(a['code'])
  return [a['payload']['record'] for a in results]
 def funds_candidate(self,balance,hold,currency,quote,settlement,at=62_000_000):
  v=self.bodies([balance,hold,currency,quote,settlement],['AccountBalanceView','FundsHold','CurrencyDefinition','FXQuote','SettlementManifest'])
  if isinstance(v,dict):return v
  b,h,c,q,s=v
  if not b['account']==h['account'] or not b['currency']==h['currency']==c['currency']==q['source_currency']==q['fee_currency']:return fail('FUNDS_IDENTITY_MISMATCH')
  if h['state']!='held' or h['expires_at'] is None or not at<time(h['expires_at']):return fail('HOLD_NOT_OPEN')
  n=as_int(h['amount_minor']);used=as_int(h['captured_minor']);held=as_int(b['held_minor']);posted=int(b['posted_minor'])
  if not 0<=used<=n or held<n-used or posted<held:return fail('HOLD_OR_BALANCE_INVALID')
  if not time(q['issued_at'])<=at<time(q['expires_at']):return fail('QUOTE_EXPIRED_OR_NOT_YET')
  if s['state']!='proposed' or s['commit_ref'] is not None or s['receipt'] is not None:return fail('SETTLEMENT_NOT_PROPOSAL')
  if s['quote_ref']!=q['quote'] or len(s['hold_refs'])!=1 or s['hold_refs'][0]!={'context':h['context'],'id':h['hold_id'],'revision':hold['revision']}:return fail('PROPOSAL_LINK_MISMATCH')
  # This single fixture has explicit minor-unit account debit and credit on one currency; FX amount is a separate hypothetical.
  lines=[l for p in s['posting_records'] for l in p['lines']]
  if any(p['command_id']!=s['command_id'] for p in s['posting_records']):return fail('POSTING_CAUSE_MISMATCH')
  if len(lines)!=2 or any(l['domain']!='money' or l['unit']!=c['display_code'] or l['signed_minor'] is None or l['signed_si'] is not None for l in lines):return fail('POSTING_UNIT_MISMATCH')
  if sum(int(l['signed_minor']) for l in lines)!=0:return fail('POSTING_NOT_BALANCED')
  debit=-sum(int(l['signed_minor']) for l in lines if l['account']==b['account'])
  if debit<=0 or debit>n-used:return fail('POSTING_EXCEEDS_HOLD')
  fee=as_int(q['fee_minor']);num=as_int(q['rate_numerator']);den=as_int(q['rate_denominator'])
  if num<=0 or den<=0:return fail('QUOTE_RATE_INVALID')
  rate=Fraction(num,den)
  if debit<fee:return fail('FEE_EXCEEDS_DEBIT')
  gross=(debit-fee)*rate
  return ok('FUNDS_PROPOSAL_ONLY',available_unheld_minor=posted-held,hold_remaining_minor=n-used,illustrative_fx_net_minor_fraction=[gross.numerator,gross.denominator],settled=False,posted=False)
 def parcel_candidate(self,ref):
  v=self.bodies([ref],['ParcelChange'])
  if isinstance(v,dict):return v
  p=v[0];ids=[x['id'] for x in p['previous_parcels']+p['new_parcels']]
  if len(ids)!=len(set(ids)):return fail('PARCEL_DUPLICATE_ID')
  if p['status']!='proposed' or p['commit_ref'] is not None:return fail('PARCEL_NOT_PROPOSED')
  if p['operation']!='split' or len(p['previous_parcels'])!=1 or len(p['new_parcels'])<2:return fail('PARCEL_OPERATION_INVALID')
  if len(p['new_area_m2'])!=len(p['new_parcels']) or abs(sum(p['new_area_m2'])-p['parent_area_m2'])>p['survey_tolerance_m2']:return fail('PARCEL_AREA_NOT_CONSERVED')
  return ok('PARCEL_AREA_CANDIDATE_ONLY',change_applied=False)
 def route_candidate(self,ref,at=62_000_000,width=.65,height=1.7,grade=.05):
  v=self.bodies([ref],['SpatialEdge'])
  if isinstance(v,dict):return v
  p=v[0]
  if p['physical_state']!='open':return fail('EDGE_NOT_OPEN')
  if at<time(p['effective_from']) or (p['effective_to'] is not None and at>=time(p['effective_to'])):return fail('EDGE_NOT_EFFECTIVE')
  if any(p[k] is None for k in ['width_m','clearance_m','max_abs_grade']):return fail('EDGE_MEASURES_UNKNOWN')
  if p['width_m']<width or p['clearance_m']<height or p['max_abs_grade']>grade:return fail('EDGE_LIMIT_EXCEEDED')
  return ok('EDGE_DIMENSION_CANDIDATE_ONLY',traversal_authorized=False)
 def knowledge_candidate(self,fact,knowledge):
  v=self.bodies([fact,knowledge],['FactRef','KnowledgeRef'])
  if isinstance(v,dict):return v
  f,k=v
  if k['source_fact']!=f:return fail('FACT_LINK_MISMATCH')
  if f['announced_at'] is None or k['received_at'] is None:return fail('KNOWLEDGE_TIME_UNKNOWN')
  if not time(f['effective_from'])<=time(f['announced_at'])<=time(k['observed_at'])<=time(k['received_at']):return fail('KNOWLEDGE_CAUSALITY')
  return ok('KNOWLEDGE_CANDIDATE_ONLY',belief_confirmed=False,actual_observation=False)
 def design_candidate(self,source,aggregate,mapping):
  v=self.bodies([source,aggregate,mapping],['DesignRef','DesignAggregate','DesignMap'])
  if isinstance(v,dict):return v
  s,a,m=v
  if a['source']!=s or m['source']!=s:return fail('DESIGN_SOURCE_LINK_MISMATCH')
  if m['status']!='unmapped' or m['runtime_targets'] or m['generation_receipt_ref'] is not None:return fail('DESIGN_RUNTIME_UNQUALIFIED')
  return ok('DESIGN_CATALOGUE_ONLY',runtime_targets=0,identity_minted=False)
 def role_candidate(self,grant,decision):
  v=self.bodies([grant,decision],['OrgRoleGrant','AuthorityDecision'])
  if isinstance(v,dict):return v
  g,d=v
  if g['organization']!=d['organization']:return fail('ROLE_ORG_MISMATCH')
  expected={k:decision[k] for k in ('contract','record_id','version','revision')}
  if g['decision_ref']!=expected:return fail('ROLE_DECISION_LINK_MISMATCH')
  if d['outcome']!='approved':return fail('ROLE_DECISION_NOT_APPROVED')
  return fail('ROLE_AUTHORIZATION_UNQUALIFIED')
 def decision_candidate(self,ref,at=62_000_000):
  v=self.bodies([ref],['PendingDecision'])
  if isinstance(v,dict):return v
  d=v[0]
  if d['status']!='pending' or d['resolution_receipt'] is not None:return fail('DECISION_NOT_PENDING')
  if at<time(d['proposed_at']) or (d['deadline'] is not None and at>=time(d['deadline'])):return fail('DECISION_OUTSIDE_WINDOW')
  return ok('DECISION_PENDING_CANDIDATE_ONLY',resolved=False)
 def entry_candidate(self,ref):
  v=self.bodies([ref],['EntryProposal'])
  if isinstance(v,dict):return v
  if v[0]['status'] in ('rejected','expired'):return fail('ENTRY_NOT_ELIGIBLE')
  # Even a source which says committed cannot mint/assign without permit and a receipt.
  return fail('ENTRY_ASSIGNMENT_UNQUALIFIED')
 def branch_candidate(self,ref,snapshot):
  v=self.bodies([ref,snapshot],['Branch','Snapshot'])
  if isinstance(v,dict):return v
  b,s=v
  if b['parent_branch']!=s['context']['branch_id']:return fail('BRANCH_PARENT_MISMATCH')
  if b['fork_seq']!=s['commit_seq'] or b['fork_hash']!=s['state_hash']:return fail('BRANCH_FORK_MISMATCH')
  return fail('BRANCH_CREATION_UNQUALIFIED')
 def migration_candidate(self,ref):
  v=self.bodies([ref],['Migration'])
  if isinstance(v,dict):return v
  if v[0]['result']!='passed':return fail('MIGRATION_NOT_VERIFIED')
  return fail('MIGRATION_RUNTIME_UNQUALIFIED')
 def bioclock_candidate(self,ref):
  v=self.bodies([ref],['BioClock'])
  if isinstance(v,dict):return v
  b=v[0]
  # Neither an actor's accumulated seconds nor an observed biological state is a clock mutation.
  return ok('BIOCLOCK_PROJECTION_ONLY',bio_time_us=b['bio_time_us'],action_seconds=b['action_seconds'],advanced=False,new_person_created=False)
