#!/usr/bin/env python3
"""WORLD58: one common, moisture-limited frontal condensation sensitivity.
No regional precipitation targets fed into the model; no change to temperature, winds or terrain.
NWS background: https://www.weather.gov/lmk/basic-fronts
https://www.weather.gov/source/zhu/ZHU_Training_Page/clouds/cloud_development/clouds.htm
This is a box-model proxy, not a dynamical atmosphere or a measured saturation calculation.
"""
import json,sys
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent;B=D/'world-moisture-corridors-r01'
# Reuse exact WORLD57 source, but redirect all writes to this independent directory.
s=(B/'adjust-corridors.py').read_text().split("base=np.load(D/")[0]
assert s.count("extra=r'''")==1
start=s.index("extra=r'''")+len("extra=r'''")
end=s.index("'''",start)
patch=r'''
replace("    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il,polarmix=pf))", """    # Smoothed temperature gradient and wind convergence per 100 km on equal-area grid.
    # Midlatitude front occurrence proxy; temperatures and winds remain unchanged.
    ts=ndimage.gaussian_filter(T,(2,2),mode=('nearest','wrap'))
    us=ndimage.gaussian_filter(u,(2,2),mode=('nearest','wrap'))
    vs=ndimage.gaussian_filter(v,(2,2),mode=('nearest','wrap'))
    ddy=np.abs(np.gradient(np.radians(Y),axis=0))*R
    tx=(np.roll(ts,-1,1)-np.roll(ts,1,1))/(2*ew)
    ty=-np.gradient(ts,axis=0)/ddy
    gradient=100*np.hypot(tx,ty)
    convergence=100*np.maximum(0,-(np.roll(us,-1,1)-np.roll(us,1,1))/(2*ew)+np.gradient(vs,axis=0)/ddy)
    mid=np.clip((np.abs(Y)-30)/6,0,1)*np.clip((70-np.abs(Y))/10,0,1)
    front=.024*mid*L*np.clip(gradient/3,0,1)*np.clip(convergence/3,0,1)
    # Replace a portion of generic midlatitude maritime precipitation with explicit convergence-dependent rain; avoid double counting.
    loss=np.maximum(.006,loss-.005*mid*O*(1-np.clip(convergence/3,0,1)))
    fields.append(dict(T=T,tland=tland,tsea=tsea,u=u,v=v,loss=loss,flows=flows,itcz=itcz,solar=il,polarmix=pf,front=front,gradient=gradient,convergence=convergence))""")
replace("effective_loss=np.minimum(F['loss']+.016*L*vegetation*thermal,.24)","moisture_factor=np.clip(vapor/(3.5*np.exp(np.clip(F['T'],-45,40)*.035)),0,1)\n            effective_loss=np.minimum(F['loss']+.016*L*vegetation*thermal+F['front']*moisture_factor,.24)")
'''
s=s[:end]+patch+s[end:]
s=s.replace("folder=P/'adjusted'","folder=P/'balanced'")
# The source generates a nested wrapper, so resolve the pinned corridor NPZ from its original sibling.
s=s.replace("P.parent/'proposed-corridor-winds.npz'","D/'world-moisture-corridors-r01/proposed-corridor-winds.npz'")
# D inside the innermost calibration already points to docs/design.
exec(compile(s,'WORLD58-fronts','exec'),{'__file__':str(P/'test-fronts.py'),'__name__':'__main__'})
