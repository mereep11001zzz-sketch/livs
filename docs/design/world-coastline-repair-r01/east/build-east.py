import json,hashlib,heapq,math,ast,subprocess,os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
O=Path(os.getenv('W106_EAST_OUT','/tmp/livs-w106-east'));S=Path(os.getenv('W106_SOURCE','/tmp/livs-w106-source'));C=Path(os.getenv('LIVS_PROJECT_DESIGN','/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design'))
REV='c11911dcc15f64ff192bb79a0d021e8840790541';H,W=1500,3000;R=1250.;A=4*np.pi*R*R/(H*W)
sha=lambda b:hashlib.sha256(b).hexdigest(); hsh=lambda a:sha(a.tobytes())
def gitblob(file):
 b=file.read_bytes();return hashlib.sha1(f'blob {len(b)}\x00'.encode()+b).hexdigest()
atlasfile=C/'world-minashiro-r01/effective-atlas-candidate.npz';atlas=np.load(atlasfile)['territorial_index'];r=json.load(open(C/'world-borders-r01/atlas-review.json'));ids=r['id_grid_index'];code=r['reference_coverage']['codes'];ix={k:i for i,k in enumerate(code)}
assert hsh(atlas)==json.load(open(C/'world-minashiro-r01/island-review.json'))['candidate_hashes']['atlas']
p=np.load(S/'effective-physical.npz');L=p['landmask'];sea=p['oceanmask'];assert L.shape==(H,W);assert not np.any(L&sea);assert hsh(L)==json.load(open(C/'world-minashiro-r01/island-review.json'))['candidate_hashes']['land'];assert np.array_equal(L,atlas>0)
assert gitblob(O/'hubs-fixed.json')=='6bf74cb5542920ef57afac99a07562f18de91592';assert gitblob(O/'landgeo-fixed.json')=='04811d72fff2701ec67587e30ad8942675b511e3'
hubs=json.load(open(O/'hubs-fixed.json'));assert len(hubs)==397
for j in hubs:assert atlas.ravel()[int(j['cell_id'])]==ids.index(j['country_id']) and L.ravel()[int(j['cell_id'])]
ref=np.load(S/'reference-raster.npz');assert hsh(ref['source_warped_core'])==r['source_core_hash'] and hsh(ref['source_filled_same_land'])==r['source_filled_hash']
# Original R03 authored land mask reconstruction only in local source geometry; no whole-world new coastal model.
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
im=Image.new('L',(W,H),0);draw=ImageDraw.Draw(im)
lg=json.load(open(O/'landgeo-fixed.json'))
for f in lg['features']:
 for i,q in enumerate(f['geometry']['coordinates']):draw.polygon([xy(*t) for t in q],fill=1 if i==0 else 0)
earth=np.asarray(im,dtype=bool).copy()
tree=ast.parse((S/'earth-hybrid.py').read_text());cutpoints=None
for v in tree.body:
 if isinstance(v,ast.Assign) and len(v.targets)==1 and isinstance(v.targets[0],ast.Name) and v.targets[0].id=='suez_cut':cutpoints=ast.literal_eval(v.value)
assert cutpoints
im=Image.new('L',(W,H),0);ImageDraw.Draw(im).polygon([xy(*t) for t in cutpoints],fill=1);cut_src=np.asarray(im,dtype=bool)
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
cut=cut_src[sy,sx];ew=earth[sy,sx];warped=ref['source'][sy,sx];cy,cx=np.where(cut)
y0,y1=int(cy.min()-18),int(cy.max()+19);x0,x1=int(cx.min()-18),int(cx.max()+19);rows=np.arange(y0,y1);cols=np.arange(x0,x1);sl=(slice(y0,y1),slice(x0,x1));Y,X=np.meshgrid(rows,cols,indexing='ij');shape=Y.shape
ol=L[sl];oo=sea[sl];ew=ew[sl];ct=cut[sl];w=warped[sl];asub=atlas[sl]
assert not np.any(ct&ol) and np.all(oo[ct]); restore_raw=ew&ct&oo
protect=np.zeros(shape,bool)
for h in hubs:
 y,x=divmod(int(h['cell_id']),W)
 if y0<=y<y1 and x0<=x<x1:protect[y-y0,x-x0]=True
# Source-frame local Mediterranean and Red Sea endpoints. Ocean centre must fit 5×5 and be actual current marine and outside original Earth land.
safe5=ndi.binary_erosion(oo,structure=np.ones((5,5),bool))&ndi.binary_dilation(ct,iterations=12)
def endpoint(lon,lat):
 xx,yy=xy(lon,lat);d=(sy[sl]-yy)**2+(sx[sl]-xx)**2;allowed=safe5&~ew;assert allowed.any();return tuple(map(int,np.unravel_index(np.argmin(np.where(allowed,d,np.inf)),shape)))
north=endpoint(32.3,32.4);south=endpoint(34.2,27.3);assert north!=south
def loc(a):
 y,x=a;iy,ix=Y[y,x],X[y,x];return {'cell_id':int(iy*W+ix),'row':int(iy),'col':int(ix),'lon':float((ix+.5)*360/W-180),'lat':float(np.degrees(np.arcsin(1-2*(iy+.5)/H))),'source_frame_lon':float(sx[iy,ix]/W*360-180),'source_frame_lat':float(np.degrees(np.arcsin(1-2*sy[iy,ix]/H)))}
# Corridor routing restricted to local cut vicinity and original actual sea; no existing land may become water.
priority_codes=['ISR','PSX','LBN','JOR','SYR']
def path_route(allowed,weight,start,end):
 H,W=allowed.shape; vals=np.full(H*W,np.inf); par=np.full(H*W,-1,np.int32); si=start[0]*W+start[1];ei=end[0]*W+end[1];assert allowed[start] and allowed[end]
 vals[si]=0;heap=[(0.,si)]
 while heap:
  d,k=heapq.heappop(heap)
  if d!=vals[k]:continue
  if k==ei:break
  y,x=divmod(k,W)
  for j in ([k-W] if y else [])+([k+W] if y<H-1 else [])+([k-1] if x else [])+([k+1] if x<W-1 else []):
   if not allowed.ravel()[j]:continue
   q=d+.5*(weight.ravel()[k]+weight.ravel()[j])
   if q<vals[j]:vals[j]=q;par[j]=k;heapq.heappush(heap,(q,j))
 if not np.isfinite(vals[ei]):return None
 route=[ei]
 while route[-1]!=si:route.append(int(par[route[-1]]))
 route=np.array(route[::-1]);return np.column_stack(np.divmod(route,W))
def actual_marine_path(localO,width):
 if width: allowed=ndi.binary_erosion(localO,structure=np.ones((2*width+1,2*width+1),bool))
 else:allowed=localO.copy()
 allowed &= ndi.binary_dilation(ct,iterations=12)
 return path_route(allowed,np.ones(shape),north,south)
def connected_restore(add):
 labels,n=ndi.label(ol|add); existing=np.unique(labels[ol]); keep=np.isin(labels,existing[existing>0]);return add&keep
# Exact territory-only W105 best translation as a separate comparison, no assignments.
mB={}
for k in ['ISR','PSX','LBN','JOR','SYR']:
 mB[k]=np.roll(warped==ix[k],20,axis=1)[sl]
# A: restore whole source land clipped by Suez, retain narrow 3×3 diagnostic ocean corridor.
# C: restore eastern reference neighbors plus four-cell buffer (still original source land), retain broader 5×5.
cand_restore={'A':restore_raw.copy(),'C':restore_raw&ndi.binary_dilation(np.isin(w,[ix[k] for k in priority_codes]),iterations=4)}
def corridor_and_land(name,desired,width):
 # Penalty on newly-restored reference land, priority ISR/PSX, and its buffer; route costs physical restoration forgone.
 available=ndi.binary_erosion(oo,structure=np.ones((2*width+1,2*width+1),bool))&ndi.binary_dilation(ct,iterations=12)
 high=np.isin(w,[ix['ISR'],ix['PSX']]); costs=1+ndi.uniform_filter(desired.astype(float),size=2*width+1)*18+ndi.maximum_filter((desired&high).astype(float),size=2*width+1)*170
 route=path_route(available,costs,north,south);assert route is not None
 line=np.zeros(shape,bool);line[tuple(route.T)]=True;buffer=ndi.binary_dilation(line,structure=np.ones((2*width+1,2*width+1),bool));assert np.all(oo[buffer]);add=desired&~buffer;add=connected_restore(add)
 return ol|add,oo&~add,buffer,route
# Fixed old transport path geometry; identify candidate impacts, not operational voyage.
seas=json.load(open(C/'world-transport-r01/sea-corridors.json'));ports=json.load(open(C/'world-transport-r01/transport-terminals.json'))
def expand(turns):
 a=[]
 for i,j in zip(turns,turns[1:]):
  y,x=divmod(i,W);z,t=divmod(j,W);dy=z-y;dx=(t-x+W//2)%W-W//2
  assert dy==0 or dx==0; n=abs(dx)+abs(dy); b=[(y+k*int(np.sign(dy)))*W+(x+k*int(np.sign(dx)))%W for k in range(n+1)]
  if a:assert a[-1]==b[0];a.extend(b[1:])
  else:a.extend(b)
 return a or [turns[0]]
sea_paths={q['id']:np.array(expand(q['path_turn_cells']),np.int64) for q in seas}
# Verify original separation of shores in this local region. Full land 4-neighbour components also checked.
left_candidates=ol&(sx[sl]/W*360-180<30.3)&(sy[sl]>0);right_candidates=ol&(sx[sl]/W*360-180>36.8)
def nearest_land(lo,la,mask):
 x,y=xy(lo,la);d=(sx[sl]-x)**2+(sy[sl]-y)**2;return tuple(map(int,np.unravel_index(np.argmin(np.where(mask,d,np.inf)),shape)))
west=nearest_land(28.7,28.7,left_candidates);east=nearest_land(37.6,30.8,right_candidates)
def land_connected(a,b,land):
 lab,_=ndi.label(land);iy,ix=a; jy,jx=b;return bool(lab[iy,ix]!=0 and lab[iy,ix]==lab[jy,jx])
global_west=(west[0]+y0,west[1]+x0);global_east=(east[0]+y0,east[1]+x0);baseline_conn=land_connected(global_west,global_east,L)
assert baseline_conn==False
variants={};variants['A']=corridor_and_land('A',cand_restore['A'],1)
br=actual_marine_path(oo,2);assert br is not None;bm=np.zeros(shape,bool);bm[tuple(br.T)]=True;variants['B']=(ol.copy(),oo.copy(),ndi.binary_dilation(bm,structure=np.ones((5,5),bool)),br)
variants['C']=corridor_and_land('C',cand_restore['C'],2)
report=[]; names={'A':'原地形局地回復＋3セル航路','B':'陸海不変・領域再配置比較（未配分）','C':'東側優先の部分回復＋5セル航路'}
for name in ['A','B','C']:
 land,ocean,corr,route=variants[name];add=land&~ol;rem=ol&~land
 assert not rem.any() and np.array_equal(land[protect],ol[protect]);assert np.all(~(land&ocean));assert np.array_equal(ocean,oo&~add);assert not np.any(add&~restore_raw)
 # Maritime connectivity verified against actual output grid, with 3/5-cell clearance proxy, not bathymetry.
 path1=actual_marine_path(ocean,0);path3=actual_marine_path(ocean,1);path5=actual_marine_path(ocean,2)
 assert path1 is not None and path3 is not None
 if name in ['B','C']:assert path5 is not None
 total=L.copy();total[sl]=land;assert np.array_equal(total[~np.pad(np.ones(shape,bool),((y0,H-y1),(x0,W-x1)),constant_values=False)],L[~np.pad(np.ones(shape,bool),((y0,H-y1),(x0,W-x1)),constant_values=False)])
 assert land_connected(global_west,global_east,total)==baseline_conn
 # Existing country IDs unchanged (no assignment); potential new reference affiliation counted separately.
 changed_ids={ids[int(i)]:int(c) for i,c in zip(*np.unique(asub[add|rem],return_counts=True))}
 assert not any(k!='OCEAN' for k in changed_ids)
 affected_refs={code[i]:int(c) for i,c in zip(*np.unique(w[add],return_counts=True))}
 # New land cannot be called assigned; map geometric overlap before and after.
 coverage={}
 for c in ['ISR','PSX','LBN','JOR','SYR','EGY']:
  mask=(w==ix[c]) if name!='B' else (mB[c] if c in mB else w==ix[c]);origmask=(w==ix[c]);origglobal=int((warped==ix[c]).sum())
  # local per-code restoration and global combined existing overlap on original alignment.
  global_old=int(((warped==ix[c])&L).sum());new=int((add&origmask).sum())
  conf={ids[int(i)]:int(v) for i,v in zip(*np.unique(asub[mask&land],return_counts=True))}
  coverage[c]={'reference_warped_global_cells':origglobal,'original_alignment_before_global_overlap':global_old,'original_alignment_after_global_overlap':global_old+new,'new_land_with_original_reference_cells':new,'comparison_outline_local_cells':int(mask.sum()),'comparison_outline_local_land_overlap':int((mask&land).sum()),'occupied_or_ocean_ID_overlap_not_assignment':conf}
 flatadd=np.flatnonzero(add);globalcells=(flatadd//shape[1]+y0)*W+flatadd%shape[1]+x0; sea_imp=[{'id':k,'new_land_path_cells':int(np.isin(val,globalcells).sum())} for k,val in sea_paths.items() if np.isin(val,globalcells).any()]
 port_imp=[{'hub_id':q['hub_id'],'port_ocean_cell':q['port_ocean_cell']} for q in ports if q.get('port_ocean_cell') is not None and int(q['port_ocean_cell']) in set(globalcells.tolist())]
 # Adjacent current territories: new shoreline contact spans and local reference conflicts.
 touched=ndi.binary_dilation(add)&ol; touched_ids={ids[int(i)]:int(v) for i,v in zip(*np.unique(asub[touched],return_counts=True))}
 local_hubs=[h['hub_id'] for h in hubs if y0<=int(h['cell_id'])//W<y1 and x0<=int(h['cell_id'])%W<x1]
 npz=O/f'east-{name}-'+Path('') if False else O/({'A':'east-A-coast.npz','B':'east-B-reanchor.npz','C':'east-C-hybrid.npz'}[name])
 np.savez_compressed(npz,rows=rows,cols=cols,land=land,original_land=ol,ocean=ocean,original_ocean=oo,changed_mask=add|rem,added_land=add,removed_land=rem,reference_code_index=w.astype(np.uint16),diagnostic_ocean_corridor=corr,diagnostic_route_local_yx=route.astype(np.int16),old_territory_index=asub,proposal_reference_code_index=np.where(mB['ISR'],ix['ISR'],np.where(mB['PSX'],ix['PSX'],0)).astype(np.uint16) if name=='B' else np.zeros(shape,np.uint16))
 report.append({'variant':name,'description':names[name],'patch':npz.name,'patch_sha256':sha(npz.read_bytes()),'local_shape':list(shape),'added_land_cells':int(add.sum()),'removed_land_cells':int(rem.sum()),'land_area_delta_km2':float((add.sum()-rem.sum())*A),'unassigned_added_land_cells':int(add.sum()),'existing_ID_cells_changed':0,'old_ID_values_at_changed_cells':changed_ids,'adjacent_existing_territories':touched_ids,'new_land_reference_code_counts':affected_refs,'existing_hubs_protected_count':len(hubs),'local_existing_hub_count':len(local_hubs),'local_hubs':local_hubs,'hub_positions_changed':0,'old_sea_route_candidates_intersecting_added_land':sea_imp,'old_selected_port_ocean_cells_new_land':port_imp,'marine_basin_connection_local_4_neighbor':True,'route_3x3_clearance_pass':path3 is not None,'route_5x5_clearance_pass':path5 is not None,'endpoint_north':loc(north),'endpoint_south':loc(south),'route_4_neighbor_count':len(path1),'route_3_clearance_count':len(path3),'route_5_clearance_count':len(path5) if path5 is not None else None,'existing_separate_mainland_4_neighbor_preserved':True,'comparison_ref_coverage':coverage,'source_code_reanchor_not_assignment':name=='B','candidate_new_elevation_or_depth_known':False,'source_effective_land_decoded_sha':hsh(L),'source_effective_ocean_decoded_sha':hsh(sea)})
 print(name,'add',int(add.sum()),'sea routes',len(sea_imp),'port',len(port_imp),'3/5',path3 is not None,path5 is not None,'global',baseline_conn,'coverage',[(c,v['new_land_with_original_reference_cells']) for c,v in coverage.items()])
# Candidate selection is an engineering recommendation only, not adoption.
doc={'status':'WORLD106 East comparison only; no territory assignment or coastline adoption','fixed_commit':REV,'source_sha256':{str(k):sha(k.read_bytes()) for k in [S/'effective-physical.npz',S/'reference-raster.npz',S/'earth-hybrid.py',O/'hubs-fixed.json',O/'landgeo-fixed.json',atlasfile,C/'world-transport-r01/sea-corridors.json',C/'world-transport-r01/transport-terminals.json']},'rows_inclusive':[int(rows[0]),int(rows[-1])],'cols_inclusive':[int(cols[0]),int(cols[-1])],'cell_area_km2':A,'baseline_cut_cells':int(ct.sum()),'original_source_land_restorable_cells_before_corridor':int(restore_raw.sum()),'source_core_decoded_sha':r['source_core_hash'],'source_filled_decoded_sha':r['source_filled_hash'],'source_effective_land_decoded_sha':hsh(L),'source_effective_ocean_decoded_sha':hsh(sea),'baseline_separate_mainlands_4_neighbor':not baseline_conn,'variants':report,'limits':['No political territory assigned or new country count changed; newly restored land remains unassigned','Maritime route 4-neighbour and corridor clearance 3×3 / 5×5 are grid connectivity only; depth, currents, vessel width and actual infrastructure unverified','New land has no authoritative elevation, soil, climate, hydrology, habitat or settlement state; downstream recompute required','B translation overlaps existing territory, no assignment; preserving old IDs mandatory','Reference shapes are geometry analogies only, not political boundaries']}
(O/'east-review.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
md=['# WORLD106 東地中海・スエズ局地候補比較（未採用）','','元W105はR03スエズ作者cutでISR参照185セル中184セル、PSX47セルすべてを消失。固定W105原本を保持し、元陸海マスクのうち該当地域のみ実際の候補パッチを生成した。参照名・ポリゴンは地理的な照合だけで政治的領域を意味しない。','','|候補|新規陸セル|面積増 km²|海路4近傍|3×3/5×5通路|旧海路候補との重複|港海セル影響|','|---|---:|---:|---|---|---:|---:|']
for d in report:md.append(f"| {d['variant']} {d['description']} | {d['added_land_cells']:,} | {d['land_area_delta_km2']:,.1f} | 接続 | {d['route_3x3_clearance_pass']}/{d['route_5x5_clearance_pass']} | {len(d['old_sea_route_candidates_intersecting_added_land'])} | {len(d['old_selected_port_ocean_cells_new_land'])} |")
md+=['','## 元参照との重なり（全世界の原整列；追加された陸セルは未割当）','','| 地理参照 | 元の変換参照セル | 元陸重なり | A追加 | C追加 |','|---|---:|---:|---:|---:|']
for code0 in ['ISR','PSX','LBN','JOR','SYR','EGY']:
 a0=report[0]['comparison_ref_coverage'][code0];c0=report[2]['comparison_ref_coverage'][code0];md.append(f"| {code0} | {a0['reference_warped_global_cells']} | {a0['original_alignment_before_global_overlap']} | {a0['new_land_with_original_reference_cells']} | {c0['new_land_with_original_reference_cells']} |")
md+=['','Bは原陸海変化0。ISR/PSXの東20セル移動比較により既存領域との重複を確認するのみ。実際の境界案・領域移し替えではない。','','## 守ったもの','- 全397現W105ハブの元位置・原領域ID・陸セルを維持。現陸地消失0、既存ID変更0。追加陸地にはID未割当。','- 元の大陸陸路分離を全球4近傍接続で保持。海路は局地北/南端口間、実候補海マスク上の4近傍接続を確認。3×3/5×5は格子上の通路証明のみ（水深・実航行ではない）。','- 旧航路候補・港海位置との交差は下流の再検証対象。勝手に修正しない。','','## 不足・採用前条件']+['- '+x for x in doc['limits']]
md+=['','patch NPZ: rows/colsは連続した全世界グリッド添字、landは局地候補boolean array、original_land・added_land・removed_land・ocean・reference_code_index・old_territory_indexは監査用。局地外は未変更。']
(O/'README.md').write_text('\n'.join(md)+'\n')
# Maps share crop and actual source water, no political boundary drawn as new data.
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name();fig,axs=plt.subplots(1,4,figsize=(17,7),layout='constrained')
for ax,name in zip(axs,['original','A','B','C']):
 land,ocean,corr,route=(ol,oo,np.zeros(shape,bool),br) if name=='original' else variants[name]
 arr=np.full(shape+(3,),[.78,.87,.92]);arr[~ocean&~land]=[.61,.78,.83];arr[land]=[.73,.76,.65];arr[land&~ol]=[.36,.61,.40];arr[corr&~land]=[.23,.63,.82]
 for k,col0 in [('ISR',[.86,.30,.23]),('PSX',[.65,.32,.73])]:
  mask=(w==ix[k]) if name!='B' else mB[k]; boundary=mask&~ndi.binary_erosion(mask);arr[boundary]=col0
 ax.imshow(arr,origin='upper',interpolation='nearest');ax.set_title('元地形' if name=='original' else name+' '+names[name]);ax.set_xticks([]);ax.set_yticks([])
 for pt,c0 in [(north,'#14394d'),(south,'#14394d')]:ax.scatter(pt[1],pt[0],c=c0,s=25,edgecolors='white',linewidths=.7)
 if name!='original':ax.plot(route[:,1],route[:,0],color='#174665',linewidth=.8)
 if name=='B':ax.text(.02,.02,'参照移動・未割当',transform=ax.transAxes,color='#142d3c',bbox=dict(fc='white',ec='none'))
fig.suptitle('WORLD106｜東地中海・スエズ局地の3比較（未採用・境界変更なし）',fontsize=17)
fig.legend(handles=[Patch(color=v,label=k) for k,v in [('元陸地',[.73,.76,.65]),('新規陸候補',[.36,.61,.40]),('海路診断幅',[.23,.63,.82]),('ISR地理参照輪郭',[.86,.30,.23]),('PSX地理参照輪郭',[.65,.32,.73])]],loc='lower center',ncol=5)
fig.savefig(O/'east-comparison.png',dpi=150,facecolor='#f8fafb');plt.close(fig)
print('done')
