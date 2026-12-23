"""M01 の空シーンから編集原本と検査記録を組み立てる。"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'

from argparse import ArgumentParser
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

import anatomy, stance
from landmarks import write_json
import nets
from pose import abduct

HERE = Path(__file__).resolve().parent


def generate(out, work):
    # 単純化処理で眼瞼や指間を消さないよう、先に採取間隔を領域別に定める。
    V,Q,T = nets.build(anatomy.body, anatomy.detail,
                       [(-399.,399.),(-188.,248.),(-25.,1840.)],scale=1.22)
    assert nets.topology(V,Q,T,'Body') == (2,0,True)
    V = nets.relax(V,Q,T,[.73,.66,.55,.47,.34],n=5)
    V[:,2] = np.maximum(V[:,2],0.)
    V[:,2] += (1800.-np.max(V[:,2])) * anatomy.ease(V[:,2],1784.,1799.4)
    Vtr,Qtr,Ttr = nets.build(anatomy.underwear, anatomy.cloth_detail,
                             [(-226.,226.),(-186.,185.),(728.,1088.)],scale=1.14,name="Trunks")
    # 3 つの開口部を持つ布に裏面と縁を与えた閉殻。
    assert nets.topology(Vtr,Qtr,Ttr,'Trunks') == (-2,0,True)
    Vtr = nets.relax(Vtr,Qtr,Ttr,[.64,.56,.48,.41,.35],n=5)
    A = abduct(V,Q,T)
    write_json(V,out/'landmarks.json')
    stance.apply(V,A,Vtr)
    archive = work/'form.npz'
    np.savez(archive,V=V,Q=Q,T=T,Vtr=Vtr,Qtr=Qtr,Ttr=Ttr,A=A)
    return archive


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path,help='空の出力先')
    p.add_argument('--blender',default='blender')
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        p.error('出力先は空のディレクトリにしてください')
    cmd = [args.blender,'-b','--factory-startup','--disable-autoexec','-t','2']
    run = ['--python-exit-code','1','-P']
    with TemporaryDirectory(dir=out) as tmp:
        archive = generate(out,Path(tmp))
        subprocess.run([*cmd,*run,HERE/'studio.py','--',archive,out],check=True)
    subprocess.run([*cmd,out/'source.blend',*run,HERE/'verify.py','--',out/'reopen.json'],check=True)


if __name__=='__main__':
    main()
