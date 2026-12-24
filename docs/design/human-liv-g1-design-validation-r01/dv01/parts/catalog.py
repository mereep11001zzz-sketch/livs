"""Bind the candidate anatomical address space to source ledgers and actual G1 camera/cut IDs.

Run from any directory. The exact reference commit must be locally readable for the crosswalk.
All identifiers here describe design intent. Only the files in the 'evidence' table are observations.
"""
from pathlib import Path
import argparse,csv,io,subprocess,hashlib,json,sys
from collections import defaultdict

HERE=Path(__file__).resolve().parent
DV=HERE.parent
ROOT=DV.parents[3]
sys.path.insert(0,str(DV/'shared'))
from cut import table,json_save
from identity import readj,digest

COMMIT='1300e2acf10efeef8d421c9553b6ad5be3fb838e'
DIR='docs/design/'
PAGES={
    'decision':DIR+'human-liv-part-decomposition-r01/README.md',
    'parts':'.agents/skills/livs-anatomical-part-design/SKILL.md',
    'integration':'.agents/skills/livs-surface-integration/SKILL.md',
    'L1':DIR+'human-liv-part-decomposition-r01/region-ledger.csv',
    'SA':DIR+'human-liv-integration-r01/completion-matrix.csv',
    'IF':DIR+'human-liv-attachment-r01/interfaces.tsv',
    'MU':DIR+'human-liv-attachment-r01/muscle-coverage.csv',
    'FM':DIR+'human-liv-face-layers-r01/facial-actuator-ledger.csv',
    'ID':DIR+'human-liv-individuality-r01/parameter-ledger.csv',
    'AD':DIR+'human-liv-fat-r01/adipose-region-ledger.csv',
    'OR':DIR+'human-liv-organ-r01/organ-ledger.csv',
    'path':DIR+'human-liv-neurovascular-r02/path-contracts.csv',
    'cranial':DIR+'human-liv-cranial-r02/cranial-landmarks.csv'
}
SIDES={'C':['C'],'all':['all'],'RL':['R','L'],'R':['R'],'L':['L'],'unknown':['unknown']}
DESIGN='設計上の区分。独立形状・体積・支持と運動は未検証'
NAMED='一続きの体表上の区分。厚み・内部組織は未測定'
MODEL='別メッシュ。静止外形のみ。個体差・動作は未検証'


def source():
    saved={}
    data={}
    for key,name in PAGES.items():
        content=subprocess.check_output(['git','-C',ROOT,'show',COMMIT+':'+name])
        saved[key]=dict(path=name,bytes=len(content),sha256=hashlib.sha256(content).hexdigest(),
                        blob=hashlib.sha1(b'blob %d\0'%len(content)+content).hexdigest())
        if name.endswith('.md'):
            continue
        data[key]=list(csv.DictReader(io.StringIO(content.decode('utf-8-sig')),
                                      delimiter='\t' if name.endswith('.tsv') else ','))
        saved[key]['rows']=len(data[key])
    assert saved['L1']['sha256']=='f0f1ae7aafa936752ea6c715d3263a199d7f6520f68ac4f268a2c1448c4ee08a'
    assert saved['integration']['sha256']=='087f064e467e9d5ccc26ed9e5905ab7aa8bfb8b98e14e66021993388818156c1'
    return saved,data


def rows(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t' if path.suffix=='.tsv' else ','))


def expand(stem,raw):
    if raw=='-':
        return []
    z=[]
    for group in raw.split(','):
        p=list(map(int,group.split('-')))
        z.extend(range(p[0],p[-1]+1))
    assert len(set(z))==len(z) and min(z)>0
    return [stem+str(i).zfill(3 if stem=='MU' else 2) for i in z]


def references(data):
    maps=rows(HERE/'regions.tsv')
    labels={d['region_id']:d for d in data['L1']}
    assert len(labels)==len(maps)==21 and list(labels)==[d['part'] for d in maps]
    seen={}
    links=defaultdict(list)
    for prefix,n in [('SA',18),('CP',15),('IF',20),('MU',71),('FM',23),('ID',20),('AD',39)]:
        legal=expand(prefix,'1-'+str(n))
        if prefix!='CP':
            assert [list(a.values())[0] for a in data[prefix]]==legal
        for row in maps:
            for code in expand(prefix,row[prefix]):
                assert code in legal,code
                links[code].append(row['part'])
        seen[prefix]=[k for k in legal if k not in links]
    assert not any(x for k,x in seen.items() if k!='SA'),seen
    assert seen['SA']==['SA18'],seen['SA']
    return labels,maps,links


def structures(data,links):
    out={}
    def add(region,kind,key,name,side,origin='',status=DESIGN):
        for who in SIDES[side]:
            address=f'{region}.{key}.{who}'
            assert address not in out,address
            out[address]=dict(id=address,part=region,side=who,kind=kind,name=name,legacy_reference=origin,
                              scope=status)
    for line in rows(HERE/'structures.tsv'):
        for triple in line['items'].split():
            key,name=triple.split('=')
            status=DESIGN
            if line['kind']=='surface' or key in ('scalp','temple','alar','bridge','helix','lobe','forehead','vertex','nape','throat'):
                if line['part']!='G01':
                    status=NAMED
            if line['kind']=='garment' or key=='globe':
                status=MODEL
            if key in ('iris','pupil','sclera') and line['part']=='H02':
                status='眼球の見えと色区分。独立組織の立体は未検証'
            add(line['part'],line['kind'],key,name,line['side'],status=status)
    for part,stem,count,title in [('N01','C',7,'頸椎'),('T01','T',12,'胸椎'),('T02','L',5,'腰椎')]:
        for i in range(1,count+1):
            add(part,'bone',stem+str(i),title+str(i),'C')
    for i in range(1,13):
        add('T01','bone','rib'+str(i),f'第{i}肋骨','RL')
    for q,who in ((1,'R'),(2,'L'),(3,'L'),(4,'R')):
        for num,label in enumerate(['中切歯','側切歯','犬歯','第一小臼歯','第二小臼歯','第一大臼歯','第二大臼歯','第三大臼歯'],1):
            add('H05','tooth',f'tooth{q}{num}',('上顎' if q<=2 else '下顎')+label,who,
                'cranial.B17 OR16','成人永久歯の識別枠。存在・萌出や咬合を個体に仮定しない')
    for part,stem,digits in [('U04','hand','母指 示指 中指 環指 小指'),('L03','foot','母趾 第2趾 第3趾 第4趾 第5趾')]:
        hand=part=='U04'
        for i,display in enumerate(digits.split(),1):
            prefix=f'{stem}{i}_'
            add(part,'bone',prefix+'ray',f"第{i}"+('中手骨' if hand else '中足骨'),'RL')
            joints=['CMC','MCP'] if hand else ['TMT','MTP']
            joints+=['IP'] if i==1 else ['PIP','DIP']
            for joint in joints:
                add(part,'joint',prefix+joint,display+'・'+joint,'RL')
            for key,name in [('proximal','基節骨'),('middle','中節骨'),('distal','末節骨')]:
                if key=='middle' and i==1:
                    continue
                add(part,'bone',prefix+key,display+'・'+name,'RL')
            for key,name in [('pad','末節腹側'),('nail','爪床')]:
                add(part,'support',prefix+key,display+'・'+name,'RL')
    # A crosswalk is not an allocation of one mesh per muscle, nor a muscle simulation.
    groups={5:['咬筋','側頭筋','内側翼突筋','外側翼突筋'],10:['三角筋前部','三角筋中部','三角筋後部'],
            12:['棘下筋','小円筋'],15:['大胸筋鎖骨部','大胸筋胸肋部'],18:['外肋間筋','内肋間筋'],
            28:['上腕二頭筋長頭','上腕二頭筋短頭'],31:['上腕三頭筋長頭','上腕三頭筋外側頭','上腕三頭筋内側頭'],
            37:['橈側手根屈筋','尺側手根屈筋'],42:['長橈側手根伸筋','短橈側手根伸筋','尺側手根伸筋'],
            43:['総指伸筋','小指伸筋'],44:['示指伸筋','長母指伸筋','短母指伸筋','長母指外転筋'],
            49:['中殿筋','小殿筋'],51:['大腰筋','腸骨筋'],54:['大腿直筋直頭','大腿直筋反回頭'],
            55:['外側広筋','内側広筋','中間広筋'],56:['恥骨筋','長内転筋','短内転筋','大内転筋'],
            58:['大腿二頭筋長頭','大腿二頭筋短頭','半腱様筋','半膜様筋'],59:['腓腹筋内側頭','腓腹筋外側頭'],
            64:['長腓骨筋','短腓骨筋'],65:['長趾屈筋','長母趾屈筋'],66:['長趾伸筋','長母趾伸筋'],
            67:['短趾屈筋','母趾外転筋','小趾外転筋'],68:['足底方形筋','足の虫様筋群'],
            69:['短母趾屈筋','母趾内転筋','短小趾屈筋'],70:['足底骨間筋群','足背骨間筋群'],71:['短趾伸筋','短母趾伸筋']}
    for i,d in enumerate(data['MU'],1):
        code,group=list(d.values())[:2]
        home=next(r for end,r in [(4,'N01'),(5,'H05'),(9,'U01'),(14,'U01'),(19,'T01'),(26,'T02'),
                    (27,'T03'),(33,'U02'),(44,'U03'),(47,'U04'),(52,'T03'),(58,'L01'),(66,'L02'),(71,'L03')] if i<=end)
        assert home in links[code],code
        for j,name in enumerate(groups.get(i,[group]),1):
            add(home,'muscle_or_group',f'{code}_{j}',name,'all' if i in (19,27) else 'RL',code,
                '候補。複数筋・筋頭・指別・分節別の分離と付着面の確定は未完')
    # FM18–21 already appear under MU005. Preserve the two source namespaces without double counting.
    for i,d in enumerate(data['FM'],1):
        code,name=d['id'],d['anatomical_structure']
        if 18<=i<=21:
            for side in ('R','L'):
                out[f'H05.MU005_{i-17}.{side}']['legacy_reference']+=' '+code
            continue
        home=next(r for end,r in [(1,'H01'),(2,'H02'),(3,'H04'),(5,'H02'),(7,'H04'),(8,'H05'),
                                  (10,'H03'),(11,'H05'),(13,'H03'),(17,'H05'),(23,'N01')] if i<=end)
        assert home in links[code],code
        if i==6:
            add(home,'facial','FM06_1','鼻筋','RL',code)
            add(home,'facial','FM06_2','鼻中隔下制筋','C',code)
        elif i==14:
            for sub,title in [('upper','上'),('lower','下')]:
                add(home,'facial','FM14_'+sub,'口輪筋'+title+'部','RL',code)
        else:
            add(home,'facial',code,name,'C' if d['side']=='mid' else 'RL',code)
    for r in data['OR']:
        code=r['ID']
        add('I01','organ_or_group',code,r['器官・構造'],{'OR09':'R','OR10':'L','OR29':'R','OR30':'L'}.get(code,'unknown'),
            code,'既存の構造群。配置案・容積や周辺接続は別試験。左右の分離は一部のみ')
    for r in data['path']:
        add('I01','path_candidate',r['path_id'],r['structural_route_candidate'],'unknown',
            r['path_id'],'経路候補。個体ごとの左右分岐・太さ・接続は未検証')
    for r in data['AD']:
        code=r['ID']
        home=links[code][0]
        add(home,'fat_region',code,r['部位']+'・'+r['管理構造'],'unknown',code,
            '支持区画の親。個人の左右差・層別の実寸は不明')
    return out

def patches(struct):
    out={}
    def register(part,key,parent,side,section,variable,dependent,lock):
        for sex in SIDES[side]:
            k=f'{part}.{parent}.{sex}'
            assert k in struct,k
            uid=k+'.'+key
            assert uid not in out,uid
            if section in ('S_lip','S_ear'):
                cut_id=section+'_'+sex
            elif section=='-' or section[0].isupper() or section=='middle':
                cut_id=section
            else:
                cut_id=section+'.'+sex
            out[uid]=dict(id=uid,parent=k,part=part,side=sex,reference_section=cut_id,
                          variable=variable,dependencies=dependent,hold=lock,range='未確定',direct_input='候補')
    for r in rows(HERE/'patches.tsv'):
        register(r['part'],r['patch'],r['parent'],r['side'],r['section'],r['variable'],r['dependent'],r['lock'])
    # The observation points belong to one crease curve, not three unrelated lines.
    for pos,label in [('medial','内'),('middle','中'),('lateral','外')]:
        register('H02',pos,'lid_fold','RL','pupil_sag' if pos=='middle' else '-',
                 f'二重幅・{label}側','折れの被覆・曲線と上瞼の支持','眼球・眼裂・他眼の個体差')
    for part,stem in [('U04','hand'),('L03','foot')]:
        for i in range(1,6):
            for side in ('R','L'):
                origin=('F_'+'thumb index middle ring little'.split()[i-1]) if part=='U04' else 'D_'+str(i)
                for parent,key,axis,station in [('proximal','length','基節長',0),('distal','length','末節長',1 if i==1 else 2),
                    ('middle','length','中節長',1),('pad','volume','指腹の厚み',1 if i==1 else 2),
                    ('nail','shape','爪の長さ・幅・曲率',1 if i==1 else 2)]:
                    if parent=='middle' and i==1:
                        continue
                    register(part,key,stem+str(i)+'_'+parent,side,f'{origin}_{side}_{station}',axis,
                             '隣の関節と屈伸軸・末端・皮膚の追随','反対側・隣の指・体節長')
    return out


def record(dest,rev):
    dest.mkdir(exist_ok=True,parents=True)
    src,data=source()
    labels,maps,links=references(data)
    base=structures(data,links)
    loc=patches(base)
    obj=defaultdict(list)
    for item in base.values():
        for alias in item['legacy_reference'].split():
            obj[alias].append(item['id'])
    for kind,key in [('MU','旧筋群ID'),('FM','id'),('AD','ID'),('OR','ID'),('path','path_id')]:
        assert all(row[key] in obj for row in data[kind])
    table(dest/'structures.csv',list(base.values()))
    table(dest/'patches.csv',list(loc.values()))
    table(dest/'links.csv',[dict(source=name,parts=' '.join(rs)) for name,rs in sorted(links.items())])
    table(dest/'regions.csv',[dict(part=r['part'],name=labels[r['part']]['region'],
        neighbors=labels[r['part']]['interfaces'],drivers=labels[r['part']]['variation_inputs'],
        observed=r['observed'],goal=r['check'],unmeasured=r['missing'],evidence_needed=labels[r['part']]['required_evidence'],
        l2=sum(k.startswith(r['part']+'.') for k in base),l3=sum(k.startswith(r['part']+'.') for k in loc),
        status='設計候補・未合格') for r in maps])
    proof=[]
    checked={}
    for pid in ['M01','F01']:
        root=DV/pid/rev
        meta=readj(root/'readback.json')
        assert digest(root/'study.blend')==meta['blend_sha256']
        assert digest(root/'cameras.json')==meta['cameras_sha256']
        active=rows(root/'internal/cp-index.csv')
        assert [q['id'] for q in active]==expand('CP','1-15')
        horizontal={q['plane'] for q in rows(root/'measure/sections-1.csv')}
        sections=readj(root/'measure/sections-1.json')
        assert {q['id'] for q in sections['planes']}==horizontal
        vertical=set(readj(DV/'qa/surface'/(pid+'-plan.json'))['frames']['1']['sections'])
        for q in loc.values():
            assert q['reference_section'] in (horizontal|vertical|{'-'}),q
        images={r['file']:r for r in rows(root/'renders.csv')}
        assert len(images)==90
        names=set()
        for r in maps:
            shots=[];group=r['part']
            for label in r['views'].split():
                if label=='-':
                    continue
                p=root/'renders'/(label+'.png')
                record=images[p.name]
                assert digest(p)==record['png_sha256'] and record['study_sha256']==meta['blend_sha256']
                assert record['camera_sha256']==meta['cameras_sha256']
                shots.append(p.relative_to(DV).as_posix())
                names.add(label)
            assert set(r['sections'].split())<=horizontal
            obj_name={'H02':'Body Eye.R Eye.L','C01':('Trunks' if pid=='M01' else 'Bra Briefs'),
                      'I01':'配置候補のみ','G01':'髪なし比較用'}.get(group,'Body')
            proof.append(dict(person=pid,revision=rev,part=group,object_or_limit=obj_name,
                images=' '.join(shots),static_body_planes=r['sections'],
                adjacent_oblique_or_sagittal=' '.join(sorted({item['reference_section'] for item in loc.values()
                      if item['part']==group and item['reference_section'] in vertical})),
                cp_groups=' '.join(expand('CP',r['CP'])),studio_sha256=meta['blend_sha256'],
                source_sha256=meta['source_sha256'],cameras_sha256=meta['cameras_sha256'],
                design='部分',shape='対象外' if group in ('G01','I01') else '静止・未合格',
                integration='未合格',motion='未検証',individuality='可変域未検証'))
        checked[pid]={'images':len(names),'body_planes':len(horizontal),'oblique_or_sagittal':len(vertical),
                      'camera_ledger_sha256':digest(root/'renders.csv'),
                      'section_ledger_sha256':digest(root/'measure/sections-1.csv')}
    table(dest/'evidence.csv',proof)
    details=dict(revision=rev,reference_commit=COMMIT,reference_inputs=src,checks=checked,
            counts=dict(L1=len(maps),L2=len(base),L3=len(loc),direct_evidence_rows=len(proof)),
            contract='IDs are design references. Neither node count nor section count certifies anatomy, motion, material, usability or a new individual.',
            distinctions=['Part, section, cranial landmark, earlier model and skill experiment use different namespaces.',
                          'SA18 is excluded. No game. SA16 and SA17 only mark unverified requirements.',
                          'Camera and named body cuts are actual. Oblique and sagittal identifiers specify positions frozen on R07.',
                          'One body without real bones, muscles, nerves, teeth or tissue layers. Separate eye surfaces and garments.'])
    details['files']={f.name:digest(f) for f in [dest/(stem+'.csv') for stem in ('structures','patches','links','regions','evidence')]}
    json_save(dest/'catalog.json',details)
    print(details['counts'],checked)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest',type=Path)
    parser.add_argument('--rev',required=True)
    args=parser.parse_args()
    record(args.dest,args.rev)
