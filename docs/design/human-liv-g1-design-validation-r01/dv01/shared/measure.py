"""Numeric, closed-plane measurements of the same read-back study. No 2D reference as input."""
from pathlib import Path
import argparse, csv, hashlib, json, time
import numpy as np
from scipy.spatial import cKDTree
from cut import plane, Mesh, unit, bounds, inside, heft, table, json_save
from optic import vec, HEIGHT, PUPILS

def lerp(a,b,t):return a+(b-a)*t
def joints(lm,frame):
    q=dict(lm['joints'])
    if frame==2:q.update(lm.get('joints_A',{}))
    return {k:vec(v) for k,v in q.items() if v is not None}
def paths(lm):
    for group,keys in [('fingers',['thumb','index','middle','ring','little']),('toes',list('12345'))]:
        data=lm.get('extra',{}).get(group,{})
        for side in ('R','L'):
            for i,k in enumerate(keys):
                id=k+'.'+side
                if id in data:
                    q=vec(data[id])
                    assert q.ndim==2 and len(q)>1 and q.shape[1]==3
                    yield group,id,q
def sections(lm,height,frame):
    j=joints(lm,frame)
    f={k:vec(v) for k,v in lm['face'].items() if v is not None}
    zs=j['shoulder.R'][2];zt=j['thorax'][2];zw=j['lumbar'][2]
    zh=j['hip.R'][2];zp=j['pelvis'][2];zn=j['neck'][2]
    pupil=(f[PUPILS[0]]+f[PUPILS[1]])/2
    ze=pupil[2];zc=f['chin_tip'][2];zm=f['lip_contact_mid'][2]
    zz=f['nose_tip_projection'][2]
    def horizontal(k,label,key,z,desc):
        return plane(k,label,key,[0,0,z],note=desc)
    if frame==1:
        for i,(name,z,defn) in enumerate([
                ('頭蓋上部',height-32,'頭頂目標から32 mm下'),
                ('前頭部',lerp(ze,height,.46),'瞳高から頭頂までの46%'),
                ('眉稜',ze+16,'瞳高 +16 mm'),
                ('瞳・眼瞼',ze,'左右瞳の平均高'),
                ('眼窩下縁付近',ze-15,'瞳高 −15 mm'),
                ('頬骨弓・耳',ze-28,'瞳高 −28 mm'),
                ('鼻尖',zz,'設計鼻尖高'),
                ('鼻翼',f.get('nose_wing_screen_left',f['nose_tip_projection'])[2],'本人右の鼻翼高'),
                ('耳垂・上唇',zm+8,'口裂中央 +8 mm'),
                ('口裂',zm,'閉口点高'),
                ('下唇',zm-8,'口裂中央 −8 mm'),
                ('下顎角',f.get('jaw_turn_screen_left',[0,0,zc+29])[2],'本人右の顎角概位'),
                ('顎先の上',zc+9,'顎先 +9 mm'),
                ('顎下',zc-10,'顎先 −10 mm'),
                ('頸中央',(zc+zs)*.5,'顎先と肩関節高の中間'),
                ('頸部基準',zn,'提案頸部支点高')],1):
            yield horizontal('H%02d'%i,name,'head',z,defn)
        yield plane('S00','正中矢状','sagittal',(0,0,0),(1,0,0),'体の正中。局所図は全交線の部分表示',local=True)
        for s,word,sk in [('R','右','screen_left'),('L','左','screen_right')]:
            for label,k,tag in [('瞳','pupil_','eye'),('鼻翼','nose_wing_','ala'),
                                ('口角','mouth_corner_','lip'),('眉頭','brow_inner_','brow')]:
                if k+sk not in f:continue
                q=f[k+sk]
                yield plane('S_'+tag+'_'+s,word+label,'sagittal',[q[0],0,0],(1,0,0),'設計点を通る矢状断面',local=True)
            sign=1 if s=='R' else -1
            x=sign*(79 if height==1800 else 70)
            yield plane('S_ear_'+s,word+'耳介付近','sagittal',[x,0,0],(1,0,0),'耳付近の前後接続を調べる固定面',local=True)
            xt=sign*(57 if height==1800 else 50)
            yield plane('S_tm_'+s,word+'下顎枝付近','sagittal',[xt,0,0],(1,0,0),'下顎枝の配置を検討する固定面',local=True)
        yield plane('N_axis','頸軸','neck',j['neck'],j['skull']-j['neck'],'頸部仮支点から頭蓋支点への長軸に垂直')
        for i,(tag,y) in enumerate([('中頭蓋',0),('耳前後',16),('下顎枝',32),('頬',pupil[1]-24),('眉間',pupil[1]-10)]):
            yield plane('C%02d'%i,tag,'coronal',[0,y,0],(0,1,0),'補完した頭蓋の前後方向を横切る',local=True)
    for i,(label,z,note) in enumerate([
            ('頸基部',zs+48,'肩支点 +48 mm'),('肩関節',zs,'右肩支点高'),('三角筋',zs-45,'同 −45 mm'),
            ('腋',zs-105,'同 −105 mm'),('胸郭',zt,'胸郭支点高'),('胸下部',lerp(zt,zw,.33),'胸郭から腰へ33%'),
            ('上腹',lerp(zt,zw,.67),'同67%'),('腰部',zw,'腰支点高'),('臍付近',lerp(zw,zp,.34),'腰から骨盤へ34%'),
            ('下腹',lerp(zw,zp,.7),'同70%'),('骨盤',zp,'骨盤支点高'),('股関節',zh,'右股関節中心高'),
            ('殿部下',zh-47,'同 −47 mm'),('股下',zh-86,'同 −86 mm'),('大腿上部',zh-135,'同 −135 mm')],1):
        if frame==2 and i>9:continue
        yield horizontal('T%02d'%i,label,'torso',z,note)
    for side,word in [('R','右'),('L','左')]:
        def at(k):return j[k+'.'+side]
        for tag,lab,a,b,seq in [
                ('UA','上腕','shoulder','elbow',[.16,.25,.5,.75,.96]),
                ('FA','前腕','elbow','wrist',[0,.25,.50,.75,1]),
                ('PA','手掌','wrist','palm',[.45,1,1.36]),
                ('TH','大腿','hip','knee',[.16,.25,.5,.75,.93]),
                ('SH','下腿','knee','ankle',[0,.25,.50,.75,.82,1])]:
            if frame==2 and tag in ('TH','SH'):continue
            x,y=at(a),at(b)
            for idx,fraction in enumerate(seq):
                pos=lerp(x,y,fraction)
                yield plane('%s%d_%s'%(tag,idx,side),word+lab+' '+('%g%%'%(100*fraction)),tag,pos,x-y,
                            f'{a}.{side} → {b}.{side} 支点線の {fraction*100:g}%。線に垂直')
        if frame==1:
            knee=at('knee')
            yield plane('SK_'+side,word+'膝矢状','knee',[knee[0],0,0],(1,0,0),'膝の提案支点を通る矢状面',local=True)
            ankle,toe=at('ankle'),at('toe')
            front=unit((toe-ankle)*[1,1,0])
            base=ankle.copy();base[2]=30
            length=(toe-ankle)@front
            for idx,u in enumerate([-.19,0,.25,.50,.7,.83,.93]):
                c=base+u*length*front
                if u>.8:c[2]=16
                yield plane('FT%d_%s'%(idx,side),word+'足横断 '+('%g%%'%(100*u)),'foot',c,front,
                            '足関節から前足支点へ。足長方向の鉛直面に直交')
            yield plane('SL_'+side,word+'足底縦断','sole',base+front*length*.35,
                        np.cross(front,[0,0,1]),'足関節と前足支点を含む縦断',local=True)
    if frame==1:
        for i,h in enumerate([.75,3.,9.,18.,30.,47.,65.,95.]):
            yield plane('Z%02d'%i,'床上 %g mm'%h,'contact',(0,0,h),note='足底付近の水平面。接地力は測らない',local=True)
        for group,id,pts in paths(lm):
            name=('F_' if group=='fingers' else 'D_')+id.replace('.','_')
            for i,(a,b) in enumerate(zip(pts[:-1],pts[1:])):
                if np.linalg.norm(a-b)>.001:
                    yield plane(f'{name}_{i}',id+f' 第{i+1}区間',group,.5*(a+b),a-b,'設計中心２点間の中点で局所軸に垂直')

def save_sections(out,mesh,lm,pid,frame,sha):
    idx=[];data={};catalog=[];critical=[];missing=[]
    for pl in sections(lm,HEIGHT[pid],frame):
        polygons,eps=mesh.lines(pl)
        r=pl.record(eps)
        pick,inside_anchor=pl.pick(polygons)
        r.update(loops=len(polygons),selected=pick,anchor_inside=inside_anchor)
        if not polygons:missing.append(pl.name)
        catalog.append(r)
        for i,p in enumerate(polygons):
            w,d,g,area=bounds(p)
            key=f'{pl.name}__{i}'
            data[key]=p.astype('<f4')
            focus='aux'
            if pl.is_local:focus='profile'
            elif i==pick:
                focus='encloses_anchor' if inside_anchor else 'nearest_only'
                if (pl.group in ['fingers','toes'] and max(w,d)>46) or (
                      pl.group in ['TH','SH','UA','FA','PA'] and max(w,d)>248):
                    focus='joined_region'
            prop=dict(person=pid,frame=frame,plane=pl.name,region=pl.group,label=pl.title,
                      curve=key,role=focus,points=len(p),width_u_mm=round(w,4),
                      depth_v_mm=round(d,4),perimeter_mm=round(g,4),signed_area_mm2=round(area,4),
                      min_u_mm=round(p[:,0].min(),4),max_u_mm=round(p[:,0].max(),4),
                      min_v_mm=round(p[:,1].min(),4),max_v_mm=round(p[:,1].max(),4))
            idx.append(prop)
        if pl.name in ('H04','H06','H08','H10','H12','H15','T02','T04','T05','T08','T11',
                       'UA2_R','FA2_R','FA4_R','TH2_R','SH2_R','SH5_R','FT4_R','PA1_R'):
            for delta in [-2.,0.,2.]:
                old=pl.loc.copy()
                pl.loc=old+pl.axis[2]*delta
                ps,_=mesh.lines(pl) if delta else (polygons,eps)
                i,hit=pl.pick(ps)
                pl.loc=old
                if i is None:continue
                w,d,g,area=bounds(ps[i])
                critical.append(dict(person=pid,frame=frame,id=pl.name,delta_mm=delta,
                    surrounds_anchor=hit,loops=len(ps),width_mm=round(w,4),depth_mm=round(d,4),
                    perimeter_mm=round(g,4),area_mm2=round(area,4)))
    prefix=out/f'sections-{frame}'
    np.savez_compressed(prefix.with_suffix('.npz'),**data)
    table(prefix.with_suffix('.csv'),idx)
    table(out/f'placement-{frame}.csv',critical)
    json_save(prefix.with_suffix('.json'),dict(person=pid,frame=frame,body_geometry_sha256=sha,
              unit='mm',axes='world +X subject right, +Y anterior, +Z up',planes=catalog,
              coordinates='center + u*curve[:,0] + v*curve[:,1]. Last point joins first.',
              rejected_empty=missing))
    print(pid,frame,len(catalog),'planes',len(data),'closed loops','empty',missing,flush=True)
    return dict(planes=len(catalog),loops=len(idx),empty=missing)

def distance_rows(lm,pid,frame):
    j=joints(lm,frame)
    pairs=[]
    for s in ['.R','.L']:
        for chain in [('neck','shoulder'+s,'elbow'+s,'wrist'+s,'palm'+s),('pelvis','hip'+s,'knee'+s,'ankle'+s,'toe'+s)]:
            for a,b in zip(chain,chain[1:]):pairs.append((a,b,j[a],j[b],'joint proposal'))
    for k in ('shoulder','elbow','wrist','hip','knee','ankle'):
        pairs.append((k+'.R',k+'.L',j[k+'.R'],j[k+'.L'],'paired joint proposal'))
    for a,b in zip(['skull','neck','thorax','lumbar'],['neck','thorax','lumbar','pelvis']):
        pairs.append((a,b,j[a],j[b],'midline proposal'))
    if frame==1:
        f={k:vec(v) for k,v in lm['face'].items() if v is not None}
        for k in ('pupil','inner_canthus','outer_canthus','mouth_corner','nose_wing','jaw_turn',
                  'cheek_outline','ear_rim_outer','nostril'):
            a=k+'_screen_left';b=k+'_screen_right'
            if a in f and b in f:pairs.append((a,b,f[a],f[b],'face landmark proposal'))
        for a,b in [('nose_tip_projection','subnasal_projection'),('upper_lid_screen_left','lower_lid_screen_left'),
                    ('upper_lid_screen_right','lower_lid_screen_right'),('lip_contact_mid','lower_lip_bottom'),
                    ('subnasal_projection','chin_tip'),('ear_rim_top_screen_left','ear_lobe_screen_left'),
                    ('ear_rim_top_screen_right','ear_lobe_screen_right')]:
            if a in f and b in f:pairs.append((a,b,f[a],f[b],'face landmark proposal'))
        for group,id,q in paths(lm):
            for i,(x,y) in enumerate(zip(q,q[1:])):
                pairs.append((id+'.'+str(i),id+'.'+str(i+1),x,y,group+' proposal'))
    return [dict(person=pid,frame=frame,a=a,b=b,group=group,euclidean_mm=round(float(np.linalg.norm(x-y)),4),
                 **{k:round(float(v),4) for k,v in zip(['dx_mm','dy_mm','dz_mm'],y-x)}) for a,b,x,y,group in pairs]

def loadmesh(cache,row):
    with np.load(cache/row['cache'],allow_pickle=False) as f:
        v,t=f['v'],f['t']
    h=hashlib.sha256()
    h.update(np.ascontiguousarray(np.rint(v*10000),dtype='<i4'))
    h.update(np.ascontiguousarray(t,dtype='<i4'))
    assert h.hexdigest()==row['geometry_sha256']
    return Mesh(v,t)
def extents(v,lm,height):
    z=v[:,2]
    zc=lm['face']['chin_tip'][2]
    zs=lm['joints']['shoulder.R'][2]
    zb=lm['joints']['ankle.R'][2]
    roi={}
    def save(name,q):
        if not len(q):return
        w,d,h=np.ptp(q,axis=0)
        roi[name]=dict(x_mm=round(float(w),4),y_mm=round(float(d),4),z_mm=round(float(h),4),
                       aabb_mm=np.round([q.min(0),q.max(0)],4).tolist())
    save('full',v)
    save('head_inc_ears',v[z>=zc])
    save('shoulder_band',v[(z>=zs-60)&(z<=zs+80)])
    for side,sign in [('R',1),('L',-1)]:
        q=v[(v[:,0]*sign>0)&(z<=zb+6)]
        save('foot_'+side,q)
        q=v[(v[:,0]*sign>0)&(z<=2.0)]
        if len(q):save('ground2_'+side,q)
    return dict(bands=roi,height_delta_mm=roi['full']['z_mm']-height,
                vertical_chin_to_vertex_mm=float(z.max()-zc),heads=float(np.ptp(z)/(z.max()-zc)))
def run(path,cache,check_volume=True):
    out=path/'measure'
    out.mkdir(exist_ok=True)
    report=json.loads((path/'readback.json').read_text())
    lm=json.loads((path/'landmarks.json').read_text());pid=report['person']
    summary=dict(person=pid,revision=report['revision'],study_sha256=report['blend_sha256'],frames={})
    lengths=[]
    for f in [1,2]:
        refs=report['frames'][str(f)]
        body=refs['Body'];mesh=loadmesh(cache,body)
        record=dict(body_sha256=body['geometry_sha256'],**heft(mesh.v,mesh.t),**extents(mesh.v,lm,HEIGHT[pid]))
        record['section_summary']=save_sections(out,mesh,lm,pid,f,body['geometry_sha256'])
        if check_volume:
            v=mesh.horizontal_volume(5)
            v['relative_delta_pct']=100*(v['volume_cm3']/record['signed_volume_cm3']-1)
            record['independent_quadrature']=v
        lengths+=distance_rows(lm,pid,f)
        summary['frames'][str(f)]=record
        print(f,'H',record['bands']['full']['z_mm'],'V/cm3',round(record['signed_volume_cm3'],1),
              'independent',record.get('independent_quadrature'),flush=True)
        del mesh
    table(out/'lengths.csv',lengths)
    summary['volume_change_pct']=100*(summary['frames']['2']['signed_volume_cm3']/summary['frames']['1']['signed_volume_cm3']-1)
    json_save(out/'dimensions.json',summary)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('study',type=Path);ap.add_argument('cache',type=Path)
    ap.add_argument('--no-volume-check',action='store_true')
    args=ap.parse_args()
    run(args.study,args.cache,not args.no_volume_check)
