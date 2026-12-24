"""Final grooming pass and revised support cutaways. Match baseline poses and samples."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import *
from shoot import layers_only

def photograph(src,out,mode):
    out.mkdir(exist_ok=True,parents=True)
    for p in SUBJECTS:
        for recipe in (['mono'] if mode in ('release','before','glide','opening') else ['base','mono']):
            stem=p+'-'+recipe
            sc=load_source(src/(stem+'.blend'))
            def snap(label,cam,res=(840,400),spp=16):
                capture(sc,out/(stem+'-'+label+'.png'),cam,res,spp)
            if mode=='study':
                sc.frame_set(1)
                snap('front','front')
                snap('detail','detail')
                snap('oblique','oblique')
                snap('profile','profile',(756,504),20)
                for frame in ((12,14,37,63) if recipe=='mono' else (14,37,63)):
                    sc.frame_set(frame)
                    snap('pose%03d'%frame,'front',(640,304),12)
                if recipe=='base':
                    sc.frame_set(1)
                    layers_only(sc,snap)
            elif mode=='hero':
                sc.frame_set(1)
                snap('front-001','front',(1280,608),56)
            elif mode in ('release','before','glide','opening'):
                for frame in ({'release':(12,13,14,17),'before':(13,17),'opening':(11,20),'glide':(11,12,13,14,17,20)}[mode]):
                    sc.frame_set(frame)
                    snap('pose%03d'%frame,'front',(640,304),12)
                if mode!='opening':
                    sc.frame_set(14)
                    snap('closed','detail')
            else:
                raise ValueError(mode)
    print('PEAK_RSS_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)

if __name__=='__main__':
    src,out,mode=sys.argv[sys.argv.index('--')+1:]
    photograph(Path(src).resolve(),Path(out).resolve(),mode)
