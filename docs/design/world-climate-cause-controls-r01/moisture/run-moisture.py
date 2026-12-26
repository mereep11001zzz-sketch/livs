#!/usr/bin/env python3
"""Run exact fixed W109 climate solver with only one generic ocean_E multiplier,
or passive water source tracer (last evaporation source). No country-specific forcing.
Arguments: W109-source.py src out ocean matched-baseline L-patch scale [tag]
"""
import sys,pathlib,hashlib
script,src,out,ocean,baseline,patch,scale,*tag=sys.argv[1:]
p=pathlib.Path(script);raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='b599f961236ec95de4ed0cfd61d55ae1c3f3ed149d02475c3b2f09b4608996f2'
s=raw.decode();f=float(scale);assert 0<f<=1
def repl(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
if f!=1:
 repl("eo=1.25*O*np.clip(.65+.12*np.maximum(F['tsea'],0),.15,4.2)","eo="+repr(f)+"*(1.25*O*np.clip(.65+.12*np.maximum(F['tsea'],0),.15,4.2))")
if tag==['tag']:
 # Add passive marine tracer without changing physical fields or reservoir arithmetic.
 repl("results=[];checks=[]","results=[];checks=[];marine=np.zeros_like(L);marine_checks=[];marine_results=[]")
 repl("ini_at=float(vapor.sum());ini_ls=", "ini_marine=float(marine.sum());marine_precip=np.zeros_like(L);ini_at=float(vapor.sum());ini_ls=")
 repl("soil-=el;vapor+=eo+el","soil-=el;vapor+=eo+el;marine+=eo")
 repl("vapor=transfer(transfer(vapor,F['flows']),F['flows'])","vapor=transfer(transfer(vapor,F['flows']),F['flows']);marine=transfer(transfer(marine,F['flows']),F['flows'])")
 repl("if final_mode:vapor=transfer(transfer(transfer(vapor,F['polarmix']),F['polarmix']),F['polarmix'])","if final_mode:\n    vapor=transfer(transfer(transfer(vapor,F['polarmix']),F['polarmix']),F['polarmix']);marine=transfer(transfer(transfer(marine,F['polarmix']),F['polarmix']),F['polarmix'])")
 repl("precip=vapor*effective_loss;vapor-=precip","precip=vapor*effective_loss;vapor-=precip;pm=marine*effective_loss;marine-=pm;marine_precip+=pm")
 repl("  checks.append({'year':yr+1", "  dm=float(marine.sum())-ini_marine;err=sums['ocean_E']-float(marine_precip.sum())-dm;minmar=float(marine.min());minter=float((vapor-marine).min());assert abs(err)<1e-6 and minmar>=-1e-9 and minter>=-1e-9;marine_checks.append({'year':yr+1,'season':j,'marine_residual_mm_cell':err,'marine_precip_mm_cell':float(marine_precip.sum()),'marine_vapor_change_mm_cell':dm,'minimum_marine_vapor':minmar,'minimum_other_vapor':minter});\n  if yr==2:marine_results.append(marine_precip)\n  checks.append({'year':yr+1")
 repl("np.savez_compressed(outnpz,**arrays)","np.savez_compressed(outnpz,**arrays);np.savez_compressed(out/'marine-source-tag.npz',marine_precip=np.stack(marine_results));(out/'marine-tag-review.json').write_text(json.dumps(marine_checks,indent=2)+'\\n')")
elif tag:raise ValueError(tag)
sys.argv=[script,'W58',src,out,ocean,baseline,patch]
exec(compile(s,script,'exec'),{"__name__":"__main__","__file__":script})
