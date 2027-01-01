import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
r=list(csv.DictReader((D/'column-monthly.tsv').open(),delimiter='\t'))
fig,axs=plt.subplots(2,2,figsize=(11,7))
for group in ['N06-U01','N06-U03','N06-SOUTH-30','N06-SOUTH-60','N03-LOCAL-UNION']:
 x=[a for a in r if a['group']==group and a['scenario']=='1.5h' and a['year']=='2']
 axs[0,0].plot(range(1,13),[float(a['snow_mm']) for a in x],label=group)
 axs[0,1].plot(range(1,13),[float(a['surface_T_mean_C']) for a in x],label=group)
 axs[1,0].plot(range(1,13),[float(a['diagnostic_runoff_m3'])/1e6 for a in x],label=group)
for lab in ['6h','3h','1.5h','lowalbedo','cloudier']:
 x=[a for a in r if a['group']=='N03-LOCAL-UNION' and a['scenario']==lab and a['year']=='2']
 axs[1,1].plot(range(1,13),[float(a['diagnostic_runoff_m3'])/1e6 for a in x],label=lab)
for ax,title,y in zip(axs.flat,['Snow pack','Mean surface temperature','Candidate runoff','N03 timestep & forcing sensitivity'],['mm SWE','deg C','million m3 / world month','million m3 / world month']):
 ax.set(title=title,xlabel='World month',ylabel=y);ax.grid(alpha=.2);ax.legend(fontsize=7)
fig.suptitle('R06-B | diagnostic aggregated surface boundary only; all actual eligible water = 0')
fig.tight_layout();fig.savefig(D/'r06-water.png',dpi=160);plt.close(fig)
