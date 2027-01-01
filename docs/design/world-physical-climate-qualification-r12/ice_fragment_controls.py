"""Single-step ice collisions, matched on/off candidate. No PH17 physical
validation; demonstrate controls for ice number and mass incl. overflow."""
import numpy as np,json
from sectional import setup,coag,group_mass
rows=[]
for B in [48,64,96]:
 m,D,V=setup(B)
 for phase in [0,1]:
  for pair in ['equal','wide']:
   for on in [False,True]:
    q=phase;N=np.zeros((2,1,B));ov=np.zeros((2,1,2))
    i=int(np.argmin(abs(D[q]-.00015)));j=i if pair=='equal' else int(np.argmin(abs(D[q]-.014 if q==1 else D[q]-.006)))
    N[q,0,i]=10000.;N[q,0,j]+=100.;v=np.array([.002]);md=np.array([1.225]);T=np.array([258.15]);M=(N*m).sum();n=N.sum();L=np.zeros(13)
    w=group_mass(N,m,ov,v);coag(N,ov,m,D,V,np.array([1.225]),T,md,w,1.,1.,0,L,on,on)
    row=dict(B=B,phase=q,pair=pair,breakup=on,diameters_m=[float(D[q,i]),float(D[q,j])],relative_speed=float(abs(V[q,i]-V[q,j])),break_events=float(L[3]),coalescence_events=float(L[2]),mass_relative=float(abs((N*m).sum()+ov[:,:,0].sum()-M)/M),number_relative=float(abs(N.sum()+ov[:,:,1].sum()-(n-L[1]-L[2]+L[3]))/n),overflow_kg=float(ov[:,:,0].sum()))
    rows.append(row)
json.dump(rows,open('ice-fragment-controls.json','w'),indent=2)
print('controls',len(rows),'ice positive',sum(x['phase']==1 and x['break_events']>0 for x in rows),'max errors',max(x['mass_relative'] for x in rows),max(x['number_relative'] for x in rows))
