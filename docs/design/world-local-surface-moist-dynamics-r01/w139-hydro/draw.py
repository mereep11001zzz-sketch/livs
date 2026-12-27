import json,numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w139-hydro');q=json.load(open(P/'wind-projection-audit.json'));a=json.load(open(P/'audit-summary.json'))['cases']
fig,axs=plt.subplots(2,1,figsize=(12,8),constrained_layout=True)
i=np.arange(4)
axs[0].bar(i-.17,[x['old_uniform_128_step_max'] for x in q],.3,label='old directional flux',color='#aa6245')
axs[0].bar(i+.17,[1+x['balanced_uniform_128_max_error'] for x in q],.3,label='projected balanced flux',color='#397a85')
axs[0].set_yscale('log');axs[0].set_xticks(i,['spring','summer','autumn','winter']);axs[0].set_ylabel('Uniform dry tracer peak / initial');axs[0].legend();axs[0].set_title('Conservative transport alone did not preserve a fixed dry column')
names=list(a);vals=[a[k]['annual_cap_heat_W_m2_globalmean'] for k in names];vals2=[a[k]['annual_relaxation_heat_W_m2_globalmean'] for k in names];i=np.arange(len(names))
axs[1].bar(i-.17,vals,.3,label='extra 60°C cap heat',color='#ad5e52');axs[1].bar(i+.17,vals2,.3,label='explicit T relaxation heat',color='#5c86a1');axs[1].set_xticks(i,names);axs[1].set_ylabel('Global mean seasonal-year W/m²');axs[1].legend();axs[1].set_title('Required external heat boundary (not actual radiation)')
fig.suptitle('WORLD139 — mass / enthalpy conservation ≠ a physical atmosphere')
fig.savefig(P/'LIVS-WORLD139-enthalpy.png',dpi=150)
