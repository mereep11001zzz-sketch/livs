import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parent;plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['axes.unicode_minus']=False
cases=['BUDGET_HIGH10','BUDGET_SMALL10','BUDGET_GREY10']
rows={}
for c in cases:
 a=json.loads((P/f'{c}-audit.json').read_text());b=a['storage_budget'];rows[c]={'storage_change_MJm2':{k:v/1e6 for k,v in b['change_Jm2'].items()},'net_TOA_MJm2':b['net_TOA_integrated_Jm2']/1e6,'closure_Jm2':b['closure_residual_Jm2'],'TOA_Wm2':a['periods'][0]['net_TOA_Wm2'],'air_C':a['periods'][0]['air_C'],'rain_mm':a['periods'][0]['land_rain_mm']}
annual={}
for c in ['ANNUAL10','ANNUAL_GREY10','ANNUAL_SMALLK10']:
 f=P/f'{c}-audit.json'
 if f.exists():
  a=json.loads(f.read_text());p=a['periods'][0];annual[c]={'net_TOA_Wm2':p['net_TOA_Wm2'],'integrated_TOA_MJm2':p['net_TOA_Wm2']*86400*365/1e6,'closure_Jm2':p['energy_residual_Jm2'],'individual_annual_storage_not_recorded':True}
(P/'budget-summary.json').write_text(json.dumps({'30d_individual_storage':rows,'annual_total_budget':annual,'scope':'30d exact endpoint reservoir energy, annual TOA and total ledger only; not equilibrium or causal proof'},indent=2)+'\n')
names={'low_sensible':'下層顕熱','mid_sensible':'中層顕熱','top_sensible':'上層顕熱','vapor_latent':'水蒸気潜熱','land_sensible':'陸地','snow_latent':'雪','sea_enthalpy':'海面混合層','lake_enthalpy':'湖','deep_heat':'深層熱','mechanical':'運動・海面'}
fig,ax=plt.subplots(figsize=(9,5.5),layout='constrained');x=np.arange(len(names));colors=['#d18b38','#925ca3','#6aa4a5']
for j,(k,label) in enumerate(zip(cases,['基準2帯','小拡散2帯','灰色'])):
 a=rows[k];ax.bar(x+(j-1)*.25,[a['storage_change_MJm2'][n] for n in names],.25,color=colors[j],label=f"{label} 合計 {a['net_TOA_MJm2']:.1f}")
ax.axhline(0,color='black',lw=.7);ax.set_xticks(x,list(names.values()),rotation=25);ax.set_ylabel('エネルギー増減 MJ/m²');ax.set_title('R06｜30世界日・各貯蔵先への熱の蓄積');ax.legend();ax.grid(axis='y',alpha=.2)
fig.savefig(P/'LIVS-R06-熱貯蔵比較.png',dpi=120);plt.close(fig)
