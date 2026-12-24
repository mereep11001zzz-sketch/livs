"""Join the named design inputs to DV01 evidence without converting coverage to a pass rate.

Run from a clone with the pinned design sources, including the supplement, fetched.
"""
from collections import Counter
import csv,io,subprocess
from hashlib import sha256
from pathlib import Path
from layer_replay import DV,readj,digest
from cut import table,json_save

QA=DV/'qa'
DES=DV.parents[1]
GIT=DV.parents[3]
ORIGIN='https://github.com/mereep11001zzz-sketch/livs/blob/'
SETS={
    '統合':('human-liv-integration-r01/completion-matrix.csv','ID','対象',18),
    '制作':('human-liv-production-master-r01/gate-matrix.csv','SA','対象',18),
    '図版':('human-liv-projection-contract-r01/visual-crosswalk.csv','V_ID','必須図版',18),
    '断面':('human-liv-envelope-constraints-r01/section-input-gates.csv','ID','部位と高さ帯',10),
    '投影':('human-liv-joint-projection-r01/geometry-input-gates.csv','ID','入力の種類',9),
    '追加':('human-liv-reference-refresh-r01/coverage.csv','ID','対象',8),
    '局所':('human-liv-coordinate-audit-r01/section-plan.csv','id','region',15),
}
PEOPLE=('M01','F01')
STUDY={pid:DV/pid/'r09' for pid in PEOPLE}


def records(path,sep=','):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter=sep))


def inputs():
    src=readj(DV/'inputs.json')
    sup=readj(DV/'views/supplement.json')
    assert src['checks']['HL_F']==115
    ledger={}
    links={}
    data={}
    for key,(path,id_,label,n) in SETS.items():
        alt=key=='追加'
        commit=sup['commit'] if alt else src['base']
        file='docs/design/'+path
        raw=subprocess.check_output(['git','-C',GIT,'show',commit+':'+file])
        sig=sha256(raw).hexdigest()
        if alt:
            assert file==sup['folder']+'/coverage.csv'
            assert sig==sup['files']['coverage.csv']['sha256']
        else:
            assert digest(DES/path)==sig
            if key!='局所':
                assert src['files'][path]['sha256']==sig
        entries=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
        q={d[id_]:d for d in entries}
        assert len(q)==len(entries)==n and all(r[label] for r in entries)
        data[key]=q
        links[key]=ORIGIN+commit+'/'+file
        ledger[key]=dict(path=file,commit=commit,sha256=sig,rows=n)
    assert data['統合'].keys()==data['制作'].keys()
    pairs={(sa,v) for sa,r in data['制作'].items() for v in r['V図版ID'].split(';')}
    assert pairs=={(s,v) for v,r in data['図版'].items() for s in r['SA'].split(';')} and len(pairs)==74
    assert all(s in data['統合'] and v in data['図版'] for s,v in pairs)
    return data,links,ledger


def planes(spec):
    per={}
    for pid,folder in STUDY.items():
        rows=records(folder/'internal/cp-index.csv')
        planes=records(folder/'measure/sections-1.csv')
        ids={r['plane'] for r in planes}
        assert len(ids)==182 and all(r['person']==pid and r['frame']=='1' and int(r['points'])>2 for r in planes)
        assert len(rows)==len(spec) and set(spec)=={d['id'] for d in rows}
        used=[]
        for d in rows:
            ref=spec[d['id']]
            assert d['region']==ref['region'] and d['source_ids']==ref['existing_ledger_links']
            keys=d['planes'].split()
            assert len(set(keys))==len(keys)==int(d['count']) and set(keys)<=ids
            used.extend(keys)
        per[pid]=rows
    assert per['M01']==per['F01']
    return per['M01'],len(used),len(set(used))


def labels(fn):
    path=Path(fn)
    stem=path.name
    if stem.endswith('.jpg') or stem.endswith('.png'):
        for pid in PEOPLE:
            stem=stem.replace(pid+'-','')
    if any(pid in fn for pid in PEOPLE):
        sex='男' if 'M01' in fn else '女'
        return sex+' '+stem
    return stem


def emit():
    data,links,ledger=inputs()
    cp,assigned,unique=planes(data['局所'])
    refs={r['source']:r['parts'] for r in records(DV/'parts/r09/links.csv')}
    regions={r['part'] for r in records(DV/'parts/r09/regions.csv')}
    assert len(regions)==21
    notes=records(QA/'coverage-notes.tsv','\t')
    names={g:k for g,(_,_,k,_) in SETS.items()}
    content=[]
    files={}
    tally=Counter()
    for r in cp:
        notes.append(dict(表='局所',ID=r['id'],扱い='外面と配置案',確認した範囲=r['measured_or_proposed'],
                          **{'不足・今回の境界':r['not_verified'],'表示先':'{p}/r09/internal/cp-index.csv {p}/r09/measure/sections-1.csv'}))
    rows={(r['表'],r['ID']):r for r in notes}
    wanted={(g,id_) for g,v in data.items() if g!='制作' for id_ in v}
    assert set(rows)==wanted and len(rows)==len(notes)==78
    doc=['# 第9稿から設計項目をたどる',
         '成人 M01・F01 の検証資料で答えられる範囲と、残る疑問を別々に記した。78 行は合格数を表さない。実ゲームの検証は 0 / 115。',
         ' | '.join(f'[{g} {len(q)}](#sec-{i})' for i,(g,q) in enumerate(data.items()) if g!='制作'),
         '統合と制作に共通する SA は一行にまとめた。図版と SA の対応は両方向の74組を照合した。GI は断面と投影で番号が重なるため、表名と組にして読む。局所 CP は立位の体表断面で、内部の層は設計上の入力案に留まる。',
         '[全行 CSV](coverage.csv)  ・  [出典と照合値](qa/coverage-sources.json)  ・  [部位別設計](parts/README.md)  ・  [独立目視](qa/index-r09.md)  ・  [原本と図版](README.md)']
    for i,(g,group) in enumerate(data.items()):
        if g=='制作':
            continue
        anchor=f'<a id="sec-{i}"></a>'
        doc.extend([anchor,f'## {g}　{len(group)}件'])
        ref=f'[設計入力]({links[g]})'
        if g=='統合':
            ref+=f' と [制作表]({links["制作"]})。関連図版の番号は CSV に収録。'
        if g=='局所':
            ref+=f'。左右を含む割り当て延べ {assigned} 件、重複を除き各人 {unique} / 182 平面。平面の共用あり。全身の高さにわたる輪郭を含む場合がある。[断面を開く](output/sections.html) で個別の輪郭を選ぶ。'
        doc.append(ref)
        doc.append('|項目|確認した範囲|不足・今回の境界|記録|\n|---|---|---|---|')
        for code,rec in group.items():
            q=rows[g,code]
            title=rec[names[g]]
            status=q['扱い']
            checked=q['確認した範囲']
            remaining=q['不足・今回の境界']
            tally[g]+=1
            paths=[pattern.format(p=pid) for pattern in q['表示先'].split() for pid in (PEOPLE if '{p}' in pattern else [''])]
            assert paths and len(set(paths))==len(paths)
            for path in paths:
                p=DV/path
                assert p.is_file() and p.stat().st_size>0 and DV in p.resolve().parents,path
                if path not in files:
                    files[path]=digest(p)
            linked=''
            related=''
            measurement=''
            if g=='統合':
                linked=data['制作'][code]['V図版ID']
                related=data['制作'][code]['対象']
            if g=='図版':
                linked=rec['SA']
            if g=='局所':
                measurement=next(r['planes'] for r in cp if r['id']==code)
            part=refs.get(code,'') if g in ('統合','局所') else ''
            assert set(part.split())<=regions
            subject=code+'　'+title
            if g=='局所':
                subject+='<br>'+str(len(measurement.split()))+'面'
            refs_md='<br>'.join('['+labels(path)+']('+path+')' for path in paths)
            if g=='局所':
                refs_md='<br>'.join('['+pid+'の平面ID]('+pid+'/r09/internal/cp-index.csv)' for pid in PEOPLE)
            assert all('|' not in s and s for s in (subject,status,checked,remaining))
            doc[-1]+=f'\n|**{subject}**<br>{status}|{checked}|{remaining}|{refs_md}|'
            content.append(dict(表=g,ID=code,対象=title,扱い=status,確認した範囲=checked,不足と境界=remaining,
                                制作表の対象=related,関連ID=linked,関連部位=part,立位の平面=measurement,証拠=' '.join(paths),
                                出典=links[g],制作表=links['制作'] if g=='統合' else ''))
    (DV/'EVIDENCE.md').write_text('\n\n'.join(doc)+'\n')
    table(DV/'coverage.csv',content)
    out=dict(sources=ledger,rows=len(content),sa_v_pairs=74,rows_by_table=dict(tally),
             standing_per_person=dict(assignments=assigned,unique=unique,all_planes=182),
             evidence=files,results={k:digest(DV/k) for k in ('coverage.csv','EVIDENCE.md','qa/coverage-notes.tsv')})
    json_save(QA/'coverage-sources.json',out)
    print(len(content),dict(tally),len(files),'sources',assigned,unique)


if __name__=='__main__':
    emit()
