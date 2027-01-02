import argparse,pathlib,json
from plan_oracle import ray_mm,fraction_slab,ray_float
from verify_frontier_r23 import jwrite
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',type=pathlib.Path,required=True);p.add_argument('--native',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 inp=[list(map(int,x.split())) for x in a.input.read_text().splitlines() if x.strip() and not x.lstrip().startswith('#')]
 out=[json.loads(x) for x in a.native.read_text().splitlines()];assert len(inp)==len(out)
 fails=[];old=[]
 for i,(v,r) in enumerate(zip(inp,out)):
  x,y,rect=v[:2],v[2:4],v[4:];hit=ray_mm(x,y,rect);fr=fraction_slab(x,y,rect)
  if r['input']!=v or r['hit']!=hit or fr!=hit or ray_mm(y,x,rect)!=hit:fails.append({'index':i,'input':v,'native':r,'orientation':hit,'fraction':fr})
  fp=ray_float([q/1000 for q in x],[q/1000 for q in y],[q/1000 for q in rect])
  if fp!=hit:old.append({'input':v,'old_decimal_float':fp,'exact':hit})
 j={'checks':len(inp)*4,'inputs':len(inp),'failures':fails,'old_decimal_float_differences':old}
 jwrite(a.out,j);print(j);raise SystemExit(bool(fails))
