import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from pathlib import Path
import evaluate as E
D=Path(__file__).parent; X=E.X; r=json.loads((D/'results.json').read_text()); u=json.loads((D/'uniform-results.json').read_text()); bridge=json.loads((D/'bridge-results.json').read_text())
fig,axs=plt.subplots(2,3,figsize=(13,8),constrained_layout=True)
for i,s in enumerate(X['variants'][0]['seats']):
 v=X['variants'][0]; rec=next(x for x in r['assigned_trajectories'] if x['seat']==s['seat_id']); p=X['profiles'][rec['profile']]; ax=axs[0,i]; d=rec['dining']; _,_,obs=E.frame(v,s,0);pa=d['inferred_dimensions_m']; st=E.state(np.array(d['joints']['H']),np.array(d['joints']['A']),0,p,pa)
 for n,l,h in obs:
  if n.startswith(s['seat_id']) or n.startswith('table') or n=='footrest':
   ax.add_patch(Rectangle(l[:2],*(h-l)[:2],alpha=.35,color='saddlebrown' if n.startswith(s['seat_id']) else 'gray' if n.startswith('table') else 'green'))
 for label,points,rad in st['segments']:
  if label=='torso' and abs(points[0,2])>.01:continue
  for q,rr in zip(points,rad):ax.add_patch(Circle(q[:2],rr,color='steelblue',alpha=.10,lw=0))
 for n1,n2 in [('H','K'),('K','A'),('H','Q')]:ax.plot([st[n1][0],st[n2][0]],[st[n1][1],st[n2][1]],'o-',color='#1260a2',lw=2)
 for lo,hi in st['feet']:ax.add_patch(Rectangle(lo[:2],*(hi-lo)[:2],fc='teal',alpha=.25,ec='teal'))
 ax.plot([st['com'][0],st['com'][0]],[0,st['com'][1]],'r--',lw=1);ax.plot(*st['com'],'ro',ms=4)
 ax.set(xlim=(-.12,1.1),ylim=(-.05,1.45),title=f"{s['seat_id'].split(':')[-1]} / {rec['profile']}\nSTATIC proxy PASS (taper assumption)",xlabel='Forward relative to seat rear (m)',ylabel='Height (m)');ax.set_aspect('equal');ax.grid(alpha=.18)
 ax=axs[1,i]; t=rec['transfer_pulled']; data=t['samples']; f=[x['fraction'] for x in data]; margin=[x.get('support',{}).get('margin_m') if x.get('support',{}).get('margin_m') is not None else np.nan for x in data]; passmask=[x['status']=='PASS' for x in data]; ax.axhline(0,color='k',lw=.8);ax.plot(f,margin,color='#286a9b'); ax.scatter(f,[0.025]*len(f),c=['green' if b else 'red' for b in passmask],s=14,marker='s');ax.set(title=f'Pulled sit-to-stand: {t["invalid_sample_count"]}/41 fail',xlabel='Normalized standing transition',ylabel='Static support margin (m)');ax.grid(alpha=.25)
fig.suptitle('FX16 R02 | Actual R01 furniture envelopes + hypothetical articulated proxies\nBlue body links, brown seat, grey tabletop / legs, green footrest; red projected proxy COM',fontsize=13)
fig.savefig(D/'assigned-contact-and-transfer.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots(figsize=(10,4),constrained_layout=True);profiles=list(X['profiles']);labels=['W uniform','E uniform','N uniform','W taper','E taper','N taper']; mat=[]
for rr in [u,r]:
 for s in X['variants'][0]['seats']:
  mat.append([int(next(t for t in rr['static_rows'] if t['seat']==s['seat_id'] and t['profile']==p)['status']=='PROXY_GEOMETRY_PASS') for p in profiles])
from matplotlib.colors import ListedColormap
ax.imshow(mat,cmap=ListedColormap(['#e98989','#8bc491']),aspect='auto',vmin=0,vmax=1);ax.set_xticks(range(len(profiles)),[p.replace('-hypothetical','\n(hypo.)') for p in profiles],fontsize=9);ax.set_yticks(range(6),labels);
for i,j in np.ndindex((6,7)):ax.text(j,i,'PASS' if mat[i][j] else 'FAIL',ha='center',va='center',fontsize=8)
ax.set_title('A and B identical static proxy sensitivity; NO anatomical acceptance');fig.savefig(D/'profile-fit-sensitivity.png',dpi=170);plt.close(fig)
