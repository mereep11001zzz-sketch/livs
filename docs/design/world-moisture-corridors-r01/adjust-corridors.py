#!/usr/bin/env python3
"""Test proposed path-informed winds and monsoon shoulder in the chosen WORLD56 model."""
import sys,json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;D=P.parent
source=(D/'world-climate-cause-r01/run-cause.py').read_text()
source=source.replace("folder=P/mode.replace(',','-')","folder=P/'adjusted'")
marker='src=src.replace(needle,inject+"\\n"+needle)'
assert source.count(marker)==1
extra=r'''
replace("    monsoon=np.sin(2*np.pi*center/56)*g(X,85,29)*g(Y,16,19)","    monsoon=[.13,1.10,.29,-.95][j]*g(X,85,29)*g(Y,16,19)")
replace("    u-=3.0*eastmon;v+=2.0*eastmon","    u-=3.0*eastmon;v+=2.0*eastmon\n    u+=corridor_u[j];v+=corridor_v[j]")
'''
# Pass same derived wind changes into nested climate execution. The original source is not edited.
patch="inject += "+repr(extra)+"\n"+marker+"\nsrc=src.replace(\"'land_adjustment':oc['land_air_adjustment']}\",\"'land_adjustment':oc['land_air_adjustment'], 'corridor_u':np.load(P.parent/'proposed-corridor-winds.npz')['u'], 'corridor_v':np.load(P.parent/'proposed-corridor-winds.npz')['v']}\")"
source=source.replace(marker,patch)
sys.argv=[str(P/'adjust-corridors.py'),'temperature,snowmix']
outer={'__file__':str(P/'adjust-wrapper.py'),'__name__':'__main__'}
exec(compile(source,'corridor-adjustment','exec'),outer)
base=np.load(D/'world-climate-cause-r01/temperature-snowmix/climate-candidate.npz');new=np.load(P/'adjusted/climate-candidate.npz')
assert np.array_equal(base['land_fraction'],new['land_fraction']) and np.array_equal(base['temperature'],new['temperature'])
prior=json.loads((D/'world-climate-cause-r01/temperature-snowmix/calibration-review.json').read_text())
newr=json.loads((P/'adjusted/calibration-review.json').read_text())
before={a['id']:a for a in prior['candidate']};after={a['id']:a for a in newr['candidate']}
regress=[k for k in before if before[k]['pass'] and not after[k]['pass']]
gain=[k for k in before if not before[k]['pass'] and after[k]['pass']]
contrast_regress=[a['name'] for a,b in zip(prior['candidate_contrasts'],newr['candidate_contrasts']) if a['pass'] and not b['pass']]
out={'status':'candidate sensitivity from inferred low-cost corridors, not actual atmosphere solution. Four corrections tested together; cannot isolate interaction.','baseline_count':prior['count_candidate'],'candidate_count':newr['count_candidate'],'regressions':regress,'newly_passing':gain,'contrast_regressions':contrast_regress,'next_comparison_candidate':bool(gain and not regress and not contrast_regress),'baseline':prior['candidate'],'candidate':newr['candidate'],'candidate_contrasts':newr['candidate_contrasts']}
(P/'adjustment-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'baseline':out['baseline_count'],'after':out['candidate_count'],'regress':regress,'gain':gain,'contrast_regress':contrast_regress,'four':[{'id':k,'before':before[k]['values']['p'],'after':after[k]['values']['p']} for k in before if not before[k]['pass']]},ensure_ascii=False))

