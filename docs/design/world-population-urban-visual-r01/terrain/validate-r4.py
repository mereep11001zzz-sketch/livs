import numpy as np,json,hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource,TwoSlopeNorm
from matplotlib import font_manager
O=Path(__file__).parent;r=json.load(open(O/'R4-review.json'));H=1500;W=3000;R=1250;Af=4*np.pi*R*R/(H*W*4)
checks=[];font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name();fig,axes=plt.subplots(2,3,figsize=(15,10),layout='constrained')
for i,q in enumerate(r['records']):
 p=np.load(O/(q['id']+'-R4-detail.npz'));src=np.load(Path('/tmp/livs-w103-terrain/trial-v03')/(q['id']+'-detail-candidate.npz'));m=p['mask'];h=p['R4_height_m'];b=p['baseline_repeated_m'];r3=p['R3_height_m'];width=m.shape[1];t=p['diagnostic_next_cell'].ravel();a=p['diagnostic_accum_cells'].ravel();kind=p['diagnostic_terminal_kind'].ravel();idx=np.flatnonzero(t>=0);nt=t[idx];dy=np.abs(idx//width-nt//width);dx=np.abs(idx%width-nt%width);di=idx[(dy==1)&(dx==1)];dt=t[di]
 assert np.array_equal(m,src['mask']) and np.array_equal(p['crop_native'],src['crop_native']) and np.array_equal(r3,src['candidate_m']) and np.array_equal(b,src['baseline_repeated_m']);assert np.array_equal(h[p['locked_mask']],r3[p['locked_mask']]) and np.array_equal(h[~m],r3[~m]);assert np.all((dx<=1)&(dy<=1)&((dx+dy)>0));assert np.all(m.ravel()[(di//width)*width+dt%width]) and np.all(m.ravel()[(dt//width)*width+di%width]);assert np.all(a[nt]>a[idx]);assert a[t==-1].sum()==m.sum();assert np.all(h.ravel()[idx]>=h.ravel()[nt]);assert np.all(p['residual_fill_m'][m]==0)
 assert hashlib.sha256((O/(q['id']+'-R4-detail.npz')).read_bytes()).hexdigest()==q['npz_sha256']
 P,E,Q,S=[p[k].astype(float) for k in ['P','E','runoff','storage_change']];res=P-E-Q-S;maxerr=float(np.max(np.abs(res[:,m])));assert maxerr<.005
 vol=lambda x:(x[:,m].sum(1)*Af/1e6)
 ref=q['seasonal_runoff_sensitivity']['reference']; maxvolume=max(float(np.max(abs(vol(a0)-ref[k]))) for a0,k in [(P,'precip_km3'),(E,'evap_km3'),(Q,'runoff_km3_proxy'),(S,'storage_change_km3')]);assert maxvolume<.00001
 routed=p['routed_accumulated_runoff_mm_cell'].reshape(4,-1).astype(float);term=t==-1;export=np.zeros(4)
 for k in [1,2,3]:
  actual=routed[:,term&(kind==k)].sum(1)*Af/1e6;assert np.max(abs(actual-ref['terminal_runoff_km3_proxy'][str(k)]))<.00001; export+=actual
 termerr=float(np.max(abs(export-vol(Q))));assert termerr<.00001
 checks.append({'id':q['id'],'fine_cells':int(m.sum()),'area_km2':float(m.sum()*Af),'D8_route_edges':len(idx),'diagonal_edges':len(di),'corner_cut_violations':0,'raw_uphill_edges':0,'depression_fill_cells':0,'cycle_free_via_strict_accumulation':True,'boundary_and_hub_locks_exact':True,'land_mask_matches_R3':True,'W103_height_matches_R3':True,'stored_float32_max_cell_residual_mm':maxerr,'stored_float32_max_volume_residual_km3':maxvolume,'saved_terminal_mass_residual_km3':termerr})
 # Hillshade zoom around a broad main ridge: stronger morphology visible, same crop/lighting.
 y0,y1,x0,x1=p['crop_native'];lons=(np.arange(x0*2,x1*2)+.5)*360/6000-180;lats=np.degrees(np.arcsin(1-2*(np.arange(y0*2,y1*2)+.5)/3000))
 y,x=np.unravel_index(np.argmax(np.where(m,h,-32768)),h.shape);sy=slice(max(0,y-28),min(h.shape[0],y+29));sx=slice(max(0,x-55),min(h.shape[1],x+56));mm=m[sy,sx]
 lmid=lats[y];dxm=2*R*np.arcsin(np.cos(np.radians(lmid))*np.sin(np.radians(lons[1]-lons[0])/2))*1000;dym=R*abs(np.radians(lats[min(y+1,len(lats)-1)]-lats[max(y-1,0)]))/2*1000
 # Source native physical aspect, approximate local spacing only.
 for j,(z,title) in enumerate([(r3,'R3'),(h,'R4')]):
  rgb=LightSource(azdeg=315,altdeg=38).shade(z[sy,sx].astype(float),cmap=plt.get_cmap('terrain'),vert_exag=1,dx=dxm,dy=max(dym,1),vmin=0,vmax=3500,blend_mode='overlay')[:,:,:3];rgb[~mm]=[.82,.89,.93];axes[i,j].imshow(rgb,aspect=max(.1,dym/dxm));axes[i,j].set_title(f"{q['id']} {title} 陰影拡大");axes[i,j].set_xticks([]);axes[i,j].set_yticks([])
 delta=np.ma.masked_where(~mm,(h.astype(float)-r3)[sy,sx]);im=axes[i,2].imshow(delta,cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-180,vcenter=0,vmax=180),aspect=max(.1,dym/dxm));axes[i,2].set_title('R4−R3標高差（m）');axes[i,2].set_xticks([]);axes[i,2].set_yticks([])
fig.suptitle('WORLD104｜同じ山地の局地陰影・起伏差（地形候補）',fontsize=18);fig.colorbar(im,ax=axes[:,2].tolist(),orientation='horizontal',shrink=.8,label='Elevation difference (m), colour clipped at ±180m');fig.savefig(O/'R4-relief-detail.png',dpi=150,facecolor='#f8fafb');plt.close(fig)
out={'status':'independent re-read geometry and illustrative saved-water-budget checks pass; real hydrology not verified','checks':checks,'original_input_hashes_unchanged':all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in r['inputs'].items()),'artifacts_sha256':{f:hashlib.sha256((O/f).read_bytes()).hexdigest() for f in ['build-r4.py','validate-r4.py','R4-review.json','R4-review.md','N08-R4-detail.npz','N12-R4-detail.npz','R4-terrain-comparison.png','R4-relief-detail.png','R4-drainage.png']}}
assert out['original_input_hashes_unchanged'];(O/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
