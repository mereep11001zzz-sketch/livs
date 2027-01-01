from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
s=json.loads((P/'TIME-DIAGNOSTIC-SUMMARY.json').read_text())
v=[100*s[k] for k in ['moving_long_height_2562','moving_long_height_2562_half_dt','moving_long_height_10242_same_dt']]
fig,ax=plt.subplots(figsize=(8.5,4.4),layout='constrained')
bars=ax.bar(['2562 cells\n84.46 s','2562 cells\n42.23 s','10242 cells\n42.23 s'],v,color=['#c55239','#c55239','#2d8ca0'])
ax.bar_label(bars,fmt='%.3f%%');ax.axhline(2.5,ls='--',c='k',label='Frozen 2562 comparison threshold');ax.set_ylim(0,3.1);ax.set_ylabel('Height relative error (%)');ax.set_title('R06 spatial/time diagnostic | local adjoint, tΩ=2');ax.legend(loc='upper right')
fig.savefig(P/'time-space-comparison.png',dpi=150)
