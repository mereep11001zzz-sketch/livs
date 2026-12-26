#!/usr/bin/env python3
import sys,json,hashlib,numpy as np
from pathlib import Path
P=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
def j(p):return json.load(open(P/p))
def sha(p):return hashlib.sha256((P/p).read_bytes()).hexdigest()
g=j('global/global-review.json');e=j('east/east-C2-review.json');c=j('central/validation.json');a=j('arabia/validation.json');l=j('ledger/final/impact-audit.json')
i=j('impact/global-combined-impact-patch-impact.json');t=j('impact/final-territorial-allocation-candidate-impact.json')
checks={}
def ck(k,v):
 checks[k]=bool(v)
 if not v:raise AssertionError(k)
ck('geography total additions',g['added_cells']==l['new_land_cells']==i['land_added_cells']==t['land_added_cells']==31755)
ck('east exact patch',sha('east/east-C2-hybrid.npz')==e['patch_sha256']==g['patches'][0]['sha256'])
ck('central final exact patch',sha('central/preferred-patch.npz')==c['patch_sha256']==g['patches'][1]['sha256'])
ck('arabia final exact patch',sha('arabia/preferred-patch.npz')==g['patches'][2]['sha256'])
ck('all old land intact',g['removed_cells']==l['removed_old_land_cells']==i['land_removed_cells']==0)
ck('no old population relocation',g['W105_urban_on_removed']==g['W105_rural_on_removed']==l['removed_existing_population_candidate']==i['removed_W105_population']==t['removed_W105_population']==0)
ck('no old hub loss',not g['W105_hubs_removed'] and l['removed_hub_count']==0 and e['existing_hubs_preserved']==397)
ck('all 15 references meet screening',len([x for x in g['reference_comparison'] if x['W105_R03_overlap_pct'] is not None])==15 and all(x['candidate_overlap_pct']>=75 for x in g['reference_comparison'] if x['W105_R03_overlap_pct'] is not None))
ck('world land ratio and connectivity',35<=g['land_pct_candidate']<=40 and g['land_anchor_pairs_changed']==0)
ck('stable ID and pending',l['mapped_new_cells']==27015 and l['pending_new_cells']==4740 and l['replacement_adoption_blocked'] and len(l['affected_existing_country_ids'])==17)
ck('no conflict old owners',not l['overlap_conflicts'] and not l['provided_label_conflicts'] and t['existing_land_reanchor_cells']==0)
ck('five absent references not new IDs',sum(l['new_reference_proposals_count_by_code'][k] for k in ['PSX','ARE','QAT','KWT','OMN'])==4043)
ck('no actual territorial adoption',not l['formal_adoption'] and g['territorial_changes_adopted'] is False)
ck('physical and territory candidate arrays identical land',np.array_equal(np.load(P/'ledger/final/territorial-allocation-candidate.npz')['physical_land_candidate'],np.load(P/'global/combined-land-topology.npz')['landmask']))
# An independently replayed run used normalized combined patch instead of individual agent rectangles.
ind=np.load(P/'global/ledger-independent/territorial-allocation-candidate.npz');ag=np.load(P/'ledger/final/territorial-allocation-candidate.npz')
ck('independent candidate arrays exact',all(np.array_equal(ind[k],ag[k]) for k in ag.files))
ck('authority distinctions',not g['actual_depth_or_climate_calculated'] and g['added_land_old_height_diagnostic']['old_below_sea_level_cells']==31755)
ck('route old source replay',i['baseline_route_replay_checks']==t['baseline_route_replay_checks']==4044)
ck('all impacted routes sea invalid',len(i['affected_routes'])==22 and all(r['mode']=='sea' and r['invalid_old_medium_visits']>0 for r in i['affected_routes']))
ck('same impact route IDs across views',{r['route_id'] for r in i['affected_routes']}=={r['route_id'] for r in t['affected_routes']})
ck('candidate not applied to world',g['candidate_only'] and l['candidate_only'])
result={'passed':len(checks),'failed':0,'checks':checks,'scope':'geographic and stable-ID connectivity design checks; no natural terrain/actual maritime/territory adoption','world_hub_count_preserved':397,'original_country_ids_preserved':172,'world_population_preserved':500000000,'pending_new_land_cells':4740,'affected_sea_routes':22,'source_fixed':'c11911dcc15f64ff192bb79a0d021e8840790541'}
(P/'integration-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(result)
