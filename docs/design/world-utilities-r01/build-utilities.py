import json,csv,collections
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
def read(p):return json.loads((D.parent/p).read_text())
def put(n,x):(D/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
H=list(csv.DictReader(open(D.parent/'world-cities-r01/urban-centers.tsv'),delimiter='\t'))
C=list(csv.DictReader(open(D.parent/'world-cities-r01/countries.tsv'),delimiter='\t'))
T={r['hub_id']:r for r in read('world-transport-r01/transport-terminals.json')}
R=read('world-transport-r01/road-corridors.json')
I={r['country_id']:r for r in read('world-international-r01/country-international-candidates.json')}
F={r['country_id']:r for r in read('world-fiscal-r01/country-fiscal-candidates.json')}
atlas=read('world-borders-r01/atlas-review.json')['id_grid_index']
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];hh,ww=a.shape
resource=np.load(D.parent/'world-resources-r01/resources-candidate.npz');n=np.load(D.parent/'world-minashiro-r01/nature-patch.npz')
y0,y1,x0,x1=n['crop'];sl=(slice(y0,y1),slice(x0,x1))
flags={k:resource[k].astype(bool) for k in ['water_limited','waterbody_near','drainage_near','coast_near','rainfed','forest_potential']}
for k,z in flags.items():z[sl]=n[k].astype(bool)
wind=np.load(D.parent/'world-climate-fronts-r01/balanced/climate-candidate.npz')
wind_context=np.sqrt(wind['wind_e']**2+wind['wind_n']**2).mean(axis=0)
# Classify connection options using geographic road candidate edges, not actual utility lines.
inside=collections.defaultdict(set);crosses=collections.defaultdict(set)
for r in R:
 if r['from_country']==r['to_country'] and len(r['crossed_territories'])==1:
  inside[r['from_hub']].add(r['to_hub']);inside[r['to_hub']].add(r['from_hub'])
 else:
  crosses[r['from_hub']].add(r['to_hub']);crosses[r['to_hub']].add(r['from_hub'])
def demand(pop,urban):
 # Illustrative nominal household/life-use envelope, not real water consumption, actual connection or engineering sizing.
 return dict(water_l_14d=pop*(120 if urban else 80)*14,electricity_Wh_14d=pop*(3500 if urban else 2000)*14,potential_simultaneous_connections_num=pop*(3 if urban else 2),potential_simultaneous_connections_den=10)
zones=[]
for r in H:
 hub=r['hub_id'];cid=r['country_id'];pop=int(r['catchment_urban_total']);p=divmod(int(r['cell_id']),ww)
 ci=atlas.index(cid);assert a[p]==ci
 # Local geography screen includes neighbors, but does not imply extraction rights or suitable intake.
 y,x=p
 rows=np.arange(max(0,y-4),min(hh,y+5));cols=np.arange(x-4,x+5)%ww
 reg=a[np.ix_(rows,cols)]==ci
 f={k:bool(np.any(z[np.ix_(rows,cols)]&reg)) for k,z in flags.items()}
 limited=float(np.mean(flags['water_limited'][np.ix_(rows,cols)][reg]))
 local_wind=float(wind_context[y//5,x//5])
 water='surface_and_storage_survey' if (f['drainage_near'] or f['waterbody_near']) and limited<.65 else 'coastal_alternative_survey' if f['coast_near'] else 'local_water_source_and_transfer_survey'
 # architecture based on pop and geography; not actual supply.
 architecture='regional_and_local' if pop>=400000 and len(inside[hub])>=1 else 'urban_hub_and_local' if len(inside[hub])>=1 or pop>=100000 else 'local_and_backup'
 energy=['solar_daylight_survey','grid_or_local_generation_survey']
 if local_wind>=4.5:energy.append('wind_survey')
 if f['drainage_near'] and not f['water_limited']:energy.append('hydro_context_survey')
 if T[hub]['selected_sea_terminal'] or len(inside[hub])>0:energy.append('fuel_logistics_survey')
 zones.append(dict(zone_id='U-'+hub,kind='urban_catchment',country_id=cid,hub_id=hub,name_ja=r['name_ja'],cell=int(r['cell_id']),coord=[float(r['longitude']),float(r['latitude'])],population=pop,service_architecture=architecture,water_source_direction=water,local_flags=f,water_limited_share=round(limited,4),coarse_seasonal_wind_context=round(local_wind,3),energy_options=energy,water_source_capacity_l=None,actual_power_capacity_Wh=None,actual_network_capacity=None,actual_connection_count=None,sewage_direction='sewer_and_local_treatment_survey' if pop>=100000 else 'local_or_shared_treatment_survey',telecom_direction='regional_backhaul_fiber_mobile_local_survey' if architecture!='local_and_backup' else 'local_access_and_backhaul_survey',same_country_corridor_neighbors=sorted(inside[hub]),cross_border_corridor_neighbors=sorted(crosses[hub]),**demand(pop,True),source_or_capacity_verified=False))
# Rural remainder kept as aggregate per country, NOT one facility or one actual supply network.
for r in C:
 cid=r['id'];ci=atlas.index(cid);mask=a==ci;pop=int(r['nonurban_population'])
 shares={k:round(float(np.mean(z[mask])),5) for k,z in flags.items()}
 water='distributed_sources_and_regional_backup_survey' if shares['water_limited']<.50 else 'local_storage_and_transfer_survey'
 zones.append(dict(zone_id='R-'+cid,kind='nonurban_aggregate',country_id=cid,hub_id=None,name_ja=r['country_ja']+' 地方集約',cell=None,coord=None,population=pop,service_architecture='local_and_backup',water_source_direction=water,national_land_context_shares=shares,energy_options=['local_generation_and_shared_grid_survey','fuel_or_storage_access_survey'],water_source_capacity_l=None,actual_power_capacity_Wh=None,actual_network_capacity=None,actual_connection_count=None,sewage_direction='distributed_sanitation_and_treatment_survey',telecom_direction='local_access_and_backhaul_survey',**demand(pop,False),source_or_capacity_verified=False))
# Allocate integer simultaneous-connection envelope via exact remainders of each population group.
for kind in ['urban_catchment','nonurban_aggregate']:
 group=[z for z in zones if z['kind']==kind]
 for z in group:z['simultaneous_connection_envelope']=z['potential_simultaneous_connections_num']//10
 total=sum(z['potential_simultaneous_connections_num'] for z in group)//10
 extras=total-sum(z['simultaneous_connection_envelope'] for z in group)
 for z in sorted(group,key=lambda z:(-(z['potential_simultaneous_connections_num']%10),z['zone_id']))[:extras]:z['simultaneous_connection_envelope']+=1
 del group
for z in zones:
 z['wastewater_potential_l_14d_if_full_water_delivered']=z['water_l_14d']*8//10
 z['fiscal_profile']=F[z['country_id']]['tax_profile']
 z['regulatory_permissions_verified']=False
 # Never infer actual service coverage from geography / density / budget / economic prior.
assert len(zones)==528 and len({z['zone_id'] for z in zones})==528
assert sum(z['population'] for z in zones)==500000000
assert sum(z['population'] for z in zones if z['kind']=='urban_catchment')==350000000
assert sum(z['water_l_14d'] for z in zones)==756000000000
assert sum(z['electricity_Wh_14d'] for z in zones)==21350000000000
assert sum(z['simultaneous_connection_envelope'] for z in zones)==135000000
# Identify route alignment review references only — not actual cable/pipe.
links=[]
for r in R:
 domestic=r['from_country']==r['to_country'] and len(r['crossed_territories'])==1
 links.append(dict(id='UTIL-'+r['id'],transport_reference=r['id'],from_zone='U-'+r['from_hub'],to_zone='U-'+r['to_hub'],length_km=r['length_km'],candidate_domains=['electricity','telecom']+(['water_transfer_survey'] if domestic else []),scope='domestic_screen' if domestic else 'cross_jurisdiction_review',country_sequence_unique=r['crossed_territories'],actual_utility_alignment_verified=False,source_connection_verified=False,capacity=None))
put('utility-zone-candidates.json',zones);put('utility-corridor-review.json',links)
columns=['zone_id','kind','country_id','hub_id','name_ja','population','service_architecture','water_source_direction','water_l_14d','electricity_Wh_14d','wastewater_potential_l_14d_if_full_water_delivered','simultaneous_connection_envelope','sewage_direction','telecom_direction','source_or_capacity_verified']
with (D/'utility-zone-candidates.tsv').open('w') as f:
 v=csv.DictWriter(f,fieldnames=columns,delimiter='\t',extrasaction='ignore');v.writeheader();v.writerows(zones)
totals={k:{'population':sum(z['population'] for z in zones if z['kind']==k),'water_l_14d':sum(z['water_l_14d'] for z in zones if z['kind']==k),'electricity_Wh_14d':sum(z['electricity_Wh_14d'] for z in zones if z['kind']==k),'simultaneous_connection_envelope':sum(z['simultaneous_connection_envelope'] for z in zones if z['kind']==k)} for k in ['urban_catchment','nonurban_aggregate']}
put('utility-review.json',{'zone_count':528,'urban_zones':356,'rural_aggregates':172,'country_count':172,'population':500000000,'demand_envelopes':totals,'architecture_counts':dict(collections.Counter(z['service_architecture'] for z in zones if z['kind']=='urban_catchment')),'urban_water_candidates':dict(collections.Counter(z['water_source_direction'] for z in zones if z['kind']=='urban_catchment')),'alignment_references':len(links),'domestic_reference_count':sum(x['scope']=='domestic_screen' for x in links),'cross_jurisdiction_count':sum(x['scope']=='cross_jurisdiction_review' for x in links),'actual_source_or_capacity_verified':0,'actual_utility_alignment_verified':0,'minashiro_zones':[z['zone_id'] for z in zones if z['country_id']=='N08'],'status':'fictional demand envelopes and siting review only; household rates are design assumptions not observed use, health guidance or supply sizing'})
