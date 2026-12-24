"""Archive integrity and selected invariants. Fail loudly on broken links between the evidence sets."""
from atlas import *
import gzip,collections,subprocess

def digest_file(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def checked(path,count=None):
    rows=table(ROOT/path)
    if count is not None:
        assert len(rows)==count,(path,len(rows),count)
    assert rows and all(None not in r and None not in r.values() for r in rows),path
    return rows

def check_archive():
    manifest=(ROOT/'SHA256SUMS').read_text().splitlines()
    names=[line[66:] for line in manifest]
    assert len(names)==len(set(names))
    assert all(len(line)>66 and line[64:66]=='  ' and not Path(line[66:]).is_absolute()
               and '..' not in Path(line[66:]).parts for line in manifest)
    reference=json.loads((ROOT/'inputs/registration.json').read_text())
    assert digest_file(ROOT/reference['path'])==reference['sha256']
    count=collections.Counter()
    for key in names:
        path=ROOT/key
        assert path.is_file() and not path.is_symlink() and path.stat().st_size
        if path.suffix=='.png':
            with Image.open(path) as im:
                im.verify()
        elif path.suffix=='.json':
            json.loads(path.read_text())
        elif key.endswith('.json.gz'):
            obj=json.loads(gzip.decompress(path.read_bytes()))
            assert '1/L50' in obj and '1/horizontal' in obj
        elif path.suffix=='.csv':
            checked(key)
        count[path.suffix]+=1
    print('FILES',sorted(count.items()))
    base=checked('data/sweep.csv',144)
    assert all(r['valid_contact']==r['preview_contact']==r['closure_valid']==r['far_identical']=='1' for r in base)
    assert all(float(r['outer_angle_deg'])<=20 and float(r['min_globe_mm'])>=-.005
               and float(r['max_back_mm'])<=.20 and not int(r['zero_tri']) for r in base)
    assert json.loads((ROOT/'data/exceptions.json').read_text())==[]
    measurements=checked('data/eyes.csv',288)
    profiles=checked('data/width-curves.csv',72*61)
    for r in measurements:
        if r['case'] in ('base','mono','partial'):
            assert r['visibility']=={'base':'111','mono':'000','partial':'001'}[r['case']]
    for r in profiles:
        assert bool(int(r['visible']))==bool(r['visible_mm'])
    for r in checked('data/axes/targets.csv',288):
        assert r['fixed_area_same']==r['fixed_rgb_same']=='1'
    assert all(r['distinct_endpoints']==r['fixed_outer_shape']=='1' for r in checked('data/axes/sensitivity.csv',128))
    assert all(r['ok']=='1' for r in checked('data/edits/edits.csv',159))
    assert all(float(r['outline_mm'])<=.4 and float(r['shared_mm'])<=.001 for r in checked('data/edits/drag.csv',34))
    for r in checked('data/lod.csv',30):
        assert float(r['margin_chord_err_mm'])<=.4 and r['preview_contact']=='1'
    for r in checked('data/preview/preview.csv',18):
        assert r['contact']=='1' and float(r['shared_mm'])==0
    samples=0
    for path in (ROOT/'data/scene').glob('*-times.csv'):
        rows=checked(path)
        assert len(rows) in (1,215) and rows[0]['mesh']==rows[-1]['mesh']
        samples+=len(rows)
        for r in rows:
            assert int(r['valid_contact'])==1 and float(r['rotation_error_deg'])<=.001
            assert not int(r['zero_tri']) and float(r['outer_angle_deg'])<=20
            if int(r['closed']):
                assert float(r['max_rim_distance_mm'])<=.01
    assert samples==1300
    assert all(int(r['self_pairs'])==0 and float(r['min_globe'])>=-.005 for r in checked('data/deep-support.csv',5200))
    assert all(not r['alerts'] for r in checked('data/focus/focus-times.csv',1720))
    for tag in ['release','glide']:
        for r in checked(f'data/{tag}/times.csv',430):
            assert r['valid_contact']=='1' and float(r['other_delta_mm'])==float(r['rim_delta_mm'])==0
        assert all(not r['issues'] for r in checked(f'data/{tag}/changed-support.csv'))
        traces=checked(f'data/{tag}/trace.csv',488)
        assert sum(float(r['backtrack_mm'])>0 for r in traces if r['case']=='focus')>0
        assert not any(float(r['backtrack_mm'])>0 for r in traces if r['case']==tag)
    reg=[r for r in checked('data/registration.csv',36) if r['kind']=='compare']
    assert sum(int(r['inside']) for r in reg)==31
    assert sum(int(r['inside']) for r in checked('data/focus/registration.csv',36) if r['kind']=='compare')==32
    for phase,n in [('originals',80),('focus',40)]:
        prefix='data' if phase=='originals' else 'data/focus'
        pairs=checked(prefix+'/sections/pairs.csv',n)
        assert not any(int(r['actual_globe_skin_pairs'])+int(r['support_globe_pairs']) for r in pairs)
        assert any(int(r['Orbit_Pad'])+int(r['Orbit_Lift']) for r in pairs)==(phase=='originals')
    for row in checked('data/reopen.csv',26):
        phase=row['phase']
        path=ROOT/phase/row['file']
        assert path.relative_to(ROOT).as_posix() in names
        dst=ROOT/'data'/('' if phase=='originals' else phase)/'mcp'/(path.stem+'.json')
        report=json.loads(dst.read_text())
        assert report['sha256']==digest_file(path)
        assert len(report['result']['report']['mesh_objects'])==23
    for folder,n in [('paired',4),('corner',2),('edge',2),('tone',2)]:
        paths=list((ROOT/folder).glob('*.blend'))
        assert len(paths)==n
        for path in paths:
            dst=ROOT/'data'/folder/'mcp'/(path.stem+'.json')
            assert digest_file(path)==json.loads(dst.read_text())['sha256']
    assert all(not r['status'] and float(r['max_edge'])<=.20 for r in checked('data/paired/paired.csv',8))
    for tag,name in [('corner','corners'),('edge','edges')]:
        assert all(r['geometry_ok']=='1' and abs(float(r['max_shift']))<=.50 for r in checked(f'data/{tag}/{name}.csv',4))
    assert all(float(r['max_old'])==float(r['rgb_old'])==0 for r in checked('data/edge/held.csv',2))
    checks=checked('data/docks.csv',344)
    assert all(r['at_skin']=='0' and r['at_orbit']=='17' and r['review']=='0' for r in checks)
    assert sum(int(r['rim_pairs']) for r in checks)==3573
    assert sum(int(r['socket_pairs']) for r in checks)==349
    for row in checked('data/tone/fixed.csv',2):
        assert float(row['maximum_fixed_rgb'])==0 and int(row['fixed_colors'])==5093
    assert table(ROOT/'data/tone/registration.csv')==table(ROOT/'data/edge/registration.csv')
    assert count['.blend']==40
    assert checked('action/registration.csv',36)==table(ROOT/'data/focus/registration.csv')
    for row in checked('action/fixed.csv',2):
        assert int(row['eye_states'])==430 and int(row['fcurves'])==272
        assert float(row['fixed_max'])==0 and int(row['fixed_colors'])==4543
        assert int(row['changed_colors'])==45568 and float(row['gaze_error'])<=.001
    axes={(r['subject'],r['case']):(r['mesh'],r['rig']) for r in checked('data/axes/targets.csv')}
    views=checked('data/axes/renders.csv',192)
    assert len({r['image'] for r in views})==192 and len({r['rgb_sha256'] for r in views})==190
    for r in views:
        frame=rgb(ROOT/'media/axes'/r['image'])
        assert (r['mesh'],r['geometry_and_nodes'])==axes[(r['subject'],r['case'])]
        assert frame.shape==(int(r['height']),int(r['width']),3)
        assert sha(frame)==r['rgb_sha256'],r['image']
    print('ARCHIVE',samples,'motion and static samples, 128 endpoint comparisons, 159 edit checks')
    print('EXPECTED NEGATIVES initial 31/32 landmarks and intersecting baseline carriers retained')

def tone_match(folder,archive):
    stats=[]
    for p in SUBJECTS:
        label=p+'-tone-front.png'
        target=folder/label
        reference=ROOT/'media'/'tone'/label
        v,w=rgb(target),rgb(reference)
        stats.append(dict(image=label,reference_file=digest_file(reference),new_file=digest_file(target),
                          reference_rgb=sha(w),new_rgb=sha(v),**diff(v,w)))
        print('RGB',label,stats[-1]['pixels_changed'],'max',stats[-1]['max_rgb'],'mae',stats[-1]['mae_rgb'])
    write(archive/'tone-pixels.csv',stats)
    assert all(not row['pixels_changed'] for row in stats)

def replay(out):
    stats=[]
    for p in SUBJECTS:
        for label,reference in [(p+'-base-'+k+'-001.png','raw/'+p+'-base-'+k+'.png') for k in ('front','detail')]+[
                (p+'-mono-front-014.png','release/after/'+p+'-mono-pose014.png')]:
            file=out/'images'/label
            anchor=ROOT/'media'/reference
            v,w=rgb(file),rgb(anchor)
            row=dict(image=label,source=reference,reference_file=digest_file(anchor),new_file=digest_file(file),
                     reference_rgb=sha(w),new_rgb=sha(v),**diff(v,w))
            stats.append(row)
            print('RGB',label,row['pixels_changed'],'max',row['max_rgb'],'mae',row['mae_rgb'])
    write(out/'pixels.csv',stats)
    # Separate pixel equivalence, renderer file metadata, and the actual geometric contract.
    assert (out/'edits/edits.csv').read_bytes()==(ROOT/'data/edits/edits.csv').read_bytes()
    assert (out/'edits/signatures.json').read_bytes()==(ROOT/'data/edits/signatures.json').read_bytes()
    assert table(out/'lod.csv')==table(ROOT/'data/lod.csv')
    for name in ('relief','scan'):
        assert table(out/f'fresh/partial/{name}.csv')==table(ROOT/f'data/partial/{name}.csv')
    assert table(out/'fresh/focus/registration.csv')==table(ROOT/'data/focus/registration.csv')
    assert (out/'read/details.csv').read_bytes()==(out/'fresh/details.csv').read_bytes()
    assert table(out/'read/tone/fixed.csv')==table(out/'fresh/tone/fixed.csv')
    tone_match(out/'fresh/tone',out)
    for name in ('registration.csv','fixed.csv','links.csv'):
        assert (out/'fresh/action'/name).read_bytes()==(out/'read/action'/name).read_bytes()
    print('REBUILD 26 core, 10 static and 2 animated palette contracts, matched controls, exposure comparisons',len(stats)+2)
    assert all(r['pixels_changed']==0 for r in stats),'Pixel mismatch. Inspect pixels.csv before interpreting.'

if __name__=='__main__':
    if sys.flags.optimize:
        raise SystemExit('Do not disable Python assertions.')
    if len(sys.argv)==1:
        check_archive()
    else:
        replay(Path(sys.argv[1]))
