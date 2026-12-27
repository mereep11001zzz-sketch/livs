from common import *
files=['baseline','engine-geom','engine-v0','engine','engine-sweep','body-preview','body-coarse12','body-coarse12-r1','body','body-visual-extra','climate']
groups={k:json.loads((P/(k+'.json')).read_text())['summary'] for k in files}
tot=collections.Counter()
for d in groups.values():tot.update(d)
(P/'qa-summary.json').write_text(json.dumps(dict(scope='Independent candidate and historical/final QA; duplicate checks across versions deliberately retained, not a project percent.',summary=dict(tot),lanes=groups,final_engine='V2 independent actual run and sweep fully pass advertised CLI scope, not Win32/manual FPS/global ledger trust.',body='E preview and full, coarse12 R0 negative; coarse12-R1 exact partition repaired but remaining anatomy fails; not adoptable.',climate='Narrow mixed liquid/solid model only, real global climate unverified.'),indent=2)+'\n')
print(tot)
