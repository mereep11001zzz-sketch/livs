import json,numpy as np
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from hydro import *
p=Path(__file__).parent;a=np.load(p/'hydro-arrays.npz');j=json.load(open(p/'hydro-review.json'));m=HydroMesh(3);r=m.r;lon=np.degrees(np.arctan2(r[:,1],r[:,0]));lat=np.degrees(np.arcsin(r[:,2]))
h0,v0,b0,_,_=m.fields(a['thermal_initial'],0);h,v,b,_,_=m.fields(a['thermal_final'],0)
fig,ax=plt.subplots(2,2,figsize=(12,7.5),layout='constrained')
def map_plot(a,x,title,label,cmap):
 s=a.scatter(lon,lat,c=x,s=16,cmap=cmap,linewidths=0);a.set(xlabel='Longitude [deg]',ylabel='Latitude [deg]',title=title,xlim=(-180,180),ylim=(-90,90));fig.colorbar(s,ax=a,label=label)
map_plot(ax[0,0],b0,'Initial effective thermal buoyancy','b [m/s²]','coolwarm')
map_plot(ax[0,1],h-h0,'6h gravity-on: thickness response','Δh [m]','coolwarm')
map_plot(ax[1,0],np.linalg.norm(v,axis=1),'6h gravity-on: horizontal flow','speed [m/s]','viridis')
c=j['results']['gravity_wave'];n=[r['cells'] for r in c]
ax[1,1].loglog(n,[r['depth_error_normalized'] for r in c],'o-',label='Depth');ax[1,1].loglog(n,[r['velocity_error_normalized'] for r in c],'s-',label='Velocity');ax[1,1].set(title='Linear gravity-wave convergence',xlabel='Spherical cells',ylabel='Normalized RMS error');ax[1,1].grid(True,which='both',alpha=.3);ax[1,1].legend()
fig.suptitle('WORLD122 Reduced-gravity thermal sheet | idealized component, not atmospheric climate',fontsize=14)
fig.savefig(p/'hydro-review.png',dpi=150)
