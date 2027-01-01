from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
S=json.loads((D/'TRACK-SUMMARY.json').read_text())
ds=json.loads((D/'seasonal-diagnostics.json').read_text())
if (D/'replay-check.json').exists():
  replay=json.loads((D/'replay-check.json').read_text())
  S['independent_replay_rows']=sum(x['rows'] for x in replay);S['independent_replay_exact']=all(x['exact'] for x in replay)
else:
  S['independent_replay_rows']=0;S['independent_replay_exact']=False
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n')
p=D/'README.md'; old=p.read_text().split('## 実行結果')[0]
res='\n## 実行結果（候補診断のみ）\n\n'
res+=f"{S['months']}月行／{S['annual_rows']}年行／{S['cell_forcing_rows']}セル月入力、相・収支対照{S['phase_controls_passed']}/{S['phase_controls']}、参照照合{S['reference_checks_passed']}/{S['reference_checks']}。最大月質量残差 {S['max_water_balance_mm']:.3g} mm、最大月エネルギー残差 {S['max_energy_balance_Jm2']:.3g} J/m²。年周期合格は{S['periodic_y5']}/5集水域、非自明な刻み収束は{S['nontrivial_timestep_convergence']}/5。独立再実行はU03のみ、{S['independent_replay_rows']}行、完全一致={S['independent_replay_exact']}。他の4集水域は独立再実行未確認。\n\n"
res+='|集水域|粗格子数|5年目流出（百万m³）|5年目最大セル貯留漂移(mm)|周期判定|非自明な刻み収束|\n|---|---:|---:|---:|---|---|\n'
for d in ds:
  res+=f"|{d['group']}|{d['coarse_cells']}|{d['annual_runoff_m3_y5']/1e6:.2f}|{d['max_cell_storage_drift_mm_y5']:.3g}|{d['periodic_y5']}|{d['nontrivial_convergence']}|\n"
res+='\n数値の保存残差は物理予測の妥当性を保証しない。北側の寒冷代理条件等を実気候に認定しない。年末貯留が周期化しない地点では流出を定常年間供給量として扱えない。\n'
p.write_text(old+res)
files=['monthly.tsv','annual.tsv','cell-forcing.tsv','REFERENCE-CHECKS.json','source-lock.json','seasonal-diagnostics.json','phase-controls.json','SOURCE-TO-SUPPLY.json','N03-capacity-sensitivity.tsv','r07-water.png']
(D/'replay-before.sha256').write_text(''.join(f'{hashlib.sha256((D/n).read_bytes()).hexdigest()}  {n}\n' for n in files))
files=[]
for p in sorted(D.rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts and p.name!='TRACK-MANIFEST.json':
    files.append(dict(path=str(p.relative_to(D)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(D/'TRACK-MANIFEST.json').write_text(json.dumps(dict(count=len(files),files=files),indent=2)+'\n')
