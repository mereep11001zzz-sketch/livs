import csv,sys
from collections import defaultdict
rows=list(csv.DictReader(open(sys.argv[1])))
print(len(rows),'rows')
for tag in ['M0','M1','F0','F1']:
 for s in '123':
  subset=[row for row in rows if row['rig_lod']==tag and row['style']==s]
  print(tag,s,*['%.2f'%max(float(row[c]) for row in subset) for c in ['max_root_mm','roots_gt_1mm','binding_pairs','shaft_pairs','lining_pairs','edge_depth_mm']])
