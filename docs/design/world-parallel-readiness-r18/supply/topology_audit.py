from model import *
r=[]
for q in J(D/'PARTITION-CANDIDATES.json'):
 name=q['case'];z=fixtures()[name];lab=np.array(q['labels']);c,fs,ext=partition_graph(z,lab)
 # global equal-stage capacity independent of ownership or neutral groups; all area and each D4 physical face accounted.
 A=sum(a for h,v,a in c);totalfaces=z.shape[0]*(z.shape[1]-1)+z.shape[1]*(z.shape[0]-1)
 inter=sum(len(v) for v in fs.values());internal=int((lab[:,1:]==lab[:,:-1]).sum()+(lab[1:,:]==lab[:-1,:]).sum())
 assert A==z.size and inter+internal==totalfaces and all(np.all(x[:,1]>0) for x in fs.values())
 for h in np.linspace(z.min(),z.max()+1,9):
  direct=float(np.maximum(h-z,0).sum());group=sum(volume(h,g) for g in c);err=abs(group-direct);assert err<1e-10
  r.append(dict(case=name,partition=q['partition'],height_m=float(h),global_capacity_m3=direct,partition_capacity_m3=group,capacity_error_m3=err,physical_faces=totalfaces,inter_node_faces=inter,internal_faces=internal,area_m2=A,actual_qualified=False))
write('MEASURED-TOPOLOGY-AUDIT.tsv',r)
