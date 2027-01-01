import csv,json,math,pathlib,sys
P=pathlib.Path
def r08(contract,layout):
 p=contract/'evidence'/layout/'trace.jsonl';rows=[[0,-1000,1100,-1000,1800,0,0,0]]
 for s in p.read_text().splitlines():
  q=json.loads(s);assert q['layout']==layout and q['peer_id']=='liv:w131-ren'
  assert q['A']['id']=='object:w141-fx01-A' and q['B']['id']=='object:w141-fx01-B'
  rows.append([q['tick'],*q['player'],*q['peer'],q['A']['angle'],q['B']['angle'],0])
 return rows
def r09(contract,layout):
 p=contract/'evidence'/layout/'render-ledger.tsv';rows=[]
 for i,q in enumerate(csv.DictReader(p.open(),delimiter='\t')):
  assert q['tick']==str(i) and q['layout']==layout
  assert q['player_id']=='liv:w131-aya' and q['peer_id']=='liv:w131-ren'
  assert q['door_A_id']=='object:w141-fx01-A' and q['door_B_id']=='object:w141-fx01-B'
  assert q['item_id']=='object:r09-household-box' and q['color_hex']=='9e7754'
  assert [float(q[k]) for k in ['half_x_mm','half_y_mm','half_z_mm']]==[250,400,250]
  quat=[float(q[k]) for k in ['qx','qy','qz','qw']]
  assert all(math.isfinite(float(q[k])) for k in ['x_mm','y_mm','z_mm','qx','qy','qz','qw'])
  assert abs(sum(x*x for x in quat)-1)<1e-4
  row=[q[k] for k in ['tick','player_x_mm','player_z_mm','peer_x_mm','peer_z_mm','door_A_angle_deg','door_B_angle_deg']]
  row += [1,q['item_id'],*[q[k] for k in ['x_mm','y_mm','z_mm','qx','qy','qz','qw','half_x_mm','half_y_mm','half_z_mm']],int(q['color_hex'],16)]
  rows.append(row)
 return rows
def heldout(rows):
 # Render-only position/orientation stress; not claimed as a simulated movement.
 result=[]
 for i in range(20):
  x=list(map(str,rows[(i*19)%len(rows)]));x[0]=str(i)
  x[9]=str(5630+(i%5)*460);x[10]=str(400+(i%3)*120);x[11]=str(650+(i%4)*390)
  a=(i*31%180)*math.pi/360
  x[12]='0';x[13]=repr(math.sin(a));x[14]='0';x[15]=repr(math.cos(a));result.append(x)
 return result
def write_rows(rows,p):p.write_text(''.join('\t'.join(map(str,z))+'\n' for z in rows))
if __name__=='__main__':
 c8,c9,out=map(P,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
 for l in ['A-alt78','B-full-test-room']:
  write_rows(r08(c8,l),out/(l+'-r08.tsv'))
  rows=r09(c9,l)
  write_rows(rows,out/(l+'-r09.tsv'))
  write_rows(heldout(rows),out/(l+'-heldout-render-only.tsv'))
  (out/(l+'-r09-render-ledger.raw.tsv')).write_bytes((c9/'evidence'/l/'render-ledger.tsv').read_bytes())
