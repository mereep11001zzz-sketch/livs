"""Compare actual W121 sheet EOS pressure to reconstructed hydrostatic column
integrated-pressure diagnostic; not coupled evolution."""
import pathlib,sys,json,numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'w121-sphere'),str(root/'w121-thermo-feedback')]
import energy as en
import thermo119 as th
th.G=en.G
A=np.load(root/'w121-sphere/energy-arrays.npz');mesh=en.EnergyMesh(2)
rows=[]
for key in ['thermal_pressure_initial','thermal_pressure_final','coupled_forced_initial','coupled_forced_final']:
 X=A[key];rot=0 if key.startswith('thermal') else 1
 T=np.array([mesh.decode_energy(u,rot)[2] for u in X]);P=np.array([mesh.decode_energy(u,rot)[4] for u in X]);m=X[:,:,0];maxerr=0;perr=0;mindz=1e20;maxz=0;potential=[]
 # thermal119 layer order top to bottom; vapor kept as passive tracer (r).
 for i in range(len(mesh.r)):
  pt=10000.;mass=m[::-1,i];temp=T[::-1,i];q=X[::-1,i,2]/mass
  b=th.state(mass,[1.,1.],0.,q);u=th.column(b,pt);b[:,1]*=temp/u['Tmean'];c=th.column(b,pt)
  p=c['R']*mass*c['Tmean']
  maxerr=max(maxerr,float(np.max(abs(c['Tmean']-temp)/np.maximum(1,abs(temp)))))
  perr=max(perr,float(np.max(abs(p-P[::-1,i])/np.maximum(1,abs(P[::-1,i])))))
  mindz=min(mindz,float(min(c['dz'])));maxz=max(maxz,c['height']);potential.append(float(c['potential'].sum()))
 rows.append({'state':key,'columns':len(mesh.r),'mean_T_rel':maxerr,'integrated_pressure_rel':perr,'min_layer_thickness_m':mindz,'max_column_height_m':maxz,'potential_energy_J_m2_range':[min(potential),max(potential)]})
out={'scope':'dry EOS and passive vapor; matched W121 actual temperatures/masses, W119 hydrostatic column at prescribed 10kPa top; integrated pressure R m T matches by analytic reconstruction; no dynamics or energy feedback from this crosscheck','checks':rows,'all_match':all(max(x['mean_T_rel'],x['integrated_pressure_rel'])<1e-12 for x in rows)}
(root/'w121-root/pressure-interface.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
