from pathlib import Path
import csv,numpy as np
P=Path(__file__).parent
r=list(csv.DictReader((P/'profiles.csv').open()));h={'M01':1800,'F01':1700}
bands=[('head',.90,.98),('shoulder-neck',.76,.90),('upper-lower-arm',.55,.76),('hand-hip',.38,.55),('leg',.08,.38)]
out=[]
for k in sorted({(a['person'],a['pair']) for a in r}):
 for label,lo,hi in bands:
  rr=[a for a in r if (a['person'],a['pair'])==k and a['threshold']=='32' and lo<=int(a['height_mm'])/h[k[0]]<hi]
  if not rr:continue
  v=[int(x['abs_width_difference_mm']) for x in rr]
  i=np.mean([float(x['edge_iou']) for x in rr])
  out.append({'person':k[0],'pair':k[1],'band':label,'z_fraction_lo':lo,'z_fraction_hi':hi,'sample_count':len(rr),'mean_row_overlap':round(float(i),4),'median_abs_envelope_width_delta_mm':round(float(np.median(v)),1),'max_abs_envelope_width_delta_mm':max(v)})
with (P/'bands.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
