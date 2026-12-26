#!/usr/bin/env node
// WORLD101 Track C design-only reproducible assembly; dependency-free Node.
const fs=require('fs'),path=require('path'),crypto=require('crypto'),cp=require('child_process'),zlib=require('zlib');
const REF="72b30f8fbf833685b3a2dd630f00b53fa539b0ac";
const MAP={
  "atlas": "world-borders-r01/atlas-review.json",
  "island": "world-minashiro-r01/island-review.json",
  "pop": "world-population-r01/country-populations.tsv",
  "cities": "world-cities-r01/countries.tsv",
  "hubs": "world-cities-r01/urban-centers.tsv",
  "prototype": "world-nations-r01/nation-prototypes.tsv",
  "language": "world-nations-r01/language-families.tsv",
  "history": "world-history-r01/history-review.json",
  "calendar": "world-calendar-r01/calendar-review.json",
  "currency": "world-currencies-r01/country-currencies.tsv",
  "economy": "world-economy-r01/country-economic-candidates.json",
  "government": "world-governance-r01/country-governance-candidates.json",
  "services": "world-public-services-r01/country-service-candidates.json",
  "fiscal": "world-fiscal-r01/country-fiscal-candidates.json",
  "justice": "world-justice-r01/country-justice-candidates.json",
  "international": "world-international-r01/country-international-candidates.json",
  "international_orgs": "world-international-r01/organization-candidates.json",
  "food": "world-food-r01/country-food-candidates.json",
  "landuse": "world-land-use-r01/country-land-use-candidates.json",
  "landrights": "world-land-rights-r01/country-land-rights-candidates.json",
  "technology": "world-technology-r01/country-industry-candidates.json",
  "industry": "world-industry-r01/country-industry-review-candidates.json",
  "employment": "world-employment-r01/country-employment-envelopes.json",
  "zones": "world-employment-r01/zone-employment-envelopes.json",
  "age": "world-demography-r01/present-age-country-candidates.json",
  "households": "world-demography-r01/household-zone-candidates.json",
  "housing": "world-housing-r01/country-housing-comparison.json",
  "education": "world-education-r01/country-education-envelopes.json",
  "health": "world-health-r01/country-health-envelopes.json",
  "safety": "world-safety-network-r01/country-safety-surveys.json",
  "digital": "world-digital-r01/country-digital-surveys.json",
  "culture": "world-culture-r01/country-culture-surveys.json",
  "brands": "world-brands-r01/organization-candidates.json",
  "demand": "world-business-generation-r01/national-demand-envelopes.tsv",
  "utility": "world-utilities-r01/utility-zone-candidates.json",
  "commerce": "world-commerce-r01/commerce-input.json",
  "road": "world-transport-r01/road-corridors.json",
  "sea": "world-transport-r01/sea-corridors.json",
  "rail": "world-transport-r01/rail-corridor-candidates.json",
  "air": "world-transport-r01/air-link-candidates.json"
};
const SHAS={
  "atlas": "df24dd2259ce5fafea38cd0cf113e2a28cf21372",
  "island": "a15fc5511987150dbd5fec79b2832034911d8674",
  "pop": "64cd9cea88739176e26c9b4b47a687241296d266",
  "cities": "b09ea672dcc83f7cf078210c465e89ef348eb23f",
  "hubs": "a0a08faba08d68f23f350e474c7bded4ab30f9a2",
  "prototype": "cd4b7cd30ad41bab2950ac6bc1bf463e3f28f0a4",
  "language": "07a22fbbef9beb7b74db7aefa6bbd020b4b7030b",
  "history": "c484f611fcb07ae8a4f396f492245e113395023e",
  "calendar": "166a70090a88a9c493c1c8d6bf0c4a3a61137350",
  "currency": "9cac3f6f420b5c280e8ee62d417fd7396a5a0ea1",
  "economy": "155a16c01290c8899660e85cc09ac1caefac9706",
  "government": "37055b89116145879958454ed22c7cbdacd51d4c",
  "services": "1128926a311d444c4294eea433075f0b74c87506",
  "fiscal": "1223909b8d6364167dfc6f8f9e4b98fc6c878abe",
  "justice": "f00ce91967ee754b871d577ea25e131860538ffa",
  "international": "a2df6ad7332f5b4527e49bcae1af0a89ca44da6a",
  "international_orgs": "75d45913d700df9c7bc7c42cb50c8d9d4ee11a37",
  "food": "469ccb353a048d87e2f07562b65f11bb4dccaa29",
  "landuse": "2525ce91bae6e39c163c432f6aee40e39e897576",
  "landrights": "5e3da19bb46fb1e25709d6069b8b76c4dd74800b",
  "technology": "3badc941ff3fc4e357e0f9f712f558bc53f863f0",
  "industry": "d1377a130b1ec51583ac6cc974736e562fd3b2ab",
  "employment": "c5051524569dc08d0d5d631a46b2f2b4d2419ac7",
  "zones": "66b201d952125a657c51173394ddfdd8d369b8c5",
  "age": "1805293f73514462861f1ad0b7c6f2f3ec5d3ed3",
  "households": "8a9ac824427e3177c987a0f3c309f7d1284061fd",
  "housing": "06a62b5d66c37286ba897c446648d4707e5f9f65",
  "education": "3d3ffe9b556f19a17e8a366aab2a1ee91297978b",
  "health": "6176f36fe533727af0ab9545446eb751a6fba533",
  "safety": "97d0f796a367557238f1cfc55377fbd4fec4d65a",
  "digital": "eede152fc3dcbc162a64b9c400c1f4f443b04458",
  "culture": "bd0a905e59bcefcb95168c280ca5ce7ae5f7dd1f",
  "brands": "dc80c4897d5fdf9adfbd2595bd0b34861708b6d5",
  "demand": "66bdd6257c70684231072136d9c20725d76ba49e",
  "utility": "44928470862bc4dce641db1e838d21efad97dd18",
  "commerce": "87820188b8b68902214c1b7842210370cd537d7c",
  "road": "580dfac55fb9a58d6d49f68c8c2db534e306b940",
  "sea": "c4c29d93a319d6155c7d388d6f656c4122f036f9",
  "rail": "f6eb60be2c95cb69be4bc19b92fe62b6f96cdbc8",
  "air": "00c1f370cbbfacc04b7d648424bcaf4c25802174"
};
function assemble(raw, map, shas) {
 const REF="72b30f8fbf833685b3a2dd630f00b53fa539b0ac";
 const parseTsv=s=>{const [head,...ls]=s.trimEnd().split(/\r?\n/);const h=head.split("\t");return ls.filter(Boolean).map(l=>{const v=l.split("\t");if(v.length!==h.length)throw Error("tsv "+l);return Object.fromEntries(h.map((k,i)=>[k,v[i]]))})};
 const d={};for(const [k,v] of Object.entries(raw))d[k]=map[k].endsWith(".tsv")?parseTsv(v):JSON.parse(v);
 let tests={},fails=[];function check(k,v,msg){tests[k]=(tests[k]||0)+1;if(!v)fails.push([k,msg||""])}
 const id=x=>x.country_id??x.id;const keyed=(a,key=id)=>Object.fromEntries(a.map(x=>[key(x),x]));
 const ids=d.pop.map(x=>x.id), idset=new Set(ids);
 check("country_set",ids.length===172&&idset.size===172,"172 unique");check("country_set",ids.filter(x=>/^N\d{2}$/.test(x)).length===30,"30 prototypes");check("country_set",ids.filter(x=>/^P\d{3}$/.test(x)).length===142,"142 pending");
 const indexes={};const countryArrays={atlas:d.atlas.territories,cities:d.cities,pop:d.pop,currency:d.currency,economy:d.economy,government:d.government,services:d.services,fiscal:d.fiscal,justice:d.justice,international:d.international,food:d.food,landuse:d.landuse,landrights:d.landrights,technology:d.technology,industry:d.industry,employment:d.employment,age:d.age,housing:d.housing,education:d.education,health:d.health,safety:d.safety,digital:d.digital,culture:d.culture,demand:d.demand,commerce:d.commerce.countries};
 for(const [k,a] of Object.entries(countryArrays)){indexes[k]=keyed(a);check("all_country_join",a.length===172&&Object.keys(indexes[k]).length===172&&ids.every(i=>indexes[k][i]),k)}
 const proto=keyed(d.prototype), langById={};for(const f of d.language)for(const l of f.language_ids.split(",")){check("language_unique",!langById[l],l);langById[l]=f}
 const hist=new Set(d.history.regions.map(x=>x.region_id)), io=new Set(d.international_orgs.map(x=>x.id)), hubs=keyed(d.hubs,x=>x.hub_id), zones=keyed(d.zones,x=>x.zone_id), house=keyed(d.households,x=>x.zone_id), util=keyed(d.utility,x=>x.zone_id);
 check("hub_zone_sets",d.hubs.length===356&&Object.keys(hubs).length===356,"hubs");check("hub_zone_sets",d.zones.length===528&&Object.keys(zones).length===528,"zones");
 check("hub_zone_sets",d.households.length===528&&Object.keys(house).length===528&&d.zones.every(x=>house[x.zone_id]),"households");
 check("hub_zone_sets",d.utility.length===528&&Object.keys(util).length===528&&d.zones.every(x=>util[x.zone_id]),"utility");
 check("prototype_count",d.prototype.length===30&&d.prototype.every(x=>idset.has(x.id)),"prototypes");
 check("language_count",d.language.length===19&&Object.keys(langById).length===30,"families/languages");
 const orgIds=new Set(d.brands.map(x=>x.id)),brandIds=new Set(d.brands.map(x=>x.brand_id));check("brand_registry",orgIds.size===224&&brandIds.size===224&&d.brands.length===224,"224 orgs/brands");
 for(const b of d.brands)check("brand_country",idset.has(b.country_id)&&hubs[b.city_id]?.country_id===b.country_id&&!b.registered&&!b.actual_facility_verified,b.id);
 const edgeSets={road:d.road,sea:d.sea,rail:d.rail,air:d.air}, edgeAll=[];
 for(const [k,ed] of Object.entries(edgeSets)){const wanted={road:510,sea:163,rail:383,air:240}[k];check("edge_sets",ed.length===wanted&&new Set(ed.map(e=>e.id)).size===wanted,k);for(const e of ed){check("edge_endpoints",Boolean(hubs[e.from_hub]&&hubs[e.to_hub]),e.id);if(e.from_country)check("edge_country",hubs[e.from_hub]?.country_id===e.from_country&&hubs[e.to_hub]?.country_id===e.to_country,e.id);edgeAll.push(e.id)}}check("edge_uniqueness",new Set(edgeAll).size===edgeAll.length,"modes id unique");
 const sums={population:0,urban:0,rural:0,households:0,non_private_people:0,land_cells:0,organizations:0,brands:0,zones:0,urban_hubs:0,water_l:0,electricity_Wh:0,connection_envelope:0,clinic:0,emergency:0,grocery:0,diner:0,transit:0,repair:0,clothes:0,leisure:0,age_cohorts:0,education_seats:0,available_people:0,planned_slots:0,group_match_ceiling:0};
 const REF_STATUS="candidate_only_not_actual";
 function srcRef(s,key){return {source:s,source_key:key,semantic_status:REF_STATUS}}
 const rows=[];
 for(const i of ids){
  const o={};for(const [k,x] of Object.entries(indexes))o[k]=x[i];
  const p=+o.pop.population,u=+o.cities.urban_population,r=+o.cities.nonurban_population,z=d.zones.filter(x=>x.country_id===i),h=d.hubs.filter(x=>x.country_id===i);
  const name=o.cities.country_ja;
  check("baseline_identity",p===+o.cities.population&&u+r===p&&u===+o.demand.urban_population,i);
  for(const [k,v] of Object.entries(o)){if("population" in v)check("source_population",+v.population===p,i+":"+k);if("urban_population" in v)check("source_urban",+v.urban_population===u,i+":"+k);const nm=v.country_ja??v.name_ja??v.name; if(nm!==null&&nm!==undefined&&nm!==""&&k!=="culture"&&k!=="commerce"&&k!=="digital"&&k!=="safety"&&k!=="atlas")check("source_display_name",nm===name,i+":"+k)}
  check("source_population_nested",o.digital.result.pop===p&&o.culture.review.pop===p&&o.safety.review.population===p,i);
  check("zone_conservation",z.length===h.length+1&&z.filter(x=>x.kind==="rural").length===1&&z.filter(x=>x.kind==="urban").length===h.length&&z.reduce((a,b)=>a+b.population,0)===p&&z.filter(x=>x.kind==="urban").reduce((a,b)=>a+b.population,0)===u,i);
  check("hub_conservation",h.length===+o.cities.hub_count&&h.reduce((a,b)=>a+(+b.catchment_urban_total),0)===u&&h.some(x=>x.hub_id===o.cities.primary_hub)&&h.some(x=>x.hub_id===o.government.government_seat_id),i);
  for(const v of z){const hh=house[v.zone_id],ut=util[v.zone_id];check("zone_id_join",v.population===hh.population&&v.country_id===hh.country_id&&v.kind===hh.kind&&v.population===ut.population&&v.country_id===ut.country_id&&ut.kind===(v.kind==="urban"?"urban_catchment":"nonurban_aggregate"),v.zone_id); if(v.kind==="urban")check("zone_hub_join",hubs[v.hub_id]?.country_id===i&&+hubs[v.hub_id]?.catchment_urban_total===v.population,v.zone_id)}
  const hh=z.reduce((a,b)=>a+house[b.zone_id].household_count_candidate,0), np=z.reduce((a,b)=>a+house[b.zone_id].non_private_household_or_group_setting_persons,0);
  check("household_conservation",hh===o.housing.household_need&&np===o.housing.special_group_residents_separate&&z.reduce((a,b)=>a+house[b.zone_id].cohabitation_residents,0)+np===p,i);
  const age=o.age.source_four_cohorts, a101=o.age.age_counts_0_to_99_plus_100, aSum=a101.reduce((a,b)=>a+b,0);check("age_conservation",a101.length===101&&aSum===p&&Object.values(age).reduce((a,b)=>a+b,0)===p,i);
  for(const k of Object.keys(age))check("age_zone_conservation",z.reduce((a,b)=>a+b.age_cohorts[k],0)===age[k],i+":"+k);
  const g=o.government, se=o.services, fi=o.fiscal, ju=o.justice, it=o.international, cu=o.currency;
  check("political_ref_join",[se,fi,ju].every(v=>v.territorial_form_id===g.territorial_form_id&&v.constitutional_form_id===g.constitutional_form_id&&v.government_seat_id===g.government_seat_id)&&it.government_seat_id===g.government_seat_id,i);
  check("currency_ref_join",[o.economy,se,fi,ju,it].every(v=>v.currency_code===cu.code)&&o.economy.currency_id===cu.currency_id,i);
  check("policy_ref_join",["health_policy","education_policy","pension_policy","unemployment_policy"].every(k=>se[k]===fi[k])&&fi.tax_profile===ju.fiscal_profile&&fi.local_profile===ju.local_finance&&se.health_policy===o.health.health_policy_candidate&&se.education_policy===o.education.education_policy&&o.landrights.territorial_form_id===g.territorial_form_id&&o.landrights.profile_id===o.housing.tenure_profile&&ju.public_safety_profile===o.safety.public_safety_profile,i);
  const cell=i==="N08"?d.island.new_country_cells:o.atlas.cell_count;const area=+o.pop.land_km2;check("area_ref_join",Math.abs(area-(i==="N08"?cell*d.island.cell_area_km2:o.atlas.land_area_km2))<.001&&Math.abs(area-(+o.cities.land_km2))<.001&&Math.abs(area-o.landuse.territory_km2)<.001&&Math.abs(area-o.landrights.territory_km2)<.001,i);
  const prot=proto[i]??null;check("prototype_join",i.startsWith("N")?Boolean(prot&&prot.name_ja===name&&langById[prot.primary_language]&&d.language.some(x=>x.language_ids.split(",").includes(prot.primary_language))):prot===null,i);
  if(prot){check("prototype_history_valid",prot.history_context.split(",").every(x=>hist.has(x)),i);check("prototype_relation_preserved",["direct","context"].includes(prot.relation)&&JSON.stringify(prot)===JSON.stringify(o.culture.culture_prototype),i)}
  check("nearest_history_valid",hist.has(o.industry.historic_context_nearest)&&o.culture.nearest_history_survey===o.industry.historic_context_nearest,i);
  check("international_org_ref",Object.keys(it.global_interest_candidates).every(k=>io.has(k))&&io.has(it.geographic_forum)&&it.ratified_organization_ids.length===0,i);
  const orgs=d.brands.filter(b=>b.country_id===i);const oids=orgs.map(b=>b.id).sort(); const eqSet=(a,b)=>a.length===b.length&&a.slice().sort().every((v,j)=>v===b.slice().sort()[j]);check("brand_ref_join",eqSet(oids,o.industry.brand_candidate_ids)&&eqSet(oids,o.employment.brand_candidate_ids)&&eqSet(oids,o.digital.brand_ids)&&eqSet(oids,o.commerce.brand_ids),i);
  const dem=o.demand, fd=o.food, em=o.employment;check("food_demand_join",+dem.grocery===fd.grocery_meal_envelope_14d&&+dem.diner===fd.restaurant_meal_envelope_14d&&fd.food_meal_envelope_14d===+dem.grocery+(+dem.diner),i);
  check("health_demand_join",Math.abs(+dem.clinic-o.health.request_envelope.primary-o.health.request_envelope.specialist)<=1&&o.health.request_envelope.emergency===o.safety.review.medical_request_14d&&o.health.service_ceiling.emergency===o.safety.review.medical_service_ceiling_W95,i);
  check("commerce_demand_join",["grocery","diner","repair","clothes","leisure"].every(k=>+dem[k]===o.commerce.demand[k])&&+dem.leisure===o.culture.review.leisure_demand&&o.commerce.housing_candidate_households===hh,i);
  check("employment_zone_join",["available_people","planned_slots"].every(k=>z.reduce((a,b)=>a+b[k],0)===em[k])&&z.reduce((a,b)=>a+Object.values(b.local_group_match_ceiling).reduce((s,v)=>s+v,0),0)===em.group_match_ceiling,i);
  const utility={water_L_14d:z.reduce((a,b)=>a+util[b.zone_id].water_l_14d,0),electricity_Wh_14d:z.reduce((a,b)=>a+util[b.zone_id].electricity_Wh_14d,0),possible_simultaneous_connections:z.reduce((a,b)=>a+util[b.zone_id].simultaneous_connection_envelope,0)};
  check("digital_utility_join",utility.possible_simultaneous_connections===o.digital.result.connection_envelope,i);
  const modes={};for(const [mode,edges] of Object.entries(edgeSets)){const local=edges.filter(e=>hubs[e.from_hub]?.country_id===i||hubs[e.to_hub]?.country_id===i);modes[mode]={endpoint_refs:local.map(e=>e.id),domestic_endpoint_refs:local.filter(e=>hubs[e.from_hub]?.country_id===i&&hubs[e.to_hub]?.country_id===i).map(e=>e.id)}}
  const mainland=it.mainland_overlap_counts;let max=Math.max(...mainland);const mainlandBest=max>0?mainland.map((n,idx)=>n===max?"C"+(idx+1):null).filter(Boolean):[];
  const mainRef=prot?{region:prot.region,basis:"W69_prototype"}:mainlandBest.length===1?{region:mainlandBest[0],basis:"W84_largest_mainland_grid_overlap_candidate"}:null;
  const row={registry_version:"WORLD101-C-v1",record_kind:"country_design_candidate",country_id:i,revision:1,name:{display_ja:name,display_en:o.cities.country_en,prototype_status:prot?"W69_prototype_name":"W73_provisional_display_alias_not_final",formal_ja:null,formal_en:null,formal_adoption:false},
   geography:{atlas_grid_index:d.atlas.id_grid_index.indexOf(i),land_cells:cell,land_km2:area,mainland_overlap_counts_C1_C6:mainland,continental_survey:mainRef,geographic_forum:it.geographic_forum,forum_basis:it.geographic_basis,formal_border:false,full_natural_replay:false,local_patch:i==="N08"?"W71-effective-atlas":null},
   people:{population_candidate:p,urban_candidate:u,rural_candidate:r,age_cohorts_candidate:age,household_count_candidate:hh,non_private_group_setting_people_candidate:np,zone_ids:z.map(x=>x.zone_id),urban_hub_ids:h.map(x=>x.hub_id),actual_person_ids:null,actual_household_ids:null,actual_employed_people:null},
   history_culture:{prototype:prot?{history_context_ids:prot.history_context.split(","),relation:prot.relation,language_id:prot.primary_language,language_family_id:langById[prot.primary_language].id,standard_candidate:prot.local_standard,contact_language_ids:prot.contact_language_ids.split(","),political_direction:prot.political_direction,economic_direction:prot.economic_direction,cultural_direction:prot.cultural_direction}:null,nearest_history_survey:o.industry.historic_context_nearest,nearest_history_semantics:"geographic_or_survey_context_only_not_ancestry",formal_history_events:null,actual_cultural_groups:null,actual_language_distributions:null,leisure_demand_14d:+dem.leisure},
   institutions:{constitutional_form_candidate:g.constitutional_form_id,territorial_form_candidate:g.territorial_form_id,primary_economic_hub_candidate:o.cities.primary_hub,primary_city_display_ja:o.cities.primary_city_ja,government_seat_candidate:g.government_seat_id,government_seat_display_ja:g.government_seat_ja,capital_adopted:false,service_policy_candidate:{health:se.health_policy,education:se.education_policy,pension:se.pension_policy,unemployment:se.unemployment_policy},fiscal_candidate:{tax:fi.tax_profile,local:fi.local_profile},justice_candidate:{public_safety:ju.public_safety_profile,court:ju.court_profile},land_rights_candidate:o.landrights.profile_id,currency_candidate:{id:cu.currency_id,code:cu.code,name:cu.currency_name_ja,shared:cu.shared==="true"},international_interest_candidate:it.global_interest_candidates,regional_interest_candidate:it.regional_interest_candidate,ratified_organization_ids:[],actual_institution_ids:null},
   economy:{wage_80h_index:o.economy.wage_80h_index,common_basket_price_index:o.economy.common_basket_price_index,priority_tech_ids:o.technology.priority_tech_ids,industry_direction:o.industry.existing_industry_direction,sector_survey_ids:o.industry.sector_survey_ids,organization_ids:oids,brand_ids:orgs.map(x=>x.brand_id).sort(),jobs:{available_people_candidate:em.available_people,planned_slots_candidate:em.planned_slots,group_match_ceiling:em.group_match_ceiling},landuse_candidate_km2:o.landuse.areas_km2,food_candidate:{allocated_area_km2:fd.allocated_area_km2,actual_crop_yield:null,actual_import_supply:null},demand_14d:Object.fromEntries(["grocery","diner","transit","clinic","repair","clothes","leisure"].map(k=>[k,+dem[k]])),actual_market_exchange_rate:null,actual_company_ids:null},
   service_envelopes:{housing:{stock_units_candidate:o.housing.stock_units,usable_units_candidate:o.housing.usable_units,matched_ceiling:o.housing.size_and_affordability_ceiling,unmatched_households_at_ceiling:o.housing.unmatched_households_at_ceiling},utility,education:{course_seats_candidate:o.education.total_demand_seats,course_service_ceiling:o.education.total_service_ceiling},health:{W79_clinic_combined:+dem.clinic,W95_clinic_components:o.health.request_envelope.primary+o.health.request_envelope.specialist,clinic_rounding_delta_W79_minus_W95:+dem.clinic-o.health.request_envelope.primary-o.health.request_envelope.specialist,request_envelope:o.health.request_envelope,service_ceiling:o.health.service_ceiling,units:{primary:"clinic requests",specialist:"clinic requests",emergency:"calls",inpatient:"bed_day_equivalent",pharmacy:"fulfillment",care:"care_hours_equivalent"}},safety:{local_context_hubs:o.safety.review.hubs_with_domestic_other_hub,medical_request_14d:o.safety.review.medical_request_14d,medical_service_ceiling_W95:o.safety.review.medical_service_ceiling_W95,semantic:"same_W95_emergency_not_additional"},digital:{connection_envelope:o.digital.result.connection_envelope,semantic:"same_W86_utility_possible_connections_not_additional"},culture:{leisure_demand:+dem.leisure,semantic:"same_W79_W96_leisure_demand_not_additional"},actual_facility_ids:null,actual_capacities:null},
   transport:{modes,road_transit_refs:d.road.filter(e=>e.crossed_territories.includes(i)&&hubs[e.from_hub]?.country_id!==i&&hubs[e.to_hub]?.country_id!==i).map(e=>e.id),domestic_road_without_third_country_refs:d.road.filter(e=>e.from_country===i&&e.to_country===i&&e.crossed_territories.every(j=>j===i)).map(e=>e.id),actual_services:null},
   gate:{country_identity:"candidate_IDs_joined_not_sovereignty",content:"not_finalized",runtime:"not_generated",district_successor:"not_adopted",required_confirmations:["formal country name and local history","political/legal territorial adoption","accepted natural source replay","district and physical infrastructure review","actual people/households/organizations/ownership","integrated representative street gameplay and persistence"]},
   refs:{}};
  for(const k of Object.keys(countryArrays))row.refs[k]=srcRef(k,k==="atlas"?`territories[id=${i}]`:k==="commerce"?`countries[id=${i}]`:`${k==="cities"||k==="pop"||k==="technology"||k==="culture"||k==="digital"?"id":"country_id"}=${i}`);
  row.refs.prototype=prot?srcRef("prototype",`id=${i}`):{source:"prototype",source_key:`id=${i}`,semantic_status:"missing_prototype_not_in_source"};
  row.refs.language=prot?srcRef("language",`id=${langById[prot.primary_language].id}`):{source:"language",source_key:null,semantic_status:"unknown"};
  row.refs.history=srcRef("history",prot?`regions[region_id in ${prot.history_context}]`:`regions[region_id=${o.industry.historic_context_nearest}] nearest survey only`);
  row.refs.calendar=srcRef("calendar",d.calendar.candidate_calendar_id);
  for(const k of ["hubs","zones","households","utility","brands"])row.refs[k]=srcRef(k,`country_id=${i}`);
  row.refs.international_orgs=srcRef("international_orgs","candidate organization IDs from W84, no ratification");
  if(i==="N08")row.refs.island=srcRef("island","new_country_cells and candidate_hashes");
  for(const k of ["road","sea","rail","air"])row.refs[k]=srcRef(k,`endpoint hub country=${i}${k==="road"?"; transit refs separate":""}`);
  rows.push(row);
  sums.population+=p;sums.urban+=u;sums.rural+=r;sums.households+=hh;sums.non_private_people+=np;sums.land_cells+=cell;sums.organizations+=orgs.length;sums.brands+=orgs.length;sums.zones+=z.length;sums.urban_hubs+=h.length;sums.water_l+=utility.water_L_14d;sums.electricity_Wh+=utility.electricity_Wh_14d;sums.connection_envelope+=utility.possible_simultaneous_connections;sums.emergency+=o.health.request_envelope.emergency;sums.age_cohorts+=aSum;sums.education_seats+=o.education.total_demand_seats;sums.available_people+=em.available_people;sums.planned_slots+=em.planned_slots;sums.group_match_ceiling+=em.group_match_ceiling;for(const k of ["grocery","diner","transit","clinic","repair","clothes","leisure"])sums[k]+=+dem[k];
 }
 const expected={population:500000000,urban:350000000,rural:150000000,households:236058650,non_private_people:4250000,land_cells:1445810,organizations:224,brands:224,zones:528,urban_hubs:356,water_l:756000000000,electricity_Wh:21350000000000,connection_envelope:135000000,clinic:50000000,emergency:1000000,grocery:17750000000,diner:3250000000,transit:3950000000,repair:20000000,clothes:45500000,leisure:81000000,age_cohorts:500000000,education_seats:110674363,available_people:252250037,planned_slots:216500002,group_match_ceiling:210052327};
 for(const [k,val] of Object.entries(expected))check("world_total_preserve",sums[k]===val,`${k}:${sums[k]} should be ${val}`);
 for(const [mode,list] of Object.entries(edgeSets)){const all=new Set(rows.flatMap(r=>r.transport.modes[mode].endpoint_refs));check("transport_no_losses",all.size===list.length,mode)}
 check("world_currency_count",new Set(rows.map(r=>r.institutions.currency_candidate.id)).size===138,"138");
 check("no_actual_runtime_ids",rows.every(r=>r.people.actual_person_ids===null&&r.service_envelopes.actual_facility_ids===null&&r.institutions.capital_adopted===false&&r.name.formal_adoption===false),"all");
 const sources=Object.fromEntries(Object.entries(map).map(([k,p])=>[k,{commit:REF,path:"docs/design/"+p,blob_sha:shas[k],semantic_status:REF_STATUS}]));
 return {schema_version:"WORLD101-C-v1",source_commit:REF,sources,rows,validation:{checks_by_type:tests,checks_total:Object.values(tests).reduce((a,b)=>a+b,0),failures:fails,checks_passed:Object.values(tests).reduce((a,b)=>a+b,0)-fails.length,totals:sums,expected,domain_status:"candidate only; no actual facilities, paths or persons"}};
}
const [input,out,mode="tree"]=process.argv.slice(2);
if(!input||!out)throw Error("Usage: node build-country.js <fixed-source-dir or git checkout> <out-dir> [tree|git] ; tree expects docs/design/* or world-*/.");
const raw={};for(const [key,rel] of Object.entries(MAP)){let buf;if(mode==="git")buf=cp.execFileSync("git",["-C",input,"show",REF+":docs/design/"+rel],{maxBuffer:64*1024*1024});else{const p=path.join(input,"docs/design",rel);buf=fs.readFileSync(fs.existsSync(p)?p:path.join(input,rel));}const sha=crypto.createHash("sha1").update("blob "+buf.length+"\0").update(buf).digest("hex");if(sha!==SHAS[key])throw Error(key+" source blob mismatch "+sha+" != "+SHAS[key]);raw[key]=buf.toString("utf8");}
const ledger=assemble(raw,MAP,SHAS);fs.mkdirSync(out,{recursive:true});const write=(n,v)=>fs.writeFileSync(path.join(out,n),JSON.stringify(v,null,2)+"\n");
const bytes=Buffer.from(JSON.stringify({schema_version:ledger.schema_version,source_commit:ledger.source_commit,sources:ledger.sources,rows:ledger.rows})+"\n");
fs.writeFileSync(path.join(out,"country-ledger.json.gz"),zlib.gzipSync(bytes,{level:9}));
write("source-catalog.json",ledger.sources);write("validation.json",ledger.validation);write("sample-N08.json",ledger.rows.find(x=>x.country_id==="N08"));
const delta=ledger.rows.map(r=>({country_id:r.country_id,W79_clinic_combined:r.service_envelopes.health.W79_clinic_combined,W95_primary:r.service_envelopes.health.request_envelope.primary,W95_specialist:r.service_envelopes.health.request_envelope.specialist,diff:r.service_envelopes.health.clinic_rounding_delta_W79_minus_W95})).filter(r=>r.diff!==0);write("clinic-rounding-deltas.json",delta);
write("manifest.json",{schema_version:ledger.schema_version,source_commit:REF,source_file_count:Object.keys(raw).length,ledger_uncompressed_bytes:bytes.length,ledger_sha256:crypto.createHash("sha256").update(bytes).digest("hex"),ledger_gzip_sha256:crypto.createHash("sha256").update(fs.readFileSync(path.join(out,"country-ledger.json.gz"))).digest("hex"),records:ledger.rows.length,checks:ledger.validation.checks_total,failed:ledger.validation.failures.length});
console.log(JSON.stringify({rows:ledger.rows.length,checks:ledger.validation.checks_total,failures:ledger.validation.failures,bytes:bytes.length}));
if(ledger.validation.failures.length)process.exitCode=1;

