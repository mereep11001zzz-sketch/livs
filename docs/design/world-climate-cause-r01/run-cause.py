#!/usr/bin/env python3
"""Independent cause-specific sensitivity tests on the pinned WORLD55 model.
Run from this directory: python run-cause.py temperature|precip|snow|comma-separated.
"""
import sys,json
from pathlib import Path
P=Path(__file__).resolve().parent;D=P.parent
mode=sys.argv[1];flags=set(mode.split(','));assert flags<=set(['temperature','precip','snow','snowmix','precipmix']) and flags
folder=P/mode.replace(',','-');folder.mkdir(exist_ok=True)
base=(D/'world-climate-calibration-r01/calibrate-climate.py').read_text()
src=base.split("# Review visual:")[0]
def sub(old,new):
    global src
    assert src.count(old)==1,old
    src=src.replace(old,new)
# Reference WORLD55, not the earlier ocean-coupled input. Keep same targets/region sample definitions.
sub("P=Path(__file__).resolve().parent;D=P.parent;R=1250.","P=Path(__file__).resolve().parent;D=P.parent.parent;R=1250.")
sub("b=np.load(O/'climate-candidate.npz');oc=np.load(O/'ocean-current-candidate.npz')","b=np.load(D/'world-climate-calibration-r01/climate-candidate.npz');oc=np.load(O/'ocean-current-candidate.npz')")
sub("assert \"# Draw four seasonal panels\" in s","assert \"# Draw four seasonal panels\" in s\ns=s.replace('P=Path(__file__).resolve().parent;D=P.parent;R=1250.','P=Path(__file__).resolve().parent;D=P.parent.parent;R=1250.')\nassert 'D=P.parent.parent' in s")
# Insert controlled modifications after existing WORLD55 replacements and before execute.
needle="ns={'__file__':str(P/'climate-calibrated.py')"
assert src.count(needle)==1
inject=""
if 'temperature' in flags:
    # Nonlocal midlatitude thermal transport proxy, distinct from local ocean-current correction.
    # Taper at equator and pole; winter continental exchange with maritime reservoir.
    inject+=r'''
replace("    tland += land_adjustment[j]","    tland += land_adjustment[j]\n    # Midlatitude heat convergence sensitivity; no direct region setpoint.\n    tland += 5.8*g(np.abs(Y),52,24)*(1-np.exp(-np.abs(Y)/15))\n    tland += .20*np.exp(-d/180)*np.maximum(tsea-tland,0)*(np.abs(Y)>30)")
'''
if 'precip' in flags:
    inject+=r'''
replace("    oro=np.clip(uplift/18000,0,.13)","    mid=np.clip((np.abs(Y)-30)/9,0,1)*np.exp(-.5*((np.abs(Y)-48)/16)**2)\n    oro=np.clip(uplift/18000,0,.13)*(1-.48*mid)")
# Existing ocean-to-land seasonal monsoon forcing is retained but tested at modestly stronger amplitude.
replace("    v+=8.5*monsoon;u+=3.3*monsoon","    v+=10.2*monsoon;u+=3.9*monsoon")
replace("    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il))","    midtransport=flows*mid\n    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il,midtransport=midtransport))")
replace("vapor=transfer(transfer(vapor,F['flows']),F['flows'])","vapor=transfer(transfer(vapor,F['flows']),F['flows'])\n            vapor=transfer(transfer(vapor,F['midtransport']),F['midtransport'])")
'''
if 'snow' in flags:
    # Poleward upper transport proxy. Flux fractions at source, conservation enforced.
    # Allow only polar air (return flow not modeled); no arbitrary snowfall added.
    if 'precip' in flags:
        marker="    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il,midtransport=midtransport))"
        suffix=",midtransport=midtransport"
    else:
        marker="    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il))"
        suffix=""
    new="    polar=np.clip((np.abs(Y)-49)/10,0,1)*.72\n    polarflow=np.stack([np.zeros_like(L),np.zeros_like(L),polar*(Y>0),polar*(Y<0)])\n    polarflow[2,0]=0;polarflow[3,-1]=0\n    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il"+suffix+",polarflow=polarflow))"
    inject+=f"\nreplace({marker!r},{new!r})\n"
    marker2="vapor=transfer(transfer(vapor,F['midtransport']),F['midtransport'])" if 'precip' in flags else "vapor=transfer(transfer(vapor,F['flows']),F['flows'])"
    new2=marker2+chr(10)+"            vapor=transfer(transfer(vapor,F['polarflow']),F['polarflow'])"
    inject+=f"\nreplace({marker2!r},{new2!r})\n"

if 'snowmix' in flags:
    assert 'snow' not in flags
    if 'precip' in flags:
        marker="    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il,midtransport=midtransport))"
        suffix=",midtransport=midtransport"
    else:
        marker="    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il))"
        suffix=""
    new="    # Symmetric meridional high-latitude moisture exchange; uniform tracer has zero flux divergence.\n    edge=.46*np.clip((np.abs((Y[:-1]+Y[1:])/2)-49)/10,0,1)\n    pf=np.zeros_like(flows);pf[2,1:]=edge;pf[3,:-1]=edge\n    assert pf.sum(axis=0).max()<=.92+1e-12\n    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il"+suffix+",polarmix=pf))"
    inject+=f"\nreplace({marker!r},{new!r})\n"
    marker2="vapor=transfer(transfer(vapor,F['midtransport']),F['midtransport'])" if 'precip' in flags else "vapor=transfer(transfer(vapor,F['flows']),F['flows'])"
    new2=marker2+chr(10)+"            vapor=transfer(transfer(transfer(vapor,F['polarmix']),F['polarmix']),F['polarmix'])"
    inject+=f"\nreplace({marker2!r},{new2!r})\n"


if 'precipmix' in flags:
    assert 'precip' not in flags and 'snowmix' not in flags and 'snow' not in flags
    marker="    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il))"
    new="    mid=.20*np.clip((np.abs(Y)-30)/6,0,1)*np.clip((68-np.abs(Y))/8,0,1)\n    midflow=np.stack([mid,mid,np.zeros_like(L),np.zeros_like(L)])\n    edge=np.minimum(mid[:-1],mid[1:]);midflow[2,1:]=edge;midflow[3,:-1]=edge\n    assert midflow.sum(axis=0).max()<=.8+1e-12\n    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il,midmix=midflow))"
    inject+=f"\nreplace({marker!r},{new!r})\n"
    marker2="vapor=transfer(transfer(vapor,F['flows']),F['flows'])"
    new2=marker2+chr(10)+"            vapor=transfer(transfer(transfer(transfer(vapor,F['midmix']),F['midmix']),F['midmix']),F['midmix'])"
    inject+=f"\nreplace({marker2!r},{new2!r})\n"

src=src.replace(needle,inject+"\n"+needle)
# Temperature test is expected to differ; other two causes retain exact thermal fields.
if 'temperature' in flags:
    sub("assert np.allclose(candidate['temperature'],b['temperature'])","assert not np.allclose(candidate['temperature'],b['temperature'])")
    sub("'same_thermal_inputs':True","'same_thermal_inputs':False")
# Avoid writing any image or baseline file for each trial; numeric arrays and audit in distinct trial directory only.
ns={'__file__':str(folder/'trial.py'),'__name__':'__main__'}
exec(compile(src,'isolated-WORLD56-trial-'+mode,'exec'),ns)
r=json.loads((folder/'calibration-review.json').read_text())
before={x['id']:x for x in r['baseline']};after={x['id']:x for x in r['candidate']}
r['flags']=sorted(flags);r['newly_passing']=[k for k in before if not before[k]['pass'] and after[k]['pass']]
r['regressed']=[k for k in before if before[k]['pass'] and not after[k]['pass']]
r['contrast_regressed']=[b['name'] for b,a in zip(r['baseline_contrasts'],r['candidate_contrasts']) if b['pass'] and not a['pass']]
(folder/'calibration-review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'mode':mode,'before':r['count_baseline'],'after':r['count_candidate'],'new':r['newly_passing'],'regressed':r['regressed'],'contrast':r['contrast_pass_candidate']},ensure_ascii=False))

