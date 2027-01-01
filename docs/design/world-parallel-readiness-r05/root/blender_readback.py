"""Open frozen saved .blend files directly and compare all 66 part bounds/IDs."""
import bpy,json,pathlib
P=pathlib.Path(__file__).resolve().parent
A=json.loads((P/'SCENE-INPUT.json').read_text());B=json.loads((P/'BLENDER-IMPORT.json').read_text());rows=[]
for r,expected in zip(A['variants'],B['rows']):
 assert r['variant_id']==expected['variant_id']
 bpy.ops.wm.open_mainfile(filepath=str(P/expected['blend']))
 objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'};assert len(objects)==r['part_count']==33
 origin=r['world_origin_XYZ_m'];out=[]
 for q in expected['parts']:
  o=objects[q['id']];pts=[]
  for v in o.data.vertices:
   p=o.matrix_world@v.co;pts.append([float(p.x)+origin[0],float(p.z)+origin[1],-float(p.y)+origin[2]])
  box=[min(x[i] for x in pts) for i in range(3)]+[max(x[i] for x in pts) for i in range(3)]
  assert box==q['world_box']
  src=next(z for z in r['parts'] if z['id']==q['id'])
  assert o.get('entity_id')==src['entity'] and o.get('part_id')==src['part_id']
  out.append(q['id'])
 rows.append({'variant':r['variant_id'],'exact_parts':len(out),'names':sorted(out)})
(P/'BLENDER-READBACK.json').write_text(json.dumps({'rows':rows,'exact_part_count':66,'scope':'actual frozen Blender readback; not LIVS engine or actual body','production_authorization':False},indent=2)+'\n')
print('saved blend readback 66 exact')
