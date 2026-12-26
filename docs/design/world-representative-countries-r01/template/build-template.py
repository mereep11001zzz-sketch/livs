"""Read-only source ledger -> structured WORLD102 country detail seeds. Not runtime generation."""
from pathlib import Path
import gzip,json,csv
from collections import Counter
ledger_path=Path('/tmp/livs-w101-country/country-ledger.json.gz')
ledger=json.load(gzip.open(ledger_path))
ids="N08 N06 N12 N15 N18 N21 N25 N28".split()
sections={
"identity":[("prototype_name","name.display_ja","prototype"),("prototype_english","name.display_en","prototype"),("government_seat","institutions.government_seat_candidate","cities"),("economic_center","institutions.primary_economic_hub_candidate","cities")],
"geography":[("land_area_km2_candidate","geography.land_km2","atlas"),("continent_source","geography.continental_survey.region","prototype"),("land_use_km2_candidate","economy.landuse_candidate_km2","landuse")],
"history":[("history_context","history_culture.prototype.history_context_ids","prototype"),("nearest_history_survey","history_culture.nearest_history_survey","history"),("history_semantics","history_culture.nearest_history_semantics","history")],
"culture":[("language_id","history_culture.prototype.language_id","prototype"),("family_id","history_culture.prototype.language_family_id","prototype"),("language_standard_candidate","history_culture.prototype.standard_candidate","prototype"),("contact_languages","history_culture.prototype.contact_language_ids","prototype"),("cultural_direction","history_culture.prototype.cultural_direction","prototype")],
"institutions":[("constitutional_form_candidate","institutions.constitutional_form_candidate","government"),("territorial_form_candidate","institutions.territorial_form_candidate","government"),("service_policy_candidate","institutions.service_policy_candidate","services"),("fiscal_candidate","institutions.fiscal_candidate","fiscal"),("justice_candidate","institutions.justice_candidate","justice"),("land_rights_candidate","institutions.land_rights_candidate","landrights")],
"economy_brands":[("industry_direction","economy.industry_direction","prototype"),("organization_ids_candidate","economy.organization_ids","organizations"),("brand_ids_candidate","economy.brand_ids","organizations"),("currency_candidate","institutions.currency_candidate","currency"),("wage_80h_index","economy.wage_80h_index","economy"),("common_basket_price_index","economy.common_basket_price_index","economy")],
"settlements":[("population_candidate","people.population_candidate","pop"),("urban_candidate","people.urban_candidate","pop"),("rural_candidate","people.rural_candidate","pop"),("zone_ids","people.zone_ids","zones"),("urban_hub_ids","people.urban_hub_ids","hubs")],
"networks_services":[("transport_mode_endpoint_refs","transport.modes","transport"),("housing_envelope","service_envelopes.housing","housing"),("utility_envelope","service_envelopes.utility","utility"),("education_envelope","service_envelopes.education","education"),("health_envelope","service_envelopes.health","health")],
"daily_life":[("demand_14d","economy.demand_14d","commerce"),("leisure_demand_14d","history_culture.leisure_demand_14d","culture")],
"cross_border":[("international_interest_candidate","institutions.international_interest_candidate","international"),("regional_interest_candidate","institutions.regional_interest_candidate","international"),("road_transit_refs","transport.road_transit_refs","transport")]}
requirements={
"identity":["formal_names","flag_and_emblem","nationality_and_regional_identity"],
"geography":["natural_source_replay","geography_resources_hazards","boundary_approval"],
"history":["timeline_and_dates","causal_links_to_other_countries"],
"culture":["language_variation_and_distribution","beliefs_customs_daily_culture","regional_variants"],
"institutions":["government_legal_scope","public_service_and_revenue_rules","justice_and_land_rights"],
"economy_brands":["brand_identity_and_products","production_and_trade_chain","currency_and_household_cost"],
"settlements":["capital_and_city_details","rural_land_and_housing","population_consistency"],
"networks_services":["physical_network_and_facility_design","resource_capacity_and_schedule"],
"daily_life":["urban_life_scenario","rural_life_scenario","daily_activity_constraints"],
"cross_border":["reciprocal_history_trade_travel","ratification_and_border_access","regional_handoff"]}
# All claim sources refer to actual row field and catalog entry, not an invented source key.
def fetch(row,path):
    value=row
    for k in path.split('.'):value=value[k]
    return value
def src_ref(row,preferred,path):
    refs=row['refs']
    if preferred in refs:
        return {"catalog_key":refs[preferred]["source"],"raw_key":refs[preferred]["source_key"],"ledger_field":path}
    # Ledger itself is always valid as direct source; no guess at missing catalog record.
    return {"catalog_key":"WORLD101-C-v1","raw_key":row["country_id"],"ledger_field":path}
def claim(row,f,path,key):
    v=fetch(row,path)
    return {"field":f,"value":v,"status":"unknown" if v is None else "source_candidate","sources":[src_ref(row,key,path)],"rationale":"W101-C台帳に保存された候補値。実績・正式採用ではない。"}
reference_categories="country city geography building_facility_use culture_language institution_education_health mobility_network workplace_industry brands_organization_product_store lifestyle".split()
def seed(row):
    continent=row['geography']['continental_survey']['region']
    ss={}
    unknown=[]
    for section,items in sections.items():
        ss[section]={"status":"draft","claims":[claim(row,*item) for item in items],"required_checks":requirements[section]}
        unknown += [{"field":section+"."+x,"reason":"元台帳の原型・集計だけでは具体設計の証拠不足。","dependency":"国別詳細・関連原本と横断照合"} for x in requirements[section]]
    return {"schema_version":"0.1.0","country_id":row["country_id"],"source_commit":ledger["source_commit"],"source_revision":row["revision"],"continent_id":continent[:2],"continent_source":continent,"formal_adoption":False,"record_kind":"country_detail_design_candidate","sections":ss,"reference_coverage": [{"category": category, "entries": [], "status":"unknown", "required_check":"原本にあるモチーフと新規提案を区別。各具体物に参照か完全独自の明記を行う。"} for category in reference_categories],"unknowns":unknown,"gate":{"C0":"pending_validation","C1":"pending","C2":"pending","C3":"not_adopted","C4":"not_generated","C5":"not_tested"}}
rows={r["country_id"]:r for r in ledger["rows"]}
with Path("W69-reference-rows.tsv").open() as f: motifs={r["id"]:r for r in csv.DictReader(f,delimiter="\t")}
out=[seed(rows[i]) for i in ids]
for row in out:
    country=motifs[row["country_id"]]
    row["reference_coverage"][0]["entries"]=[{"target_content_key":row["country_id"],"origin":"existing_W69_motif","referent_name":country["motif"],"reference_url":"https://github.com/mereep11001zzz-sketch/livs/blob/"+ledger["source_commit"]+"/docs/design/world-nations-r01/nation-prototypes.tsv","sources":[{"catalog_key":"prototype","raw_key":"id="+row["country_id"],"ledger_field":"W69.motif"}],"borrowed_attributes":[],"fictional_transformation":None,"status":"source_candidate"}]
    row["reference_coverage"][0]["status"]="draft"
    for section in row["sections"].values():
        assert section["claims"]
    row["gate"]["C0"]="source_linked"
Path("country-detail-seeds.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
with Path("country-expansion-index.csv").open("w",encoding="utf8",newline="") as f:
    w=csv.writer(f)
    w.writerow(["country_id","continent_source","name_candidate","source_revision","expansion_group","design_status","formal_adoption","runtime_status"])
    for r in ledger["rows"]:
        group="representative8" if r["country_id"] in ids else "other_named" if r["country_id"].startswith("N") else "unresolved_P"
        w.writerow([r["country_id"],(r["geography"]["continental_survey"] or {}).get("region"),r["name"]["display_ja"],r["revision"],group,"source_linked_seed" if group=="representative8" else "pending_detail",False,"not_generated"])
print("seed rows:",len(out),"expansion groups:",Counter("representative8" if r["country_id"] in ids else "other_named" if r["country_id"].startswith("N") else "unresolved_P" for r in ledger["rows"]))
