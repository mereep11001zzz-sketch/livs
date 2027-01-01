import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).parent
r=json.loads((P/'LOCAL-IMPROVEMENT-RESULTS.json').read_text())['runs'];h=json.loads((P/'HIGH-RESULTS.json').read_text())['runs'];rows=[(x['variant'],x) for x in r if x['case']=='moving']+[(f"high {x['radius_m']/1e6:.2f}Mm",x) for x in h if x['case']=='moving' and x['completed']]
fig,ax=plt.subplots(figsize=(10,5));ax.barh([x[0] for x in rows],[100*x[1]['height_relative'] for x in rows]);ax.axvline(2.5,color='r',ls='--',label='Frozen diagnostic height bound 2.5%');ax.set_xlabel('Moving height relative L2 (%)');ax.legend();fig.tight_layout();fig.savefig(P/'moving-comparison.png',dpi=130)
