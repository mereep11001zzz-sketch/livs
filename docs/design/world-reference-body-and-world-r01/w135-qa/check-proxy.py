"""Recheck late W112 precip-ratio proxy and current manifests, extend frozen lane results."""
import numpy as np,json,hashlib,csv,collections,math
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent; H=W/'w135-hydro';D=json.loads((P/'lanes.json').read_text());R=D['results']
def check(s,ok,detail=None):R.append(dict(test=s,result='PASS' if bool(ok) else 'FAIL',detail=detail))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return list(csv.DictReader(p.open()))
def read(p):return json.loads(p.read_text())
src=H/'source/W112-climate-comparison.npz';x=np.load(src)
check('proxy fixed W112 source SHA',sha(src)=='ac93f5606cf8d331bd840d2ebc5939f0be534a2af6887e0cd53856571b553929')
land=np.fromfile(W/'w121-recovered/terrain-base/Hstrict-land.bin','u1').astype(bool);ids=np.flatnonzero(land);atlas=np.load(W/'w121-recovered/ecology-source/territorial-allocation-candidate.npz');own=atlas['territorial_index_candidate'].ravel().astype(np.int32);own[(atlas['allocation_status'].ravel()==6)&land]=0
p=x['rows'].astype(np.int64)*3000+x['cols'].astype(np.int64); check('proxy unique land patch',len(np.unique(p))==31755 and np.all(land[p]) and np.count_nonzero(np.isin(own[p],np.arange(175,180)))==4043)
ratio=(x['precip_mm_model_season_native_coarse'][2]/x['precip_mm_model_season_native_coarse'][0]).T
a=np.load(W/'w134-hydro/source/seasonal-water.npz');cc=(p//3000//5)*600+(p%3000//5);den=a['land_fraction'].ravel()[cc]; area=4*np.pi*1250**2/len(land)
rr=rows(H/'all-owner-closure.csv')
for sc in ['W112_GL_over_D_precip_proxy_raw','W112_GL_over_D_precip_proxy_bounded']:
 for k in range(4):
  ref={int(r['grid_index']):r for r in rr if r['scenario']=='L_recovered_baseline' and int(r['season'])==k};cur={int(r['grid_index']):r for r in rr if r['scenario']==sc and int(r['season'])==k}
  old=a['runoff'][k].ravel()[cc]/den*area*1000; change=old*((ratio[:,k] if sc.endswith('raw') else np.clip(ratio[:,k],.25,4))-1);dv=np.bincount(own[p],weights=change,minlength=max(ref)+1)
  check('proxy '+sc+str(k)+' independent owner generation delta',all(abs(float(r['generated_m3'])-float(ref[i]['generated_m3'])-dv[i])<.05 for i,r in cur.items()))
  check('proxy '+sc+str(k)+' storage residual delta',all(abs(float(r['conditional_land_storage_delta_m3'])-float(ref[i]['conditional_land_storage_delta_m3'])+dv[i])<.05 for i,r in cur.items()))
  check('proxy '+sc+str(k)+' owner closure',max(abs(float(r['generated_m3'])+float(r['imports_gross_m3'])-float(r['exports_gross_m3'])-float(r['sea_terminal_m3'])-float(r['inland_terminal_m3'])) for r in cur.values())<.05)
  check('proxy '+sc+str(k)+' global balance',abs(sum(float(r['generated_m3'])-float(r['sea_terminal_m3'])-float(r['inland_terminal_m3']) for r in cur.values()))<.05)
check('proxy expanded count',len(rows(H/'country-seasonal-water-sensitivity.csv'))==177*7*4)
R.append(dict(test='proxy actual climate coupling',result='NOT_VERIFIED',detail='GL/D precipitation ratio applied only to recovered patch runoff, not physical coupled climate/soil/water result'))
# source hash check visual actual candidate references and final manifests
v=W/'w135-reference'
if (v/'fast-map.json').exists():
 d=read(v/'fast-map.json')
 orig=W/'w132-body/parallel/field-local.npz';candidate=[orig,W/'w134-mesh/candidate-D.npz',W/'w135-body/candidate-F.npz',W/'w135-body/candidate-G.npz'];shas={sha(p):p for p in candidate}
 for p in [d['validation']['old_render_sha']]+d['crop']+d['wide']:
  check('visual '+p['label']+' source/render SHA',p['source_sha256'] in shas and sha(v/(p['label']+'.png'))==p['render_sha256'])
  actual=np.load(shas[p['source_sha256']]);f=actual['exterior_f'] if 'exterior_f' in actual else np.load(orig)['exterior_f'];vv=actual['exterior_v'] if 'exterior_v' in actual else np.load(orig)['exterior_v']
  check('visual '+p['label']+' source mesh count',len(vv)==p['mesh_vertices'] and len(f)==p['mesh_triangles'])
 from PIL import Image
 a=np.asarray(Image.open(v/'fast-M.png'));b=np.asarray(Image.open(W/'w133-visual/M-old.png'))
 check('visual old matched raster exact',a.shape==b.shape and np.array_equal(a[37:437],b[37:437]))
 check('visual review rejected F/G', (v/'visual-findings.md').read_text().count('不合格')>=2)
for lane in ['w135-body','w135-reference','w135-hydro','w135-food','w135-district','w135-root']:
 f=W/lane/'integrity-sha256.txt'
 if not f.exists():continue
 R[:]=[r for r in R if not (r['test']==lane+' manifest' or r['test'].startswith(lane+' manifest '))]
 for line in f.read_text().splitlines():
  h,fn=line.split(None,1);g=f.parent/fn.strip().lstrip('*');check(lane+' manifest '+fn,g.is_file() and sha(g)==h)
D['summary']=dict(collections.Counter(r['result'] for r in R));D['results']=R
(P/'crosscheck.json').write_text(json.dumps(D,ensure_ascii=False,indent=2)+'\n');print(D['summary'])
