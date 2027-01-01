import json,numpy as np
import moving_column as new
import moving_column_v3 as old
b=new.edges(48);j=int(np.searchsorted(b,1e-8));assert j+2<len(b)
m1=b[j]*.99;m2=b[j+1]*.99
# Use shared prescribed per-particle transfer, ensuring both move one interval.
dm=.12*b[j];print('bins',j,np.searchsorted(b,m1+dm),np.searchsorted(b,m2+dm))
assert np.searchsorted(b,m1+dm)==j+1 and np.searchsorted(b,m2+dm)==j+2
out=[]
for mod in (old,new):
 X=np.zeros((2,1,len(b),4));ov=np.zeros((2,1,8));L=np.zeros(17)
 n1,n2=1e-9,1e9
 mod.add(X[1,0],ov[1,0],n1,m1,.25*m1,.25*m1/400,b,L[1:2])
 mod.add(X[1,0],ov[1,0],n2,m2,.25*m2,.25*m2/400,b,L[1:2])
 D=np.ones(X.shape[:3]);actual=mod.grow(X,ov,b,D,1,True,np.array([(n1+n2)*dm]),L)
 expected=np.array([n1,n1*(m1+dm),n1*.25*m1,n1*.25*m1/400])
 x=X[1,0,j+1]
 row=dict(model=mod.__name__,expected=expected.tolist(),actual=x.tolist(),transfer=actual.tolist(),relative_error=(abs(x-expected)/expected).tolist())
 out.append(row);print(row)
json.dump(out,open('cancellation-results.json','w'),indent=2)
