"""Build independent MRI-proxy group J after H/I comparison. Retain earlier files."""
import pathlib,json
P=pathlib.Path(__file__).resolve().parent
exec((P/'build.py').read_text().split("if __name__=='__main__':")[0])
# choose modest volume adjustment using the same free exterior degrees as H/I, after old outer volume only
target=oldpart.sum()
def gridvol(a):return ((outer(X,Y,Z,a)<0)&(clip<0)).sum()*STEP**3-target
a=brentq(gridvol,-.05,.05,xtol=.00015)
r=make('J',a,1.,1.)
(P/'J-results.json').write_text(json.dumps(r,indent=2)+'\n')
print({x:r[x] for x in ['mass_difference_kg','new_partition_L','outside_voxel_volume_L','outer_partition_error_ml']})
