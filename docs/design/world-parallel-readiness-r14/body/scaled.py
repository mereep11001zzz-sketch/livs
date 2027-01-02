# Numerical conditioning change only: normal end-gap and safety rows expressed in velocity units, same physical tolerances and geometry.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent;src=(D/'tracked.py').read_text().split('\nresults=[]\n')[0]
# tracked.py composes run.py source; add row scaling before its final exec call.
marker="exec(compile(src,str(D/'tracked.py'),'exec'))"
patch="""src=src.replace('E.append(WW[i]);rhs.append(-G0[i]);','E.append(W[3*i+1]);rhs.append(-G0[i]/h);').replace('np.c_[-WW[off],np.zeros((len(off),6))]','np.c_[-WW[off]/h,np.zeros((len(off),6))]').replace('np.r_[np.zeros(len(V)+len(Vabs)),G0[off]]','np.r_[np.zeros(len(V)+len(Vabs)),G0[off]/h]').replace('np.r_[-h*W[0],np.zeros(6)]','np.r_[-W[0],np.zeros(6)]').replace('float(q[3]+h*u[0]-xmin)]','float(q[3]+h*u[0]-xmin)/h]')
assert 'rhs.append(-G0[i]/h)' in src
exec(compile(src,str(D/'tracked.py'),'exec'))"""
assert marker in src;src=src.replace(marker,patch);exec(compile(src,str(D/'scaled.py'),'exec'))
results=[]
for n in [480,120,240]:
 r=ext_trial(n,'bridge',20);results.append(r);print(n,r['completed'],r['terminal_hold_pass'],[(p['name'],p['accepted_steps'],p['active_samples'],p['max_correction_N'],p['first_fail']) for p in r['phases']],flush=True);(D/f'R14-SCALED-{n}.json').write_text(json.dumps(r,indent=2,default=lambda x:x.item())+'\n')
(D/'R14-SCALED.json').write_text(json.dumps(dict(scope='velocity-unit scaled normal / inactive gap / guard LP rows; same physical acceptance and geometry',results=results,selected=dict(case='bridge',limit_N=20)),indent=2,default=lambda x:x.item())+'\n')
