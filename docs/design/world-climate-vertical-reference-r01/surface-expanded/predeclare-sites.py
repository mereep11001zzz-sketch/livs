#!/usr/bin/env python3
"""Pre-declared Earth motif comparisons. Coordinates are approximate sampling points, not station coordinates.
No LIVS anchor snapping. Written before actual POWER queries."""
import json,datetime,hashlib
from pathlib import Path
D=Path(__file__).parent
groups=[
 ('DHOFAR','OMN-DHOFAR','Dhofar coastal–mountain–interior distance/season comparison',[
  ('DH-MIRBAT','Mirbat coastal plain (near town), Dhofar','coastal',54.69,16.99),
  ('DH-QARA','Jabal Qara / Qairoon Hairiti upland vicinity, Dhofar','highland',54.08,17.24),
  ('DH-THUMRAIT','Thumrait town vicinity, Dhofar','interior',54.02,17.67)]),
 ('HAJAR','OMN','Northern Oman Hajar coast/highland/interior comparison, not exact linear transect',[
  ('HJ-SOHAR','Sohar coastal plain (town vicinity)','coastal',56.72,24.34),
  ('HJ-SHAMS','Jabal Shams highland vicinity','highland',57.26,23.24),
  ('HJ-NIZWA','Nizwa inland basin (town vicinity)','interior',57.53,22.93)]),
 ('UAE','ARE','Emirates coast/sandy interior/northern mountain comparison',[
  ('AE-FUJAIRAH','Fujairah Gulf of Oman coastal town vicinity','coastal',56.33,25.12),
  ('AE-JAIS','Jebel Jais upland vicinity, UAE/Oman mountain area','highland',56.14,25.94),
  ('AE-LIWA','Liwa / Mezairaa oasis-desert vicinity, Abu Dhabi emirate','interior',53.78,23.13)]),
 ('MED','C2-S','Southern Anatolia Mediterranean coastal and interior winter-rain comparison',[
  ('MED-ANTALYA','Antalya Mediterranean coastal town vicinity','coastal',30.70,36.90),
  ('MED-TAURUS','Geyik Dağı / Taurus upland vicinity','highland',32.27,36.80),
  ('MED-KONYA','Konya interior basin town vicinity','interior',32.49,37.87)]),
 ('LEVANT','PSX','Southern Levant coastal–hill–rift lowland winter-rain comparison, geographical only',[
  ('LV-GAZA','Gaza coastal plain vicinity','coastal',34.47,31.50),
  ('LV-HEBRON','Hebron upland vicinity','highland',35.10,31.53),
  ('LV-JERICHO','Jericho Jordan Rift lowland vicinity','interior',35.45,31.86)]),
 ('MONSOON-BAY','C1-S','Bay of Bengal coastal/river plain and Meghalaya upland summer monsoon comparison',[
  ('MB-CHATTOGRAM','Chattogram coastal plain vicinity, Bangladesh','coastal',91.83,22.35),
  ('MB-SHILLONG','Shillong Meghalaya upland vicinity, India','highland',91.89,25.57),
  ('MB-SYLHET','Sylhet inland river plain vicinity, Bangladesh','interior',91.87,24.89)]),
 ('MONSOON-GHATS','C1-S','Arabian Sea coast–Western Ghats–Deccan lee comparison',[
  ('MG-MUMBAI','Mumbai coastal vicinity, India','coastal',72.88,19.08),
  ('MG-MAHABALESHWAR','Mahabaleshwar Western Ghats upland vicinity, India','highland',73.65,17.92),
  ('MG-PUNE','Pune inland lee plateau vicinity, India','interior',73.86,18.52)]),
 ('CASCADES','C4-W','Pacific Northwest coastal–Cascade mountain–lee interior comparison',[
  ('CA-SEATTLE','Seattle Puget Sound coastal vicinity','coastal',-122.33,47.61),
  ('CA-SNOQUALMIE','Snoqualmie Pass Cascade upland vicinity','highland',-121.41,47.42),
  ('CA-YAKIMA','Yakima interior basin vicinity','interior',-120.51,46.60)]),
 ('ANDES','C5-S','Southern Chile–Andes–Argentine side comparison, not correction of C5-S anchor',[
  ('AN-VALDIVIA','Valdivia lowland near Pacific vicinity, Chile','coastal',-73.25,-39.81),
  ('AN-VILLARRICA','Villarrica volcanic mountain vicinity, Chile','highland',-71.94,-39.42),
  ('AN-BARILOCHE','Bariloche east-Andean lake upland vicinity, Argentina','interior',-71.31,-41.13)]),
 ('AUSTRALIA','C6-E','Northern Queensland humid coast–tableland–inland comparison',[
  ('AU-CAIRNS','Cairns tropical coastal vicinity','coastal',145.77,-16.92),
  ('AU-ATHERTON','Atherton Tablelands upland vicinity','highland',145.48,-17.27),
  ('AU-GEORGETOWN','Georgetown inland savanna vicinity','interior',143.53,-18.29)]),
 ('NAMIB','C3-S','Namib coast–central plateau–inland east comparison',[
  ('NA-SWAKOPMUND','Swakopmund Atlantic desert coast vicinity','coastal',14.53,-22.68),
  ('NA-WINDHOEK','Windhoek central plateau vicinity','highland',17.08,-22.56),
  ('NA-GOBABIS','Gobabis eastern inland vicinity','interior',18.97,-22.45)]),
 ('JAPAN','C1-I','Pacific coast–interior mountain–Japan Sea coast winter monsoon comparison',[
  ('JP-TOKYO','Tokyo Pacific-side lowland vicinity','coastal',139.69,35.69),
  ('JP-NIKKO','Nikko inland mountain vicinity','highland',139.60,36.75),
  ('JP-NIIGATA','Niigata Japan Sea-side coastal vicinity','opposite_coastal',139.04,37.92)])]
sites=[]
for grp,prior,relation,rr in groups:
 for id,label,role,lon,lat in rr:
  sites.append(dict(id=id,kind='expanded_Earth_geographic_motif',group=grp,relation=relation,role=role,compare_to_W113_existing=prior,label=label,earth_lon_lat=[lon,lat],livs_lon_lat=None,approximate_reference_coordinate=True,selection_status='predeclared_before_query; no target tuning; not official station coordinates; highland role expected not proven at API coarse resolution'))
assert len(sites)==36 and len({x['id'] for x in sites})==36 and len({tuple(x['earth_lon_lat']) for x in sites})==36
pre=D/'sites.json'
pre.write_text(json.dumps(sites,indent=2,ensure_ascii=False)+'\n')
prev=D/'predeclaration.json'
prev.write_text(json.dumps({'predeclared_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'site_count':len(sites),'groups':len(groups),'sites_sha256':hashlib.sha256(pre.read_bytes()).hexdigest(),'status':'frozen before API queries. Approximate city / terrain motif sampling coordinates not certified station identifiers. No prior W113 anchor replacement, no snapping. There may be duplicate/clashing coarse NASA pixels; verify and flag, never silently redetermine.'},indent=2)+'\n')
