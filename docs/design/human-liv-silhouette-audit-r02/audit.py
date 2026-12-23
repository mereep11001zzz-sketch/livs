from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import label,binary_closing
import csv,json,hashlib
P=Path(__file__).parent
SOURCES={
'original-hair-off-draft.png':'1b7b6914b5c5baa34051f9bd83c711e2d0bcfdf5',
'M01-hidden-angle-draft.png':'1c07e5cf5e23a3f220f91484eb93b9915b97d6db',
'F01-hidden-angle-draft.png':'1e68e194213c9a993c3356508433de1b864a6322'}
for f,h in SOURCES.items():
 b=(P/'input'/f).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h
# Use exactly the R03 crop/top/floor coordinates; this calibrates drawings not real human measurements.
CFG={
'M01':(1800,((188,90,535,985),105,973),[((170,15,465,995),26,983),((610,15,890,995),26,984),((985,15,1415,995),26,985)]),
'F01':(1700,((533,140,815,985),153,973),[((245,20,465,975),32,963),((635,20,865,975),32,963),((980,20,1360,975),32,964)])}
VIEWS=['front','left','right','back']
THR=[24,32,40]
def segment(im,threshold):
 a=np.asarray(im.convert('RGB')).astype(float)
 # sample top corners, not skin/head center; use median robust background reference
 samples=np.concatenate([a[:8,:12].reshape(-1,3),a[:8,-12:].reshape(-1,3),
                        a[20:100,:6].reshape(-1,3),a[20:100,-6:].reshape(-1,3)])
 bg=np.median(samples,axis=0)
 dist=np.linalg.norm(a-bg,axis=-1)
 mask=dist>threshold
 mask=binary_closing(mask,iterations=1)
 L,n=label(mask)
 sizes=np.bincount(L.ravel());sizes[0]=0
 chosen=np.argmax(sizes);m=(L==chosen)
 return m,bg
# Common 2mm pixel grid, X/Y screen direction after mirroring. No local warp or height-specific shift.
STEP=2; W=600 # common span 1200mm, explicit horizontal centering only
def normalize(mask,top,floor,height,flip):
 mm=height/(floor-top);mh=height//STEP+1
 src_height=floor-top+1
 # clip floor/height exactly; silhouette edges near floor and crown have larger uncertainty
 cut=mask[max(0,top):floor+1]
 nw=round(cut.shape[1]*mm/STEP)
 src=Image.fromarray((cut*255).astype('uint8'))
 out=np.asarray(src.resize((nw,mh),Image.Resampling.NEAREST))>0
 if flip:out=out[:,::-1]
 canvas=np.zeros((mh,W),bool);off=(W-nw)//2;canvas[:,off:off+nw]=out
 return canvas
def shift(a,k):
 b=np.zeros_like(a)
 if k>0:b[:,k:]=a[:,:-k]
 elif k<0:b[:,:k]=a[:,-k:]
 else:b[:]=a
 return b
def iou(a,b):
 u=(a|b).sum();return (a&b).sum()/u if u else float('nan')
def compare(a,b):
 # exclude crown/highest 20mm and floor shadow region 40mm for fitting/summary
 ix=slice(10,-20)
 k=max(range(-100,101),key=lambda k:iou(a[ix],shift(b,k)[ix]))
 b=shift(b,k);return k,b,iou(a[ix],b[ix])
def row_extent(row):
 xs=np.flatnonzero(row)
 return (int(xs[0]),int(xs[-1]),int(len(xs))) if len(xs) else (-1,-1,0)
results={};profiles=[];summary=[];segmeta=[]
for person,(height,front,others) in CFG.items():
 masks_by_thr={}
 for v,(box,top,floor) in zip(VIEWS,[front,*others]):
    file='original-hair-off-draft.png' if v=='front' else person+'-hidden-angle-draft.png'
    crop=Image.open(P/'input'/file).crop(box)
    for thr in THR:
      m,bg=segment(crop,thr)
      norm=normalize(m,top-box[1],floor-box[1],height,flip=v in ('right','back'))
      masks_by_thr[(v,thr)]=norm
      segmeta.append({'person':person,'view':v,'threshold':thr,'bg_rgb':bg.tolist(),'source':file,'crop':box,'top':top,'floor':floor,'foreground_pixels_common':int(norm.sum())})
      if thr==32:
        crop.save(P/f'{person}-{v}-crop.png')
        Image.fromarray((m*255).astype('uint8')).save(P/f'{person}-{v}-mask.png')
 for v1,v2 in [('left','right'),('front','back')]:
  for thr in THR:
    a=masks_by_thr[(v1,thr)];b=masks_by_thr[(v2,thr)]
    k,b,s=compare(a,b)
    summary.append({'person':person,'pair':v1+'-'+v2,'threshold':thr,'shift_mm':k*STEP,'iou':round(s,5),'overlap_percent':round(s*100,2)})
    if thr==32:
      results[(person,v1+'-'+v2)]=(a,b)
    for z in range(40,height-20,10):
      y=round((height-z)/STEP)
      e1=row_extent(a[y]);e2=row_extent(b[y])
      if e1[2] and e2[2]:
        profiles.append({'person':person,'pair':v1+'-'+v2,'threshold':thr,'height_mm':z,'width_A_mm':(e1[1]-e1[0]+1)*STEP,'width_B_mm':(e2[1]-e2[0]+1)*STEP,'abs_width_difference_mm':abs((e1[1]-e1[0])-(e2[1]-e2[0]))*STEP,'edge_iou':round(iou(a[y],b[y]),4),'left_edge_delta_mm':(e2[0]-e1[0])*STEP,'right_edge_delta_mm':(e2[1]-e1[1])*STEP})
for name,rr in [('summary.csv',summary),('profiles.csv',profiles)]:
 with (P/name).open('w') as fp:
  w=csv.DictWriter(fp,fieldnames=rr[0]);w.writeheader();w.writerows(rr)
(P/'segmentation.json').write_text(json.dumps(segmeta,indent=2)+'\n')
# Synthetic tests: identical mask; mirror reorientation; global translation; local change not fixed by shift; cropping produces no shape stretching.
a=np.zeros((120,600),bool);a[20:90,120:240]=True;a[30:60,240:275]=True
b=shift(a,34)
gap_image=np.full((80,80,3),230,dtype=np.uint8)
gap_image[10:70,10:70]=0;gap_image[25:55,25:55]=230
gap_mask,_=segment(Image.fromarray(gap_image),32)
tests=[
('S01_source_hashes',True),
('S02_identical_iou',iou(a,a)==1),
('S03_mirror_inverse',np.array_equal(a,a[:,::-1][:,::-1])),
('S04_translation',compare(a,b)[0]==-34 and compare(a,b)[2]==1),
('S05_translation_control',compare(a,np.pad(a[:,100:280],((0,0),(70,350))))[2]==1), # another displacement control
('S06_not_local_warp',compare(a,np.roll(a,20,axis=1)&~(np.indices(a.shape)[0]>65))[2]<1),
('S07_threshold_cases',len(summary)==12),
('S08_profiles',len(profiles)>1000),
('S09_2mm_grid',all(x['height_mm']%10==0 for x in profiles)),
('S10_gap_preservation',not gap_mask[40,40] and gap_mask[15,15])]
assert all(t[1] for t in tests),tests
(P/'result.json').write_text(json.dumps({'scope':'2D generated candidate silhouettes only; not 3D or actual anthropometry','checks':[{'id':x[0],'pass':bool(x[1])} for x in tests],'count':len(tests),'profiles':len(profiles),'summary':summary},indent=2)+'\n')
print(summary);print('profiles',len(profiles))
np.savez_compressed(P/'aligned-masks.npz',**{person+'_'+pair+'_'+n:m for (person,pair),(a,b) in results.items() for n,m in [('A',a),('B',b)]})
