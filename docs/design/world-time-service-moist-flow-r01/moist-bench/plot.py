from pathlib import Path
import numpy as np, matplotlib.pyplot as plt
P=Path(__file__).parent;D=np.load(P/'traces.npz')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.23})
fig,axs=plt.subplots(2,2,figsize=(12,8),layout='constrained')
colors=['#555b64','#176b95','#c87721','#915caf'];names=['dry_conditional','moist_conditional','moist_stable','ice_stable'];labels=['Dry, 8 K/km','RH98%, 8 K/km','RH98%, 3 K/km','RH98%, 4 K/km, cold']
for n,c,l in zip(names,colors,labels):
 a=D[n]; axs[0,0].plot(a[:,0],a[:,1]/1000,label=l,color=c,lw=2);axs[0,1].plot(a[:,0],a[:,2],color=c,lw=2,label=l)
for ax in axs[0]:ax.set_xlabel('Elapsed time (s)')
axs[0,0].set(ylabel='Altitude (km)',title='A. Free parcel motion (density matched per background; 8 m/s)');axs[0,0].legend(loc='upper left',fontsize=9)
axs[0,1].set(ylabel='Vertical velocity (m/s)',title='B. Buoyancy causes acceleration or reversal');axs[0,1].axhline(0,color='k',lw=.7)
a=D['moist_conditional'];axs[1,0].plot(a[:,7],a[:,1]/1000,label='Moist parcel',color=colors[1],lw=2);axs[1,0].plot(a[:,4],a[:,1]/1000,label='Ambient',color='black',ls='--');
b=D['dry_conditional'];axs[1,0].plot(b[:,7],b[:,1]/1000,label='Dry parcel',color=colors[0],lw=2)
axs[1,0].axvline(273.16,color='#b6a8c7',lw=1,ls=':');axs[1,0].set(xlabel='Temperature (K)',ylabel='Altitude (km)',title='C. Expansion cooling vs retained latent heating');axs[1,0].legend(fontsize=9)
for i,c,l in [(8,'#176b95','Water vapor'),(9,'#32a382','Liquid'),(10,'#a88bd8','Ice')]:axs[1,1].plot(a[:,0],a[:,i]*1000,label=l,color=c,lw=2)
axs[1,1].set(xlabel='Elapsed time (s)',ylabel='Phase mass (g/kg total mixture)',title='D. Reversible condensation and freezing (no fallout)');axs[1,1].legend(fontsize=9)
fig.suptitle('WORLD126 | Independent pressure-balanced moist parcel',fontsize=18,weight='bold');fig.savefig(P/'WORLD126-moist-parcel.png',dpi=160)
