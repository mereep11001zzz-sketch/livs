import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w135-hydro')
r=list(csv.DictReader(open(P/'five-country-annual-sensitivity.csv')))
names=['L_recovered_baseline','all_seasons_dry_50','all_seasons_wet_125','P145_P147_local_summer_autumn_dry50','P145_P147_upstream_summer_autumn_dry50','W112_GL_over_D_precip_proxy_raw','W112_GL_over_D_precip_proxy_bounded']
labels=['W109/L baseline','Global 50% runoff','Global 125% runoff','Local seasonal dry','Upstream seasonal dry','W112 rain ratio raw','W112 rain ratio bounded']
fig,axs=plt.subplots(2,2,figsize=(13,9),constrained_layout=True)
for col,code in enumerate(['P145','P147']):
 q={x['scenario']:x for x in r if x['country_id']==code and x['time_mapping']=='14d'}
 for row,k,title,unit in [(0,'annual_other_source_min_m3','Optimistic annual other-water floor, 14d mapping','Million m³'),(1,'gross_boundary_inflow_m3','Gross border inflow (NOT water supply)','Million m³')]:
  a=axs[row,col]; vals=[float(q[n][k])/1e6 for n in names]
  bar=a.barh(np.arange(len(names)),vals,color=['#277b8b']+['#d1a14d']*4+['#6d7cb5']*2);a.set_yticks(np.arange(len(names)),labels);a.invert_yaxis();a.grid(axis='x',alpha=.25);a.set_xlabel(unit);a.set_title(code+' | '+title,fontsize=10);a.bar_label(bar,fmt='%.2f',padding=3,fontsize=8);a.margins(x=.17)
fig.suptitle('WORLD135: historical forcing + explicit sensitivity, not supply forecasts',fontsize=15)
fig.savefig(P/'LIVS-WORLD135-water.png',dpi=150)
