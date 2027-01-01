from pathlib import Path
import json
P=Path(__file__).resolve().parent;d=json.loads((P/'FIXTURE-REGISTRY-INPUT.json').read_text())
for r in d['variants']:
 o=r['world_origin_mm'];x,z,u,v=r['room_local_xz_bounds_mm']
 lines=['LIVS_STATIC_FIXTURE_V1','LAYOUT '+r['layout']+' ORIGIN '+' '.join(map(str,o)),
        'ROOM '+' '.join(map(str,[x+o[0],z+o[2],u+o[0],v+o[2]])),'ASSET '+r['glb_sha256']]
 for a in r['parts']:
  kind='DIAGNOSTIC' if 'footrest-envelope:diagnostic' in a['id'] else 'SOLID'
  lines.append('PART '+a['id']+' '+' '.join(map(str,a['conservative_box_mm']))+' '+kind)
 (P/(r['layout']+'-fixture.tsv')).write_text('\n'.join(lines)+'\n')
 print(r['layout'],len(r['parts']),'parts',len(lines),'lines')
