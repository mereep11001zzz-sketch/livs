"""Four unretimed Win64 sequences. Retain frame numbers and an actual still per shot."""
from pathlib import Path
import csv,json,sys,subprocess,shutil
lower='--lower' in sys.argv
if lower:sys.argv.remove('--lower')
dest=Path(__file__).resolve().parents[1]/'evidence'/('lower52' if lower else 'temple51')
body=Path(sys.argv[1])/'body'
shots=[('groom','swing-2-0-0'),('drape','fall-0-0'),('groom','swing-3-0-0'),('groom','swing-3-1-0')]
cmd=[sys.argv[2],'-v','error','-n']
with (dest/'short.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('suite stage first last output_start'.split())
    for i,(suite,tag) in enumerate(shots):
        folder=body/suite
        batch=[r['n'] for r in map(json.loads,(folder/'run.jsonl').read_bytes().splitlines()) if r.get('stage')==tag and r['event']=='frame']
        assert len(batch)==72 and batch==list(range(batch[0],batch[0]+72))
        w.writerow([suite,tag,batch[0],batch[-1],i*72])
        shutil.copyfile(folder/('%04d.jpg'%batch[19]),dest/('clip-%d.jpg'%i))
        cmd+=['-framerate','30','-start_number',str(batch[0]),'-t','2.4','-i',str(folder/'%04d.jpg')]
filters=''.join(f'[{i}:v]' for i in range(4))+'concat=n=4:v=1:a=0[out]'
subprocess.run(cmd+['-filter_complex',filters,'-map','[out]','-an','-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-crf','18','-movflags','+faststart',str(dest/'short.mp4')],check=True)
