from fractions import Fraction as F
from pathlib import Path
import csv,math
P=Path(__file__).parent
def time(s):
 h,m=map(int,s.split(':'));return h*60+m
def fmt(n):
 h,m=divmod(round(float(n)),60);return f'{h%24:02}:{m:02}'+(f'+{h//24}日' if h>=24 else '')
D=F(185);factor=F(6,5);q=[]
for x in csv.DictReader((P/'daily-scenarios.tsv').open(),delimiter='\t'):
 a,b,c=map(time,[x['anchor_w'],x['appointment_start_w'],x['appointment_end_w']])
 pre=F(x['before_elapsed_real_min'])*factor*1440/D
 inside=F(x['inside_attention_real_min'])*factor
 slot=F(x['inside_slot_world_min'])
 extra=max(F(0),inside*1440/D-slot)
 before_need=math.ceil(pre+15)
 prev_time=b-before_need
 early=max(0,a-prev_time)
 deferral=max(F(0),inside-slot*D/1440)
 q.append(dict(id=x['id'],name=x['name'],earlier_start_world_min_for_15w_buffer=early,latest_start_with_buffer=fmt(min(a,prev_time)),extra_slot_world_min_if_do_all=round(float(extra),3),direct_real_minutes_to_defer_if_fixed_slot=round(float(deferral),3),status='alternative_candidates_not_forced_wake_or_automatic_overtime'))
with (P/'3h05-high-adaptations.tsv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(q[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(q)
