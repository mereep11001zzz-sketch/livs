"""Measure two distinct registration problems. Preserve occlusions and calibration points."""
import argparse, csv, hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage
from optic import DV,DESIGN,SOURCE,FULL_XY,reg,face_ref,vec,source_xy,face_cam,PUPILS,FACE_N
from cut import json_save,table

ORIG={'M01':(180,534,80),'F01':(535,828,131)}
REGIONS={'M01':[('shoulder',305,335),('waist',410,458),('elbow',410,440),
                ('wrist',524,544),('palms',568,601),('thigh',628,672),
                ('knee',700,733),('calf',758,810),('ankle',886,921),('foot',938,968)],
         'F01':[('shoulder',330,356),('waist',421,454),('elbow',443,474),
                ('wrist',536,554),('palms',575,598),('thigh',631,674),
                ('knee',705,738),('calf',767,812),('ankle',887,918),('foot',941,968)]}
def readj(p):return json.loads(p.read_text(encoding='utf8'))
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def trace_source(pid,delta=0):
    """Separate by fixed ROIs and colour contrast. Do not infer a missing surface from attire/hair."""
    im=np.asarray(Image.open(SOURCE).convert('RGB'),dtype=np.int16)[:1024]
    left,right,start=ORIG[pid]
    m=((im[:,:,0]-im[:,:,2]>36+delta)|(im.mean(2)<160-delta))
    m[:start]=False;m[981:]=False;m[:,:left]=False;m[:,right:]=False
    if pid=='M01':m[:145,457:]=False # the letter on the artwork
    # Ignore disconnected microfringes, keep holes between limbs and fingers.
    lab,n=ndimage.label(m,np.ones((3,3)))
    ix=1+np.argmax(np.bincount(lab.ravel())[1:])
    return lab==ix
def trace_render(pid,im):
    a=Image.open(im).convert('RGBA').getchannel('A').resize((1024,1024),Image.Resampling.LANCZOS)
    m=np.asarray(a)>127
    return ndimage.shift(m.astype(np.uint8),(0,int(FULL_XY[pid][0]-511.5)),order=0,mode='constant').astype(bool)
def runs(row):
    iv=np.where(np.diff(np.r_[False,row,False]))[0].reshape(-1,2)
    return np.array([[a,b-1] for a,b in iv if b-a>=3],float).reshape(-1,2)
def choose(r,kind,center):
    if not len(r):return []
    if kind=='shoulder':return [('outer',float(r[0,0]),float(r[-1,1]))]
    if kind=='waist':
        i=np.argmin(abs(r.mean(1)-center))
        if r[i,0]<=center<=r[i,1] and len(r)>=3:return [('center',*r[i])]
        return []
    if kind in ('wrist','palms','elbow'):
        if len(r)<3:return []
        return [('R',*r[0]),('L',*r[-1])]
    if len(r)==2:return [('R',*r[0]),('L',*r[-1])]
    return []
def iou(f,g):
    return float((f&g).sum()/max(1,(f|g).sum()))
def silhouette(pid,render,out):
    raw=trace_source(pid)
    edges=[trace_source(pid,delta) for delta in [-6,6]]
    model=trace_render(pid,render)
    start=285 if pid=='M01' else 327
    rowbands=dict(reference_outfit=(start,976),exposed_lower_legs_and_feet=(650,976),
                  arm_waist_band=(395,522),hands_pelvis=(540,632))
    records=[]
    for kind,a,b in REGIONS[pid]:
        per={}
        for y in range(a,b+1):
            for label,mask in [('source',raw),('model',model),('low',edges[0]),('high',edges[1])]:
                runs_here=choose(runs(mask[y]),kind,FULL_XY[pid][0])
                for side,l,r in runs_here:
                    per.setdefault((side,y),{})[label]=np.array([l,r])
        for (side,y),meas in sorted(per.items()):
            records.append(dict(person=pid,zone=kind,side=side,y_px=y,
                                **{k+'_'+c+'_px':v for k in ['source','model','low','high']
                                  for c,v in zip(('x0','x1'),meas.get(k,['','']))}))
    out.mkdir(exist_ok=True)
    table(out/'silhouette-rows.csv',records)
    bands=[]
    for kind,a,b in REGIONS[pid]:
        for side in sorted({r['side'] for r in records if r['zone']==kind}):
            m=[r for r in records if r['zone']==kind and r['side']==side]
            q=[r for r in m if r['model_x0_px']!='' and r['source_x0_px']!='']
            def mid(name):return np.median([[r[name+'_x0_px'],r[name+'_x1_px']] for r in q],0)
            if q:
                x,y=mid('source'),mid('model')
                refw=float(x[1]-x[0]+1);w=float(y[1]-y[0]+1)
            else:x=y=['',''];w=refw=''
            bands.append(dict(person=pid,zone=kind,side=side,y0=a,y1=b,matched_rows=len(q),attempted=b-a+1,
                              ref_left=x[0],ref_right=x[1],model_left=y[0],model_right=y[1],
                              ref_width_px=refw,model_width_px=w,width_delta_px=w-refw if q else '',
                              left_delta_px=y[0]-x[0] if q else '',right_delta_px=y[1]-x[1] if q else ''))
    table(out/'silhouette-bands.csv',bands)
    tabledata={}
    for key,(y0,y1) in rowbands.items():
        m=model[y0:y1]
        band=raw[y0:y1]
        edge1=band^ndimage.binary_erosion(band)
        edge2=m^ndimage.binary_erosion(m)
        dist=np.r_[ndimage.distance_transform_edt(~edge1)[edge2],ndimage.distance_transform_edt(~edge2)[edge1]]
        tabledata[key]=dict(y_incl_excl=[y0,y1],iou=iou(band,m),
          threshold_variants=[iou(m,e[y0:y1]) for e in edges],median_edge_px=float(np.median(dist)),
          p90_edge_px=float(np.quantile(dist,.9)))
    json_save(out/'silhouette.json',dict(person=pid,render_sha256=digest(render),bands=tabledata,
        camera='art_body',reference='hair and fitted suit; artwork is not an anatomical measurement',
        mask='R-B >36 or mean RGB <160; dominant 8-connected component within fixed ROI; both thresholds perturbed by 6'))
    for label,m in [('reference',raw),('projected',model)]:
        Image.fromarray(m).save(out/(label+'-mask.png'))
    return tabledata
def grid(im,out):
    """Navigation sheet for an independent human/visual read of the actual render at native pixels."""
    img=Image.open(im).convert('RGBA')
    base=Image.new('RGBA',img.size,'#eeeae3');base.alpha_composite(img)
    d=ImageDraw.Draw(base,'RGBA')
    font=ImageFont.truetype('DejaVuSans.ttf',12)
    for i in range(0,img.width,25):
        major=i%100==0
        color=(3,83,111,108 if major else 47)
        d.line([(0,i),(img.width,i)],fill=color)
        d.line([(i,0),(i,img.height)],fill=color)
        if i%50==0:
            for j in (5,img.width-34):
                d.text((j,i+1),str(i),font=font,fill='#14546c')
                d.text((i+1,j),str(i),font=font,fill='#14546c')
    base.convert('RGB').save(out)
def rowpairs():
    pairs={}
    for k in ('left','right'):
        pairs['eye_open_screen_'+k]=('upper_lid_screen_'+k,'lower_lid_screen_'+k)
        pairs['eye_fissure_screen_'+k]=('outer_canthus_screen_'+k,'inner_canthus_screen_'+k)
        pairs['ear_height_screen_'+k]=('ear_rim_top_screen_'+k,'ear_lobe_screen_'+k)
    for k,s in [('inner_canthi','inner_canthus'),('outer_canthi','outer_canthus'),('nose_width','nose_wing'),
                ('mouth_width','mouth_corner'),('cheek_width','cheek_outline'),('jaw_turn_width','jaw_turn')]:
        pairs[k]=(s+'_screen_left',s+'_screen_right')
    pairs['lip_height']=('lip_contact_mid','lower_lip_bottom')
    return pairs
def score_face(folder,image,readfile,out):
    meta=readj(folder/'readback.json')
    lm=readj(folder/'landmarks.json');pid=meta['person']
    cam=readj(folder/'cameras.json')['art_head']
    raw=readj(readfile)
    assert raw['render_sha256']==digest(image)
    n=Image.open(image).width
    assert n==raw['n']==cam['n']
    origin,_=reg(pid)
    xy={k:(vec(v)-(n-1)/2)*FACE_N/n+origin for k,v in raw['pixels'].items() if v is not None}
    ref=face_ref(pid);rows=[];vis=[];status={}
    for k,r in ref.items():
        if not r['x_px']:mask=r['visibility']
        elif k not in xy:mask='render_missing'
        elif k in PUPILS:mask='registration'
        else:mask='compared'
        status[mask]=status.get(mask,0)+1
        src=vec([r['x_px'],r['y_px']]) if r['x_px'] else None
        pt=lm['face'].get(k)
        predicted=source_xy(pid,cam,pt,True) if pt is not None else None
        q=xy.get(k)
        delta=q-src if q is not None and src is not None else None
        def show2(p):return ['',''] if p is None else np.round(p,3).tolist()
        dis=round(float(np.linalg.norm(delta)),3) if delta is not None else ''
        tolerance=float(r['uncertainty_px']) if r['uncertainty_px'] else None
        render_tol=raw.get('read_uncertainty_px',{}).get(k,raw['default_uncertainty_px'])*FACE_N/n if q is not None else None
        if mask=='compared':
            match=bool(max(abs(delta))<=tolerance+render_tol)
            vis.append((k,r['group'],dis,match))
        else:match=''
        rows.append(dict(person=pid,revision=meta['revision'],feature=k,group=r['group'],status=mask,visibility=r['visibility'],
                  source_x=r['x_px'],source_y=r['y_px'],source_read_px=r['uncertainty_px'],render_u=show2(q)[0],render_v=show2(q)[1],
                  render_read_px=round(render_tol,2) if render_tol is not None else '',du=show2(delta)[0],dv=show2(delta)[1],
                  distance_px=dis,within_read_interval=match,design_u=show2(predicted)[0],design_v=show2(predicted)[1],
                  design_to_read_px=round(float(np.linalg.norm(predicted-q)),3) if q is not None and predicted is not None else ''))
    table(out/'face.csv',rows)
    ratios=[]
    pup=np.linalg.norm(xy[PUPILS[0]]-xy[PUPILS[1]])
    with (DESIGN/'human-liv-face-identity-r04/metrics.csv').open() as f:
        for row in csv.DictReader(f):
            if row['person']!=pid:continue
            k=row['metric'];a,b=rowpairs()[k]
            u=np.linalg.norm(xy[a]-xy[b])/pup if a in xy and b in xy and row['ratio_to_pupil_spacing'] else None
            ratios.append({**row,'render_ratio':round(float(u),5) if u is not None else '',
                           'within_reference_range':bool(float(row['conservative_min'])<=u<=float(row['conservative_max'])) if u is not None else ''})
    table(out/'face-ratios.csv',ratios)
    trials=[]
    for y,p,d in [(0,0,1850),(0,0,1300),(0,0,2500),(-3,0,1850),(3,0,1850),(0,-3,1850),(0,3,1850)]:
        perturbed=face_cam(pid,lm,delta=y,tilt=p,d=d)
        for k,_,_,_ in vis:
            if lm['face'].get(k) is None:continue
            xyz=lm['face'][k]
            uv=source_xy(pid,perturbed,xyz,True)
            uv0=source_xy(pid,cam,xyz,True)
            trials.append(dict(yaw_deg=y,pitch_deg=p,distance_mm=d,feature=k,u=round(uv[0],4),v=round(uv[1],4),
                               movement_from_frozen_view_px=round(float(np.linalg.norm(uv-uv0)),4)))
    table(out/'lens-sensitivity.csv',trials)
    groups={}
    for k in ['all','eye','nose','mouth','contour']:
        vs=[q for q in vis if k=='all' or q[1]==k]
        if not vs:continue
        ds=[q[2] for q in vs]
        groups[k]=dict(count=len(ds),within_interval=sum(q[3] for q in vs),median_px=float(np.median(ds)),
                       max_px=max(ds),worst=vs[int(np.argmax(ds))][0],rmse_px=float(np.sqrt(np.mean(np.square(ds)))))
    summary=dict(person=pid,revision=meta['revision'],render_sha256=raw['render_sha256'],status=status,
        reference_units='face crop pixels',registered=list(PUPILS),groups=groups,
        outliers={q[0]:q[2] for q in vis if not q[3]},scope='visual read, per-axis reading ranges; not identity approval')
    json_save(out/'face-summary.json',summary)
    print(summary)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path);ap.add_argument('renders',type=Path)
    ap.add_argument('--grid',type=Path);ap.add_argument('--read',type=Path)
    args=ap.parse_args()
    pid=readj(args.folder/'readback.json')['person']
    out=args.folder/'comparison';out.mkdir(exist_ok=True)
    body=args.renders/'1-art_body.png';head=args.renders/'1-art_head.png'
    for im in (body,head):
        r=readj(im.with_suffix('.json'))
        assert r['study_sha256']==readj(args.folder/'readback.json')['blend_sha256'] and r['png_sha256']==digest(im)
    print(pid,silhouette(pid,body,out))
    if args.grid:grid(head,args.grid)
    if args.read:score_face(args.folder,head,args.read,out)
