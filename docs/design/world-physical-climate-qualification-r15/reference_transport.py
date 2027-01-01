import pathlib,subprocess,os,json,math
from vapor_physics import props,ventilation,growth_coefficient,saturation
src=pathlib.Path('WRF-P3-reference.F').read_text().splitlines()
# exact source expressions, replace only array inputs with scalar driver arguments
lines=src[2530:2539]
extract=[line.strip().replace('t(i,k)','T').replace('pres(i,k)','p') for line in lines if line.strip().startswith(('mu ','dv ','kap '))]
assert len(extract)==3,extract
f='''program test
implicit none
real :: T,p,mu,dv,kap
integer :: i,j
do i=0,6
T=223.15+15*i
do j=0,4
p=50000.+12500*j
'''+ '\n'.join(extract)+'''
write(*,'(5ES26.17)') T,p,mu,dv,kap
enddo
enddo
end program
'''
pathlib.Path('p3_transport.f90').write_text(f)
cp=pathlib.Path('../compiler').resolve();compiler=cp/'usr/bin/gfortran-14'
subprocess.run([str(compiler),'-B'+str(cp/'usr/lib/gcc/x86_64-linux-gnu/14')+'/', '-B/usr/lib/gcc/x86_64-linux-gnu/14/','-fdefault-real-8','-fdefault-double-8','p3_transport.f90','-o','p3_transport'],check=True)
data=subprocess.check_output(['./p3_transport'],text=True)
pathlib.Path('p3-transport-output.txt').write_text(data)
rows=[]
for l in data.splitlines():
 T,p,mu,dv,ka=map(float,l.split());a=props(T,p,0.,False)[:3]
 err=max(abs(v/u-1) for v,u in zip(a,(mu,dv,ka)))
 rows.append(dict(name='actual_P3_transport',T=T,p=p,expected=[mu,dv,ka],actual=list(a),error=err,passed=bool(err<1e-12)))
# Field et al. 2008 inferred mean and sensitivity range (not raw observations).
# test exact same X across candidate variables, use synthetic velocity chosen
# from dimensionless definition, not calibrated to ground precipitation.
for x in (13.2,14.9,16.6):
 T=268.15;p=80000.;D=0.001;m=math.pi/6*100*D**3;ev=.8*saturation(T,True)
 mu,dv,ka,rho,L,es,R=props(T,p,ev,True);V=(x/(mu/(rho*dv))**(1/3))**2*mu/(rho*D)
 for mode in (1,2,3,4):
  a=growth_coefficient(m,D,V,T,p,ev,True,mode)
  combined=a*R*m**(1/3)*1.5/(4*math.pi*D)
  rows.append(dict(name='Field_2008_aggregate_summary',X=x,mode=mode,combined=combined,reported_mean=1.3,sensitivity_range=[.6,1.9],within=bool(.6<=combined<=1.9),passed=None))
json.dump(rows,open('reference-results.json','w'),indent=2)
print('P3',sum(r['passed']==True for r in rows),max(r.get('error',0) for r in rows))
print([r for r in rows if r.get('X')==14.9])
