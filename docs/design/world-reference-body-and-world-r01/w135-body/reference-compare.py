"""Named reference sections, compare exact actual M/F/G vertices and their source-defined measurement proxies."""
import pathlib,json,numpy as np
P=pathlib.Path(__file__).resolve().parent
exec((P/'build.py').read_text().split('# produce raw reference candidate')[0])
oldv=[];oldf=[];offset=0
for p in parts:
 v=s[f'{p}_3_v'];f=s[f'{p}_3_f'];oldv.append(v);oldf.append(f+offset);offset+=len(v)
oldv=np.concatenate(oldv);oldf=np.concatenate(oldf)
cases={m:(np.load(P/f'candidate-{m}.npz')['exterior_v'],np.load(P/f'candidate-{m}.npz')['exterior_f']) for m in 'FG'}
cases['M']=(oldv,oldf)
refs=[('hip_apex_hypothesis',zhip,327*SCALE,244.5*SCALE,None),('trochanter_hypothesis',ztroch,326*SCALE,245*SCALE,None),('thigh_max_height_hypothesis',zc-.025,167*SCALE,173.5*SCALE,537*SCALE),('waist_min_breadth_hypothesis',zw,257.3*SCALE,None,740*SCALE)]
records={}
for name,h,w,dep,circ in refs:
 records[name]={'height_mm':1000*h,'reference_scaled_mm':{'width':w,'depth':dep,'circumference':circ},'actual':{}}
 for m,(v,f) in cases.items():
  e=sec(v,f,h+1e-6)
  if name.startswith('thigh'):e=e[(e[:,:,0]>0).all(1)]
  records[name]['actual'][m]={'width':float(np.ptp(e[:,:,0])*1000),'depth':float(np.ptp(e[:,:,1])*1000),'circumference':float(np.linalg.norm(e[:,1]-e[:,0],axis=1).sum()*1000)}
(P/'reference-compare.json').write_text(json.dumps(records,indent=2)+'\n')
