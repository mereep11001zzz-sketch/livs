"""Read-only P0 contrasts. Normal changes explain visual observations, never score them."""
from pathlib import Path
import argparse
import numpy as np
from common import DOCS, require, save, load, file_sha, digest
from study import readback
from proof import cuts


def ring_turn(surface):
    mid=surface.mid
    wanted={tuple(sorted((i,j))):[] for i,j in zip(mid,np.roll(mid,-1))}
    require(len(wanted)==len(mid),'non-unique mid edges')
    for i,j,k in surface.f[np.isin(surface.f,mid).sum(1)==2]:
        n=np.cross(surface.v[j]-surface.v[i],surface.v[k]-surface.v[i])
        for a,b in ((i,j),(j,k),(k,i)):
            key=(min(a,b),max(a,b))
            if key in wanted:
                wanted[key].append(n/np.linalg.norm(n))
    require(all(len(pair)==2 for pair in wanted.values()),'incomplete mid ring')
    ns=np.array(list(wanted.values()))
    angles=np.rad2deg(np.arccos(np.clip(np.einsum('ij,ij->i',ns[:,0],ns[:,1]),-1,1)))
    return dict(edges=len(angles),median_deg=np.median(angles),max_deg=np.max(angles),
                min_deg=np.min(angles))


def stations(a,key,levels,reference):
    """At a non-vertex height use exact edge-plane intersections including both branches."""
    v=a[key+'_3_v']
    f=np.vstack([a[key+'_3_f'],a[key+'_3_cap']])
    z0,z1=v[:,2].min(),v[:,2].max()
    out=[]
    for t in levels:
        z=z0+(z1-z0)*t
        if np.any(v[:,2]==z):
            z+=1e-12
        section=list(cuts(v,f,2,z))
        area=0.
        for curve in section:
            x,y=curve[:,:2].T
            area+=.5*abs(x@np.roll(y,-1)-y@np.roll(x,-1))
        span=np.ptp(np.vstack(section)[:,:2],axis=0)
        exact=np.interp((z-z0)/(z1-z0),[0,.5,1],reference)
        out.append(dict(t=t,z_m=z,loops=len(section),width_depth_mm=span*1000,
                        area_m2=area,linear_target_m2=exact,area_delta_m2=area-exact))
    return out


def diagnostic(folder):
    spec,g,solids,a=readback(folder)
    r=load(folder/'measure.json')
    contacts=load(folder/'contact.json')
    require(not r['failures'] and r['geometry_sha']==g['geometry_sha'],'numeric evidence')
    require(contacts['passed'] and contacts['geometry_sha256']==file_sha(folder/'geometry.npz'),
            'collision evidence')
    require(digest(r)==load(folder/'measurement-time.json')['normalized'],'metrology mismatch')
    require(load(folder/'render.json')==load(folder/'reload.json'),'reopen mismatch')
    single=r['sections']['pelvis']
    mid=single['mid']['analytic_area_m2']
    ref=[.044,mid,.05]
    thorax=[.047,r['sections']['thorax']['mid']['analytic_area_m2'],.018]
    witness=stations(a,'thorax',[.90625],thorax)[0]
    ratio=1.45+(.90625-.5)*2*(1.-1.45)
    witness['linear_width_mm']=1000*np.sqrt(4*ratio*witness['linear_target_m2']/np.pi)
    witness['delta_width_mm']=witness['width_depth_mm'][0]-witness['linear_width_mm']
    return a,g,dict(geometry=g['geometry_sha'],cameras=digest(load(folder/'render.json')['cameras']),
        actual=r['whole'],full_difference=r['difference'],mass_residual_kg=r['whole']['mass_kg']-70,
        pelvis_mid=ring_turn(solids['pelvis'][3][0]),
        hip_R_deg_median_max=r['interfaces']['hip.R']['normal_turn_deg_median_max'],
        waist_deg_median_max=r['interfaces']['pelvis_waist']['normal_turn_deg_median_max'],
        pelvic_mid_mm=single['mid']['width_depth_m'][0]*1000,
        pelvis_area_reference_m2=ref,linear_slopes_m2_per_m=[(mid-ref[0])/.065,(ref[2]-mid)/.065],
        measured_pelvis=stations(a,'pelvis',[.01,.125,.25,.375,.5,.625,.75,.875,.99],ref),
        measured_thorax=witness,maximum_section_error_mm=1e3*max(s['max_error_m'] for p in
                                         r['sections'].values() for s in p.values()),
        smallest_x_gap_bound_mm=r['thigh_x_gap_lower_bound_m']*1000)


def main(path,report=None):
    data={}
    reference=None
    for code,method in [('K','direct'),('M','field-local'),('V','field')]:
        a,g,result=diagnostic(DOCS/'stage1'/method)
        if reference is None:
            reference,graph=a,g
        elif code=='M':
            fixed=[k for k in a if not k.startswith(('exterior_','pelvis_')) and k!='revision']
            require(all(np.array_equal(a[k],reference[k]) for k in fixed),'changed non-pelvic shape')
            for key in ['input_sha','units','axes','parts','joints','density_kg_m3','seed','interfaces']:
                require(g[key]==graph[key],'changed '+key)
            cuts_fixed=[k for k in a if k.startswith('pelvis_') and ('_port_' in k or k.endswith('_mid'))]
            for k in cuts_fixed:
                v=k[:len('pelvis_0_')]+'v'
                start=0 if k.endswith('_mid') else 1
                require(np.array_equal(a[v][a[k][start:]],reference[v][reference[k][start:]]),
                        'changed reference ring')
            result.update(nonpelvic_arrays=len(fixed)-1,equal_part_list='parts' in fixed,equal_pelvic_cut_arrays=len(cuts_fixed))
        require(g['input_sha']==graph['input_sha'],'different case')
        if data:
            require(result['cameras']==data['K']['cameras'],'different cameras')
        data[code]=result
        print(code,result['pelvis_mid'],result['hip_R_deg_median_max'],result['measured_thorax']['delta_width_mm'])
    if report is not None:
        summary(report,data)
    save(path,dict(input_sha=graph['input_sha'],notes='Observed dihedrals at actual shared mesh edges. No additional cutoffs.',
                   records=data))


def summary(path,data):
    """Only published images are required. Identical framing in each column."""
    from PIL import Image, ImageDraw
    from proof import BG, GREEN, MUTED, WHITE, label, write, LAYERS
    review=DOCS/'stage1/review'
    require((review/'matched-visual.md').exists(),'independent review first')
    hashes=load(review/'matched-key.json')['plates']
    im=Image.new('RGB',(964,1330),BG)
    d=ImageDraw.Draw(im)
    label(im,26,35,'LIVS    /    G2a     •     P0',24,GREEN)
    label(im,936,35,'人工形状    /    静止・等倍率',22,MUTED,'rm')
    label(im,24,90,'骨盤から脚へのつながり',41)
    label(im,938,92,'外観不合格',33,'#ffb79c','rm')
    d.line((24,137,940,137),fill='#416272',width=2)
    for x,code,title in [(24,'K','共有断面'),(492,'M','局所再構成')]:
        label(im,x+224,176,code+'   '+title,30,WHITE,'mm')
        def get(name):
            require(file_sha(review/name)==hashes[name],'plate mismatch')
            return Image.open(review/name).convert('RGB')
        with get(code+'-local.jpg') as local:
            # Identical scale and crop of the front and reverse oblique.
            im.paste(local.crop((19,160,467,391)),(x,210))
            im.paste(local.crop((931,160,1379,391)),(x,497))
        with get(code+'-cuts.png') as cut:
            im.paste(cut.crop((616,128,940,363)).resize((448,325),Image.Resampling.LANCZOS),(x,783))
    label(im,482,465,'正面    /    骨盤中央の横の稜線',24,MUTED,'mm')
    label(im,482,752,'背面斜め・別照明    /    大腿外側のくびれ',24,MUTED,'mm')
    label(im,482,1135,'前額断   Y ≈ 0 mm     /     各図の線は 50 mm',23,MUTED,'mm')
    for i,(name,color) in enumerate(zip(['骨','その他','筋','脂肪'],LAYERS)):
        x=200+i*154
        d.rectangle((x,1171,x+22,1193),fill=color)
        label(im,x+32,1182,name,22)
    a,b=[data[c]['hip_R_deg_median_max'][1] for c in ('K','M')]
    label(im,482,1236,f'右股の最大法線角   {a:.2f}°  →  {b:.2f}°',30,GREEN,'mm')
    label(im,482,1289,'股中央は丸くなったが、両案とも脚の付け根に段差が残る。',27,WHITE,'mm')
    write(path,im)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path',type=Path)
    ap.add_argument('--report',type=Path)
    main(**vars(ap.parse_args()))
