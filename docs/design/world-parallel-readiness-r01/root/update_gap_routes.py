"""Preserve prior 99-gap identities and status; append evidence links only."""
import csv,json
from pathlib import Path
from collections import Counter
P=Path(__file__).parent
old=list(csv.DictReader(open(P/'gap-readiness.tsv'),delimiter='\t'))
rep=list(csv.DictReader(open(P.parent/'representative/acceptance-handoff.tsv'),delimiter='\t'))
rep_by={r['gap_id']:r for r in rep}
assert len(old)==99 and len({r['元不足ID'] for r in old})==99
assert len(rep_by)==24 and set(rep_by)<={r['元不足ID'] for r in old}
assert all(r['actual_closed']=='False' for r in rep)
evidence={
'GAP-W01':('PK02','F06 world seconds; source/branch/version/typed exact reference'),
'GAP-W02':('PK02','134-type catalog; 85 native_self fixture resolver; 49 adapter required'),
'GAP-W05':('PK02','synthetic repeat/conflict refusal; real commit authority pending'),
'GAP-T01':('PK02','365/185 calendar maintained; candidate monthly period bindings'),
'GAP-T02':('PK02','read-only identity+hash; actual recovery/migration not implemented'),
'GAP-U09':('PK02','three-track evidence admission, separate authority'),
'GAP-W10':('PK10','existing acceptance kept; new design-only evidence no product gate'),
'GAP-W09':('PK11','fixed 125 candidate and 22 skill recheck; no new recognition'),
'GAP-U08':('PK11','68 existing skill-to-track mappings; no new recognition'),
'GAP-W07':('PK08-climate','R21 bottom phase boundary; candidate natural table + module I/O'),
'GAP-N01':('PK08-climate','exact R02 geography version and ID crosswalk, no adoption change'),
'GAP-N02':('PK08-climate/supply','177 IDs exact; separate P0/P1 and candidate climate'),
'GAP-N04':('PK08-climate/supply','Jan/Jul routed volume replay; candidate source/capacity/quality constraints'),
'GAP-N05':('PK08-climate','2124 monthly diagnostic rows, 365 days; no real forcing'),
'GAP-N06':('PK08-climate/supply','finite resource/food inputs and qualification gate; no actual ecology'),
'GAP-N07':('PK08-climate/supply','N08 90-day hypothetical no-rain/service loss sensitivity, not hazard forecast'),
'GAP-N09':('PK08-climate/supply','geography/drainage version joins; ownership/rights remain'),
'GAP-A10':('PK08-supply','177-country food and irrigation sensitivity; not actual agriculture'),
'GAP-S09':('PK08-supply','P0/P1 baseline stress; actual economics/household and labor remain'),
'GAP-S01':('PK08-supply','177 identity and P0/P1 demographic baseline; not history/culture acceptance'),
'GAP-S10':('PK08-supply','financial/economic inputs referenced, actual currency/market pending'),
'GAP-O11':('PK08-supply','finite candidate delivered food and storage; actual inventory/retail pending'),
'GAP-O08':('PK08-climate/supply','candidate intake/route/cargo constraints; no actual facility'),
'GAP-A11':('PK10','actual supplied food requires authoritative admission; representative candidate test only')
}
by={r['元不足ID']:r for r in old};assert set(evidence)<=set(by)
rows=[]
for r in old:
 k=r['元不足ID'];links=[]
 if k in evidence:links.append({'track':evidence[k][0],'evidence':evidence[k][1]})
 if k in rep_by:links.append({'track':'representative','evidence':rep_by[k]['candidate_evidence'],'relationship':rep_by[k]['relationship'],'remaining':rep_by[k]['remaining_for_acceptance']})
 rows.append({'gap_id':k,'original_title':r['元題名'],'package':r['required_package'],'original_priority':r['優先'],'old_status_retained':r['採否・状態'],'current_evidence_links':links,'current_wave_closed':False,'current_wave_status':'design_evidence_added' if links else 'not_reaudited_in_this_wave','closure_condition_retained':r['closure']})
out={'total':len(rows),'evidence_linked_gap_ids':sum(bool(r['current_evidence_links']) for r in rows),'unchanged_or_not_reaudited':sum(not r['current_evidence_links'] for r in rows),'newly_closed':0,'product_tests':0,'AUTH':False,'per_package':dict(Counter(r['package'] for r in rows)),'rows':rows}
(P/'GAP-EVIDENCE-UPDATE.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print({k:v for k,v in out.items() if k!='rows'})
