"""Link the 15 section requirements to geometry, external measurements and uncertainty."""
from pathlib import Path
import json, sys, csv
import numpy as np
from cut import inside,table,json_save,plane,bounds,unit,Mesh
from measure import loadmesh
from optic import DESIGN,vec,PUPILS
from checkpoint import profiles

def rows(name):
    with (DESIGN/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def read(p):return json.loads(p.read_text(encoding='utf8'))
CP={
'CP01':('H01 H02 S00 C00','頭頂・外面の矢状・冠状断面。頭蓋内の配置点','骨厚、髄膜、脳の体積、頭皮の実層'),
'CP02':('H04 H06 H08 H10 H12 S_eye_R S_eye_L S_ear_R S_ear_L S_tm_R S_tm_L','両眼、鼻唇・顎と耳周りの実輪郭、下顎の案','眼窩の骨壁、眼瞼接触、耳道、歯列、発話・瞬目・顎の軌道'),
'CP03':('H15 H16 N_axis S00','首の横断面、首軸、気道と食道の別経路','椎骨ごとの断面・神経・嚥下'),
'CP04':('T01 T02 T03 UA0_R UA0_L','立位とAの肩接続、鎖骨と肩甲骨経路','関節唇、鎖骨・肩甲骨の随伴運動、付着面'),
'CP05':('T04 T05 T06','複数の胸郭高での体表、12対の肋骨経路案と心肺の配置点','肋間筋・肺容積・胸部組織の分割と呼吸'),
'CP06':('T06 T07 S00','胸腹移行断面、横隔膜の左右で異なる検討点','ドーム形状、肺底と臓器の接触、呼吸変化'),
'CP07':('T07 T08 T09 S00','腹部の体表、腹側の厚み試算と腎・胃・肝の位置案','腹壁・腹腔、内臓脂肪、筋膜の三次元境界'),
'CP08':('T10 T11 T12 T13 T14 T15','骨盤周囲の水平断面と左右股関節の中心案','骨盤底、骨形状・殿筋付着と器官支持'),
'CP09':('UA1_R UA2_R UA3_R UA1_L UA2_L UA3_L','上腕軸の25・50・75%と肩・肘の位置、筋腹経路','上腕骨形状、筋区画と屈曲変化'),
'CP10':('FA1_R FA2_R FA3_R FA4_R FA1_L FA2_L FA3_L FA4_L','前腕軸の25・50・75%、手首、橈骨・尺骨の経路','回内・回外、手根管・個別腱'),
'CP11':('PA1_R PA1_L PA2_R PA2_L F_','掌、左右母指から小指までの各区間と曲がり','爪・腱の実厚、把持、接触圧'),
'CP12':('TH1_R TH2_R TH3_R TH1_L TH2_L TH3_L','大腿軸の25・50・75%、大腿前面の厚み試算','筋区画、内転、体節質量・荷重'),
'CP13':('SH0_R SH0_L SK_R SK_L','左右の膝中心を通る横・縦断面','膝蓋腱・半月と屈曲時の軌道'),
'CP14':('SH1_R SH2_R SH3_R SH1_L SH2_L SH3_L','下腿軸の25・50・75%、脛腓骨・アキレス腱の経路','下腿筋区画と足首荷重'),
'CP15':('FT SL_ D_ Z0','足底からの水平面、左右の足縦断・横断と各趾の軸','足圧、荷重変化、足底腱膜・踵の支持')}
def link_cp(sections,dest):
    audit=[]
    for ref in rows('human-liv-coordinate-audit-r01/section-plan.csv'):
        k=ref['id']
        rules,ok,todo=CP[k]
        keys=[name for name in sections if any(name==s or (s in ['F_','FT','SL_','D_','Z0'] and name.startswith(s)) for s in rules.split())]
        assert keys,k
        audit.append(dict(id=k,region=ref['region'],planes=' '.join(keys),count=len(keys),
                         measured_or_proposed=ok,not_verified=todo,source_ids=ref['existing_ledger_links']))
    table(dest/'cp-index.csv',audit)
def ray(poly,xy,dr):
    """First exit along a 2D direction, handling an unordered start vertex."""
    pos=vec(xy)
    u=unit(dr);v=np.array([-u[1],u[0]])
    a=(poly-pos)@np.array([u,v]).T
    b=np.roll(a,-1,axis=0)
    cross=(a[:,1]>0)!=(b[:,1]>0)
    a,b=a[cross],b[cross]
    rr=a[:,0]-a[:,1]*(b[:,0]-a[:,0])/(b[:,1]-a[:,1])
    return float(np.min(rr[rr>=0])) if (rr>=0).any() else None
def layers(pid,sections,dest):
    # Absolute range of one site's SAT, not interchangeable with total skin, MRI area or muscle mass.
    sex='male' if pid=='M01' else 'female'
    data=rows('human-liv-fat-quant-r02/sat-local.csv')
    output=[]
    for i,codes in [(0,['UA2_R','UA2_L']),(1,['T10']),(2,['T08']),(3,['TH2_R','TH2_L']),(4,['SH2_R','SH2_L'])]:
        d=data[i]
        lo,med,hi=[float(d[sex+'_'+k]) for k in ('min','center','max')]
        for code in codes:
            p,curves=sections[code]
            chosen=p['selected']
            u,v=((0,-1),(1,0),(0,1),(0,1),(-1 if code.endswith('R') else 1,0))[i]
            # At trunk levels use the world midline. The other planes are joint-line centred.
            poly=curves[chosen]
            if not inside(poly,[0,0]):continue
            distance=ray(poly,[0,0],[u,v])
            uv=vec([u,v])
            xyz=vec(p['center'])+uv@vec([p['u'],p['v']])*distance
            for skin in [.8,1.5,2.2]:
                output.append(dict(section=code,reference=d['AD_ID'],reference_location=d['部位'],
                  dir_u=u,dir_v=v,endpoint_X_mm=round(xyz[0],4),endpoint_Y_mm=round(xyz[1],4),
                  endpoint_Z_mm=round(xyz[2],4),axis_to_body_mm=round(distance,4),
                  skin_scenario_mm=skin,observed_SAT_min_mm=lo,observed_SAT_median_mm=med,observed_SAT_max_mm=hi,
                  remaining_if_min_mm=round(distance-lo-skin,4),remaining_if_median_mm=round(distance-med-skin,4),
                  remaining_if_max_mm=round(distance-hi-skin,4),status='conditional along this ray; not a tissue measurement'))
    table(dest/'layer-sensitivity.csv',output)
    return output

def eyes(folder,cache,info,lm,dest):
    ct={r['measure']:r for r in rows('human-liv-head-quant-r02/eye-orbit-ct.csv')}
    refs=info['frames']['1']
    records=[];data={}
    for sk,s in [('screen_left','R'),('screen_right','L')]:
        key='Eye.'+s
        mesh=loadmesh(cache,refs[key])
        p=lm['face']['pupil_'+sk]
        lo,hi=vec(refs[key]['bbox_mm'])
        bbox=(lo+hi)/2
        for k,(norm,anchor) in {'pupil':((1,0,0),p),'horizontal':((0,0,1),p),'center':((1,0,0),bbox)}.items():
            point=np.zeros(3);d=np.argmax(norm);point[d]=anchor[d]
            pl=plane(k,k,'eye',point,norm)
            ps,offset=mesh.lines(pl)
            name=s+'_'+k
            data.update({f'{name}__{i}':poly.astype('<f4') for i,poly in enumerate(ps)})
            records.append(dict(eye=key,id=name,through='pupil' if k!='center' else 'bounding box midpoint',
                 constant_axis='XYZ'[d],mm=float(point[d]+offset),loops=len(ps),
                 plane_uv='YZ' if d==0 else 'XY',mesh_sha256=refs[key]['geometry_sha256']))
        geo=hi-lo
        ref1=ct['transverse_outer_'+s]
        ref2=ct['sagittal_outer_'+s]
        data[s+'_bbox_mm']=np.vstack([lo,hi])
        data[s+'_comparison_only_mm']=np.array([geo[0],geo[1],float(ref1['median_source_mm']),float(ref2['median_source_mm'])])
    table(dest/'eye-sections.csv',records)
    np.savez_compressed(dest/'eye-sections.npz',**data)
    return {k:np.round(v,3).tolist() for k,v in data.items() if k.endswith('comparison_only_mm')}
def movement(folder,cache,info,dest):
    b0=loadmesh(cache,info['frames']['1']['Body'])
    b1=loadmesh(cache,info['frames']['2']['Body'])
    assert np.array_equal(b0.t,b1.t)
    p=b0.v
    d=np.linalg.norm(p-b1.v,axis=1)
    zones=[]
    lm=read(folder/'landmarks.json')
    ze=lm['face']['chin_tip'][2]
    hip=lm['joints']['hip.R'][2]
    sh=lm['joints']['shoulder.R'][2]
    hand=np.array(lm['joints']['palm.R'])
    selections=[('whole',np.ones(len(p),bool)),('skull_above_chin',p[:,2]>=ze+7),
                ('feet_and_shins',p[:,2]<(hip-300)),
                ('midline_strip', (abs(p[:,0])<50)&(p[:,2]<(sh-90))),
                ('shoulder_band',(p[:,2]>sh-65)&(p[:,2]<sh+65)&(abs(p[:,0])>hand[0]*.45)),
                ('wrist_hand_region',(p[:,2]<(hand[2]+80))&(p[:,2]>(hand[2]-210))&(abs(p[:,0])>hand[0]*.86))]
    for k,mask in selections:
        if not mask.any():continue
        x=d[mask]
        zones.append(dict(zone=k,vertices=len(x),moved_over_001mm=int((x>.01).sum()),max_mm=round(float(x.max()),6),
                          mean_mm=round(float(x.mean()),6),p95_mm=round(float(np.quantile(x,.95)),6)))
    table(dest/'pose-change.csv',zones)
    return zones
def section_reference(data,dest):
    metrics=[]
    for code,kind in [('UA2_R','upper_arm'),('TH2_R','thigh'),('SH2_R','lower_leg')]:
        p,polys=data[code]
        poly=polys[p['selected']]
        w,h,g,a=bounds(poly)
        metrics.append(dict(id=code,name=kind,skin_enclosed_area_cm2=round(a*.01,3),perimeter_mm=round(g,3),
            distance_to_back_mm=round(ray(poly,[0,0],[0,-1]),3),distance_to_front_mm=round(ray(poly,[0,0],[0,1]),3),
            scope='Closed contour contains all tissues. Not the sum of MRI muscle and subcutaneous fat areas.'))
    table(dest/'regional-areas.csv',metrics)
def run(folder,cache):
    dest=folder/'internal';dest.mkdir(exist_ok=True)
    info=read(folder/'readback.json');lm=read(folder/'landmarks.json');pid=info['person']
    cuts=profiles(folder)
    link_cp(cuts,dest)
    skin=layers(pid,cuts,dest)
    section_reference(cuts,dest)
    e=eyes(folder,cache,info,lm,dest)
    mv=movement(folder,cache,info,dest)
    j=read(dest/'paths.json')['summary']
    result=dict(person=pid,revision=info['revision'],study_sha256=info['blend_sha256'],
                ray_scenarios=len(skin),conditional_nonpositive=[p['section'] for p in skin if p['remaining_if_max_mm']<=0],
                eye_span_layout=['measured_X','measured_Y','CT_reference_transverse','CT_reference_sagittal'],
                eye_spans_mm=e,pose=mv,paths=j)
    json_save(dest/'limits.json',result)
    print(pid,result['eye_spans_mm'],'cp',len(CP),'scenarios',len(skin),'paths',j)
if __name__=='__main__':run(*[Path(p) for p in sys.argv[1:3]])
