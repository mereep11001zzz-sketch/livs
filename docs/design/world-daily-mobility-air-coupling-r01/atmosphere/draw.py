from pathlib import Path
import json,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from atmosphere import *
p=Path(__file__).parent;j=json.load(open(p/'atmos-review.json'));a=np.load(p/'atmos-arrays.npz');m=AtmosMesh(2);r=m.r
fig,ax=plt.subplots(2,2,figsize=(12,8),layout='constrained');names=['Stable','Unstable','No exchange','No gravity'];keys=['stable_rest','unstable','unstable_no_vertical','unstable_no_gravity'];x=np.arange(len(keys))
ax[0,0].bar(x-.18,[j['results'][k]['initial_superadiabatic_K'] for k in keys],.36,label='Initial');ax[0,0].bar(x+.18,[j['results'][k]['final_superadiabatic_K'] for k in keys],.36,label='After 2 h');ax[0,0].set(xticks=x,xticklabels=names,ylabel='Superadiabatic contrast [K]',title='Stability and vertical exchange');ax[0,0].legend()
ax[0,1].bar(x,[j['results'][k]['symmetric_convective_mass']/1e15 for k in keys]);ax[0,1].set(xticks=x,xticklabels=names,ylabel='Exchanged mass [10¹⁵ kg]',title='Explicit convective mass transfer')
lon=np.degrees(np.arctan2(r[:,1],r[:,0]));lat=np.degrees(np.arcsin(r[:,2]))
A=a['coupled_thermal_initial'];B=a['coupled_thermal_final'];Ua,va,Ta,ka,Pa=m.field(A,1,G0);Ub,vb,Tb,kb,Pb=m.field(B,1,G0)
scale=max(np.abs(Ta[0]-Ta[1]-G0*DZ/CP).max(),np.abs(Tb[0]-Tb[1]-G0*DZ/CP).max());norm=TwoSlopeNorm(vmin=-scale,vcenter=0,vmax=scale)
def plot(a,data,title,label,cmap):
 s=a.scatter(lon,lat,c=data,cmap=cmap,norm=norm,s=35,linewidth=0);fig.colorbar(s,ax=a,label=label);a.set(xlabel='Longitude [deg]',ylabel='Latitude [deg]',title=title,xlim=(-180,180),ylim=(-90,90))
plot(ax[1,0],Ta[0]-Ta[1]-G0*DZ/CP,'Initial coupled dry stability excess','K','coolwarm')
plot(ax[1,1],Tb[0]-Tb[1]-G0*DZ/CP,'2 h coupled dry stability excess','K','coolwarm')
fig.suptitle('WORLD123 dry two-slab exchange | idealized test, not atmospheric climate',fontsize=14);fig.savefig(p/'atmos-review.png',dpi=150)
