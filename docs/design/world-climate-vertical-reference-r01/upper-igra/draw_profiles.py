import pathlib,csv,numpy as np,matplotlib.pyplot as plt
P=pathlib.Path(__file__).resolve().parent
r={(x['station_id'],x['season'],int(x['utc_hour']),int(x['pressure_hPa']),x['variable']):x for x in csv.DictReader(open(P/'seasonal-climatology.csv'))}
names={'MUM00041256':'Muscat','MUM00041316':'Salalah','KUM00040582':'Kuwait','QAM00041169':'Doha','AEM00041217':'Abu Dhabi','BGM00041923':'Dhaka','GRM00016716':'Athens','JAM00047646':'Tateno'}
ids=[i for i in names if any(k[0]==i for k in r)]
fig,axs=plt.subplots(len(ids),3,figsize=(11.5,2.05*len(ids)),sharey=True)
if len(ids)==1:axs=np.array([axs])
for i,(st,axes) in enumerate(zip(ids,axs)):
 for j,(var,ax) in enumerate(zip(['U_ms','T_C','q_gkg'],axes)):
  for hr,ls in [(0,'-'),(12,'--')]:
   for s,c in [('DJF','#396cb3'),('JJA','#dc6d32')]:
    xs=[];ps=[];weakx=[];weakp=[]
    for p in [925,850,700,500]:
     v=r[(st,s,hr,p,var)]
     if not v['mean']:continue
     if v['coverage_15_of_20_all_3_months']=='True':xs.append(float(v['mean']));ps.append(p)
     else:weakx.append(float(v['mean']));weakp.append(p)
    if xs:ax.plot(xs,ps,ls,marker='o',color=c,alpha=.95 if hr==0 else .65,lw=1.8,ms=4)
    if weakx:ax.scatter(weakx,weakp,facecolors='none',edgecolors=c,s=20,alpha=.6)
  ax.set_ylim(970,455);ax.set_yticks([925,850,700,500]);ax.grid(alpha=.2)
  if j==0:ax.set_ylabel(names[st]+'\nPressure (hPa)',fontsize=9)
  if j==0:ax.axvline(0,color='gray',lw=.6)
  if i==0:ax.set_title(['Zonal wind U (m/s)','Temperature (°C)','Specific humidity (derived g/kg)'][j],fontsize=10)
fig.suptitle('WORLD114 | NOAA IGRA2.2 sounding observations 2001–2020',fontsize=14,y=.995)
fig.text(.5,.009,'Blue DJF • Orange JJA  |  Solid 00 UTC • Dashed 12 UTC • Hollow marks: incomplete 15/20-year coverage • Gaps: unavailable',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.026,1,.98));fig.savefig(P/'LIVS-WORLD114-IGRA-profiles.png',dpi=150);plt.close(fig)
