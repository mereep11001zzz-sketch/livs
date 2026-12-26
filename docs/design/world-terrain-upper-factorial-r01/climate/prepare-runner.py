from pathlib import Path
p=Path('/tmp/livs-w112-climate/build-layered-climate.py')
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(s.count(a),a);s=s.replace(a,b)
replace("wind_mode='old';layer_mode=os.getenv('W112_LAYER_MODE','G');assert layer_mode in ['G','GL']", "wind_mode='old';layer_mode='G';treatment=os.environ['W115_TREATMENT'];assert treatment in ['E','H','EH']")
replace("wind_mode=wind_mode,layer_mode=layer_mode)", "wind_mode=wind_mode,layer_mode=layer_mode,treatment=treatment)")
replace("local_builder=None", """local_builder=None
upper_builder=None;upper_meta=[]
if treatment in ['H','EH']:
 upper_path=Path(os.environ['W115_UPPER_MODULE']);source_hashes['W115_upper_module']=sha(upper_path)
 spec=importlib.util.spec_from_file_location('w115_upper',upper_path);upper_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(upper_module);upper_builder=upper_module.build_upper""")
replace(" upperflows=np.stack([np.maximum(u_upper,0)/ew", """ if upper_builder is not None:
  q=upper_builder(j,X,Y,L,h,tland,tsea,T,u,v,u_upper,v_upper)
  u_upper=np.asarray(q['u_upper'],dtype=float);v_upper=np.asarray(q['v_upper'],dtype=float)
  assert u_upper.shape==L.shape==v_upper.shape and np.isfinite(u_upper).all() and np.isfinite(v_upper).all()
  upper_meta.append(q.get('diagnostic',{}))
 upperflows=np.stack([np.maximum(u_upper,0)/ew""")
replace("if layer_mode=='G':assert all(same_D.values()),same_D\nelse:\n assert same_D['sea_temperature']\n assert np.all(stack('tland')<=legacy['land_temperature']+1e-12)", """if treatment=='H':assert all(same_D.values()),same_D
else:assert same_D['sea_temperature'],same_D
(out/'upper-module-review.json').write_text(json.dumps({'case':treatment,'diagnostics':upper_meta,'geometry_changed':treatment!='H','wind_changed':upper_builder is not None,'moisture_capacity_rule':'unchanged G; observed pressure-specific ratio is not the column-moisture proxy'},default=lambda x: x.item() if isinstance(x,np.generic) else str(x),indent=2)+'\\n')""")
replace("print('fields ready',layer_mode,sha(pinned_fields),flush=True)","print('fields ready',treatment,sha(pinned_fields),flush=True)")
replace("D terrain and W109 L ocean fixed; no real atmospheric circulation claim or game-day conversion","W115 factorial E/H/EH terrain and upper circulation; same W109 L ocean and conservative G transport; no final atmospheric claim or game-day conversion")
Path('/tmp/livs-w115-climate/build-climate.py').write_text(s)
