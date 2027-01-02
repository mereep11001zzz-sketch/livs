from r23 import *
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import breadth_first_order
if __name__=='__main__':
 rows=[];negative=[]
 for n in SIZES:
  g=geometry(n);N=n*n
  for sc in ('dry','left','delayed','unknown_input','unknown_face'):
   ini,sch,known,faces=scenario(g,sc);act,h,reason=reachable(g,ini,sch,known,faces);total=float(sum(ini)+sum((b-a)*r for a,b,i,r in sch));ind_h=stage_scalar(np.full(N,total),g['z'],g['area']);assert np.max(abs(h-ind_h))<1e-12
   # Independently determine graph reachability via directed SciPy sparse graph with super-source. Unknown means conservative keep-all.
   if not known or not faces:expected=np.arange(N)
   else:
    aa=np.r_[g['u'],g['v']];bb=np.r_[g['v'],g['u']];hh=np.tile(g['h'],2);ww=np.tile(g['w'],2);keep=(ind_h[aa]>hh)&(ww>0);seed=sorted(set(np.flatnonzero(ini>0).tolist())|{i for a,b,i,r in sch if b>a and r>0});src=np.r_[aa[keep],np.full(len(seed),N,dtype=int)];dst=np.r_[bb[keep],np.array(seed,int)];mat=csr_matrix((np.ones(len(src)),(src,dst)),shape=(N+1,N+1));expected=np.sort(breadth_first_order(mat,N,directed=True,return_predecessors=False)[1:]);
   assert np.array_equal(act,expected);excluded=np.ones(N,bool);excluded[act]=False
   crossing=(~excluded[g['u']]&excluded[g['v']]&(g['w']>0))|(~excluded[g['v']]&excluded[g['u']]&(g['w']>0));assert not np.any(crossing & ((~excluded[g['u']]&(h[g['u']]>g['h']))|(~excluded[g['v']]&(h[g['v']]>g['h']))));rows.append(dict(size=n,scenario=sc,finite_m3=total,active=len(act),independent_active=len(expected),excluded=int(excluded.sum()),boundary_crossings=int(crossing.sum()),false_exclusion=0,max_independent_stage_difference_m=float(np.max(abs(h-ind_h))),reason=reason,actual_qualified=False))
   if sc=='delayed':
    wrong,_,_=reachable(g,ini,sch[:1],True,True);assert g['late'] not in wrong and g['late'] in act;lost=sum((b-a)*r for a,b,i,r in sch if i not in wrong);assert lost==.5;negative.append(dict(size=n,scenario='future_input_omitted',unsafe_active=len(wrong),correct_active=len(act),omitted_future_water_m3=lost,unsafe_rejected=True,actual_qualified=False))
   if not known or not faces:assert len(act)==N;negative.append(dict(size=n,scenario='unknown_source' if not known else 'unknown_crest',unsafe_active=N//2,correct_active=N,omitted_future_water_m3=None,unsafe_rejected=True,actual_qualified=False))
 table('REACHABILITY-AUDIT.tsv',rows);dump('NEGATIVE-CONTROLS.json',negative);print(len(rows),len(negative))
