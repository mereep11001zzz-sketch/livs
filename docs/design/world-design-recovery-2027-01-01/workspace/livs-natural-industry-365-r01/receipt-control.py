from pathlib import Path
import csv
P=Path(__file__).resolve().parent
rows=[]
for arrival in [247,248]:
 stock=4;total_missed=0
 for day in range(245,250):
  start=stock;received=12 if day==arrival else 0;served=min(2,start+received);missed=2-served;stock=start+received-served
  assert start+received==stock+served
  total_missed+=missed
  rows.append(dict(arrival_day=arrival,day=day,stock_start=start,receipt=received,sales=served,lost_sales=missed,stock_end=stock))
 assert (total_missed,stock)==((0,6) if arrival==247 else (2,8))
with (P/'receipt-control.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
