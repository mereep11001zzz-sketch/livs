import json,sys,pathlib
j=json.load(open(sys.argv[1]))
out={"scope":"Geometry diagnostic only: highest point ordering, not a new pass gate and not proof of comparable absolute heights or full environment. No coordinate moved.","groups":[]}
for g in j["groups"]:
 r=g.get("role_geometry",{})
 if g["n"]!=3 or not {"coastal","highland"}<=r.keys():continue
 k=next(k for k in r if k not in ("coastal","highland"))
 def top(field):
  v=[r[q][field] for q in ("highland","coastal",k)]
  return all(x is not None for x in v) and v[0]>max(v[1:])
 a=bool(g["all_distinct_and_valid"]);b=g["distinct_Earth_climate_series"]==3
 c=top("Earth_grid_height");d=top("D_height")
 out["groups"].append({"group":g["group"],"all_valid_distinct_model_cells":a,"all_distinct_Earth_climate_series":b,"Earth_grid_highland_highest":c,"D_highland_highest":d,"both_order_and_distinct":a and b and c and d,"role_geometry":r})
out["n"]=len(out["groups"])
for k in ("all_valid_distinct_model_cells","Earth_grid_highland_highest","D_highland_highest","both_order_and_distinct"):out[k]=sum(x[k] for x in out["groups"])
pathlib.Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
