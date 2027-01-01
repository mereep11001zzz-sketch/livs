import evaluate as E, motion_r04 as M, numpy as np,json,math
from pathlib import Path
D=Path(__file__).parent
E.EPS=.001
def main():
 rows=[]
 for v in E.X['variants']:
  for s in v['seats']:
   child=s['settings']['footrest']>0
   q=M.solve(v,s,child,.25)
   rows.append({'seat':s['seat_id'],'profile':s['hypothetical_profile_id'],'changed_footrest':child,'result':q})
   print(s['seat_id'],q['status'],q['initial_candidates'],flush=True)
 (D/'strict-refined-results.json').write_text(json.dumps({'scope':'1mm proxy spatial sampled search; unchanged dimensions; child 25cm shifted footrest separate candidate','rows':rows},indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist())+'\n')
if __name__=='__main__':main()
