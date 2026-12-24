"""Generate the independent F01 field, extract its surface, and export to NumPy."""
from pathlib import Path
import argparse
import numpy as np
from portrait import sculpt
from figure import axial, relaxed
from digits import hands, feet
from seams import build_body
from garments import underwear
from surface import package
from supports import refine
from outer_lid import compose
from alar_support import compose as shape_alar
from landmarks import export_points
from integration import integrate,check_archive

VERSION = 'DV01-08'


def main():
    cmd = argparse.ArgumentParser()
    cmd.add_argument('output',type=Path,help='A new destination for this revision')
    out = cmd.parse_args().output
    out.mkdir(parents=True,exist_ok=False)
    p,t = build_body([axial(),*hands(),*feet(),sculpt()])
    rest = relaxed(p)
    p = refine(rest)
    transport = {}
    frame2,clothes = underwear(p,t,transport)
    p,frame2 = compose(out,p,t,frame2)
    pre_alar = p
    p,frame2 = shape_alar(out,p,t,frame2)
    pre_surface = p
    p,frame2,clothes = integrate(out,p,t,frame2,clothes,transport)
    package(out/'surface.npz',p,t,frame2,clothes,rest)
    check_archive(out/'surface.npz')
    export_points(out/'landmarks.json',p,VERSION,rest,pre_alar,pre_surface)
    print('Standing bounds (mm)',p.min(axis=0),p.max(axis=0))


if __name__=='__main__':
    main()
