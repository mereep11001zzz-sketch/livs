"""Field-by-field regression of current deliverables. Keep notes and timings out of geometry keys."""
from atlas import *

def compare(out):
    data=out/'data'
    media=out/'media'
    source=ROOT/'data'
    rows=[]
    for path in sorted((ROOT/'media').rglob('*.png')):
        name=path.relative_to(ROOT/'media')
        other=media/name
        a,b=rgb(path),rgb(other)
        rows.append(dict(file=name.as_posix(),baseline=sha(a),rebuilt=sha(b),**diff(a,b)))
    write(out/'all-pixels.csv',rows)
    changes=[r for r in rows if r['pixels_changed']]
    print('PNG',len(rows),'changed',len(changes))
    ignore={'fine_ms','preview_ms','ms_set_and_extract','quick_animated_build_s','step_and_extract_ms','build_and_manifest_s','render_s'}
    def extract(path):
        return [{k:v for k,v in r.items() if k not in ignore} for r in table(path)]
    names=['eyes','width-curves','registration','sweep','axes/sensitivity','axes/targets','axes/renders',
           'color-boundary','preview/preview','preview/pixels','glide/interval','glide/valleys',
           'focus/registration','focus/focus-times','focus/focus-links','paired/profile','paired/paired',
           'edge/edges','edge/held','edge/registration','corner/corners','corner/registration',
           'tone/fixed','tone/registration','tone/appearance']
    for phase in ('','focus/','release/','glide/','partial/','paired/'):
        names.extend(phase+'sections/'+stem for stem in ('pairs','hairs','support','rim-thickness'))
    for phase in ('release','glide'):
        names.extend(phase+'/'+stem for stem in ('times','changed-support','trace'))
    names.extend('scene/'+p.stem for p in sorted((source/'scene').glob('*-times.csv')))
    mismatch=[]
    for name in names:
        src=name+'.csv'
        if extract(source/src)!=extract(data/src):
            mismatch.append(src)
    if table(ROOT/'media/film-frames.csv')!=table(media/'film-frames.csv'):
        mismatch.append('film-frames.csv')
    print('TABLES',len(names)+1,'differences',mismatch)
    assert not mismatch and not changes, 'Inspect full log, regenerated ledgers and all-pixels.csv'

if __name__=='__main__':
    compare(Path(sys.argv[1]))
