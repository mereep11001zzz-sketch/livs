import pathlib,json,matplotlib.pyplot as plt,numpy as np
D=pathlib.Path(__file__).resolve().parent;R=json.load(open(D/'R10-CANDIDATES.json'));C=json.load(open(D/'R10-COMPLIANT.json'));H=json.load(open(D/'R10-STRICT-COMPLIANCE.json'));fig,ax=plt.subplots(1,3,figsize=(13,4));
for r in H['results']:
 s=[x for p in r['phases'] for x in p['samples']];ax[0].plot([x['k']*.3/r['steps'] for x in s],[x['gap_m']*1e6 for x in s],marker='o',label=f"{r['steps']} steps");ax[1].plot([x['k']*.3/r['steps'] for x in s],[x['normal_N'] for x in s],marker='o',label=f"{r['steps']} steps")
ax[0].axhline(-1,color='red',linestyle='--',label='floor limit');ax[0].set(xlabel='extension time (s)',ylabel='accepted gap (µm)');ax[1].set(xlabel='extension time (s)',ylabel='accepted normal load (N)')
for a in ax[:2]:a.legend();a.grid(alpha=.2)
labels=['normal only','coupled friction','compliance','strict compliance'];ax[2].bar(np.arange(4),[0,0,0,0],color='gray');ax[2].scatter([0,1,2,3],[2,2,2,2],marker='x',s=80,color='red',label='extension failed');ax[2].set_xticks(np.arange(4),labels,rotation=25,ha='right');ax[2].set(ylabel='extension candidates',ylim=(0,2.5));ax[2].legend();fig.suptitle('R10 contact transition: partial normal contact, full extension remains failed');fig.tight_layout();fig.savefig(D/'r10-contact-transition.png',dpi=140)
