"""Portable read-only check for the reviewed DV01 R09 deliverables (Python 3.12)."""
import base64,csv,gzip,hashlib,json,re
from functools import lru_cache
from pathlib import Path
from PIL import Image
import pymupdf as fitz

DV=Path(__file__).resolve().parents[1]
QA=DV/'qa'
BOOK=DV/'output'
PEOPLE=('M01','F01')


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def rows(p):
    with p.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


@lru_cache(None)
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def verify_pdf():
    meta=read(BOOK/'pdf/sources.json')
    path=BOOK/'pdf/review.pdf'
    ref=meta['verification']
    revision=meta['commit']
    assert meta['revision']=='r09' and re.fullmatch('[0-9a-f]{40}',revision) and not meta['draft']
    assert path.stat().st_size==ref['bytes'] and sha(path)==ref['sha256'] and not ref['layout']
    assert len(meta['figures'])==ref['pinned_sources']
    for key,f in meta['figures'].items():
        assert sha(DV.parents[1]/key)==f['sha256'],key
    with fitz.open(path) as doc:
        toc=doc.get_toc()
        assert len(doc)==len(meta['pages'])==len(toc)==ref['pages']==ref['toc']
        inside=0
        external=[]
        for i,(page,r) in enumerate(zip(doc,meta['pages'])):
            assert toc[i]==[1,r['title'],i+1]
            assert page.get_text().strip()
            for link in page.get_links():
                if link['kind']==fitz.LINK_GOTO:
                    assert 0<=link['page']<len(doc)
                    inside+=1
                else:
                    assert link['kind']==fitz.LINK_URI
                    address=link['uri']
                    repo='mereep11001zzz-sketch/livs/'
                    bases={'https://github.com/'+repo+s+'/' for s in ('blob','tree')}|{'https://raw.githubusercontent.com/'+repo}
                    base,=[x for x in bases if address.startswith(x)]
                    root=base+revision+'/docs/design/human-liv-g1-design-validation-r01/dv01'
                    if address==root:
                        assert base.endswith('/tree/')
                    else:
                        assert address.startswith(root+'/'),address
                        target=DV/address[len(root)+1:]
                        assert target.is_file() and DV in target.resolve().parents,address
                    external.append(address)
        assert inside==ref['internal_links'] and len(external)==ref['pinned_links']
        assert len(set(external))==ref['pinned_git_targets']
    return dict(pages=len(toc),sha256=sha(path),sources=len(meta['figures']),
                internal=inside,fixed=len(external),distinct_fixed=len(set(external)))


def verify_readers():
    head=read(BOOK/'portrait-check.json')
    cuts=read(BOOK/'browser-check.json')
    for d in (head,cuts):
        assert d['remote_requests']==d['js_errors']==d['mobile_overflow_px']==0
    assert sha(BOOK/'portraits.html')==head['sha256']
    data=(BOOK/'sections.html').read_bytes()
    def field(name):
        a=data.index(b'>',data.index(b'<script id="'+name+b'"'))+1
        return data[a:data.index(b'</script>',a)]
    catalog=json.loads(field(b'catalog'))
    raw=gzip.decompress(base64.b64decode(field(b'binary'),validate=True))
    assert hashlib.sha256(raw).hexdigest()==catalog['digest']==cuts['sha256']
    assert catalog['points']==cuts['points']==cuts['expected'] and cuts['planes']==3906
    assert catalog['count']==cuts['bodyCurves'] and cuts['recuts']==4
    return dict(portraits_file=sha(BOOK/'portraits.html'),sections_file=sha(BOOK/'sections.html'),
                payload=cuts['sha256'],html_controls='Recorded Chromium tests with offline set_content only')


def verify_saved(pid,cut,direct):
    root=DV/pid/'r09'
    src=root.parent/'source.blend'
    study=root/'study.blend'
    replay=read(QA/('replay-'+pid+'-r09.json'))
    meta=read(root/'readback.json')
    assert len(cut)==1
    for f,sig in cut[0]['input_sha256'].items():
        assert sha(root/f)==sig,f
    assert replay['person']==meta['person']==pid and replay['revision']==meta['revision']=='r09'
    assert replay['replay_audit_matches_source'] and replay['pose_signature_agreement']
    assert sha(src)==meta['source_sha256']==replay['source_sha256']
    assert sha(study)==meta['blend_sha256']==replay['study_sha256']
    for layer,report in [(src,'source-audit.json'),(study,'audit.json')]:
        audit=read(root/report)
        saved,=[r for r in direct['opened'] if DV/r['file']==layer]
        assert audit['sha256']==saved['sha256']==sha(layer)
        assert audit['status']=='no_findings_in_scope' and not any(audit['external'].values())
        assert not any(audit['issues'].values()) and not saved['libraries']
        assert saved['blender']==meta['blender']==replay['application']=='4.3.2'
        assert saved['initial_frame']==1
    cam=read(root/'cameras.json')
    # R01 had 70 entries. R02 added ten and isolated the depth of
    # eleven previously unused views without moving a camera.
    for i in range(2,10):
        assert sha(root.parent/f'r{i:02}/cameras.json')==meta['cameras_sha256']
    old=read(root.parent/'r01/cameras.json')
    first={r['view'] for r in rows(root.parent/'r01/renders.csv')}
    diff={k for k,v in old.items() if v!=cam[k]}
    assert len(old)==70 and len(diff)==11 and not (first&diff)
    assert {'body_front','body_left','body_right','body_back','art_head','art_body'}<=first
    for k in diff:
        assert old[k].keys()==cam[k].keys()
        assert {x for x in old[k] if old[k][x]!=cam[k][x]}<=set(('near_mm','far_mm'))
    index=rows(root/'renders.csv')
    assert len(index)==90 and len(cam)==80
    assert {(r['view'],int(r['frame'])) for r in index}=={(k,f) for k,c in cam.items() for f in c['frames']}
    for item in index:
        p=root/'renders'/item['file']
        assert item['study_sha256']==sha(study) and item['camera_sha256']==meta['cameras_sha256']
        assert sha(p)==item['png_sha256'] and item['samples']=='48'
        assert item['person']==pid and item['revision']=='r09' and int(item['n'])==cam[item['view']]['n']
        with Image.open(p) as im:
            assert im.mode=='RGBA' and im.size==(int(item['n']),)*2
            im.load()
    capture,=[r for r in direct['rendered'] if r['person']==pid]
    assert sha(DV/capture['file'])==capture['stored_sha256']
    assert capture['changed_pixels']==capture['max_channel_delta']==0 and len(set(capture['rgba_sha256']))==1
    repeat=read(QA/'reading-retest.json')['results'][pid]
    assert repeat['reject_different_hash_using_stub']
    assert repeat['reread']['record']==sha(root/'render-points.json')
    assert repeat['reread']['pixel_sha256']==repeat['rendered']['art_head']['pixel_sha256']
    for name,entry in repeat['rendered'].items():
        image=root/'renders'/('1-'+name+'.png')
        assert sha(image)==entry['original']
        with Image.open(image) as im:
            assert hashlib.sha256(im.tobytes()).hexdigest()==entry['pixel_sha256']
    for key,sig in repeat['recalculated'].items():
        assert sha(root/key)==sig,key
    totals=[0]*3
    for frame,n in [('1',182),('2',35)]:
        packet=cut[0]['frames'][frame]
        sheet=rows(root/'measure'/('sections-'+frame+'.csv'))
        actual=[len({d['plane'] for d in sheet}),len(sheet),sum(int(d['points']) for d in sheet)]
        assert actual==[packet[k] for k in ('planes','curves','points')] and actual[0]==n
        assert packet['verified'] and not packet['empty'] and packet['table_bad_rows']==0
        totals=[a+b for a,b in zip(totals,actual)]
    return dict(edit=sha(src),study=sha(study),cameras=len(cam),png=len(index),default_front_delta_px=0,
                planes=totals[0],loops=totals[1],points=totals[2])


def verify_evidence():
    evidence=read(QA/'coverage-sources.json')
    for key,sig in {**evidence['results'],**evidence['evidence']}.items():
        assert sha(DV/key)==sig,key
    total=rows(DV/'coverage.csv')
    assert len(total)==evidence['rows']==78 and len(set((d['表'],d['ID']) for d in total))==78
    assert len(rows(QA/'paired-views-r09.csv'))==230
    assert len(rows(QA/'support/pairs.csv'))==20 and len(rows(QA/'eye-light/summary.csv'))==72
    return dict(coverage=len(total),records=len(evidence['evidence']),revision_pairs=230,trial_pairs=20)


def run():
    if not __debug__:
        raise RuntimeError('Run without Python optimization so validation stays enabled.')
    section=read(QA/'section-test-r09.json')
    direct=read(QA/'open-files.json')
    assert section['verified']
    result={pid:verify_saved(pid,[q for q in section['studies'] if q['person']==pid],direct) for pid in PEOPLE}
    assert sum(result[p]['points'] for p in PEOPLE)==section['points']
    result.update(evidence=verify_evidence(),pdf=verify_pdf(),readers=verify_readers())
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=='__main__':
    run()
