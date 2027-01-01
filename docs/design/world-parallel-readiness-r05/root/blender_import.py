import bpy,math,sys,json,pathlib,hashlib,os
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parent;manifest=json.loads((P/'SCENE-INPUT.json').read_text());out=[];tests=[]
def ck(n,g,e):tests.append(dict(name=n,observed=g,expected=e,passed=g==e));assert g==e,n
def check_scene(row,step):
 objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];by={o.name:o for o in objects};e=0.;corners=[]
 ck(row['variant_id']+' '+step+' part count',len(objects),row['part_count'])
 origin=row['world_origin_XYZ_m']
 for a in row['parts']:
  o=by[a['id']]
  world=[]
  for v in o.data.vertices:
   p=o.matrix_world@v.co
   # GLTF Y-up maps to Blender Z-up x,-z,y, then recover source world via offset.
   world.append([float(p.x)+origin[0],float(p.z)+origin[1],-float(p.y)+origin[2]])
  mins=[min(x[i] for x in world) for i in range(3)];maxs=[max(x[i] for x in world) for i in range(3)]
  err=max(abs(x-y) for x,y in zip(mins+maxs,a['world_box']));e=max(err,e)
  ck(row['variant_id']+' '+step+' '+a['id'],err<1e-5,True)
  ck(row['variant_id']+' '+step+' extras '+a['id'],str(o.get('entity_id')),a['entity'])
  corners.append({'id':a['id'],'world_box':mins+maxs,'max_error_m':err})
 return e,corners
for row in manifest['variants']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(P/row['file']))
 e,c=check_scene(row,'import')
 # save a distinct candidate Blender asset; separate from production game importer.
 dest_dir=pathlib.Path(os.environ.get('LIVS_BLEND_DEST',str(P)));dest_dir.mkdir(parents=True,exist_ok=True)
 dest=dest_dir/(row['variant_id']+'.blend')
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dest))
 er,cr=check_scene(row,'reopen')
 ck(row['variant_id']+' same bounds after reopen',c,cr)
 out.append({'variant_id':row['variant_id'],'blend':dest.name,'import_max_error_m':e,'reopen_max_error_m':er,'parts':cr,'blender_version':bpy.app.version_string,'scope':'actual Blender glTF import/save/reopen of furniture envelope, not LIVS engine'})
(P/'BLENDER-IMPORT.json').write_text(json.dumps({'rows':out,'tests':tests,'passed':len(tests),'failed':0,'actual_livs_engine':False,'product_authorization':False},indent=2,ensure_ascii=False)+'\n')
print('Blender import/reopen',len(tests),'PASS')
