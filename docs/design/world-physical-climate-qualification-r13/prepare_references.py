import pathlib,hashlib,json,re,numpy as np
r=pathlib.Path('../refs'); p=pathlib.Path('.')
def rec(f,url):return dict(path=str(f.relative_to(r)),url=url,bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
source=r/'module_mp_p3.F';s=source.read_text();orig=s.splitlines()
# Extract density formula and bulk density subroutine verbatim, enclosing them in a minimal driver.
start=next(i for i,x in enumerate(orig) if 'Ri        = -(0.5e+6*D_c)' in x)
end=next(i for i in range(start,len(orig)) if 'endif' in orig[i])
snippet='\n'.join(orig[start:end+1])
bulk=re.search(r'(?im)^ subroutine calc_bulkRhoRime\(.*?^ end subroutine calc_bulkRhoRime',s,re.S).group()
driver='''! Extracts from WRF v4.5.2 module_mp_p3.F (see REFERENCES.json)
module isolated_p3
implicit none
real, parameter :: rho_rimeMin=50., rho_rimeMax=900.,qsmall=1.e-14
contains
subroutine density(T,D_c,V_impact,rhorime_c)
real,intent(in)::T,D_c,V_impact
real,intent(out)::rhorime_c(1)
real::Ri,iTc
integer,parameter::iice=1
iTc=1./min(-0.001,T-273.15)
'''+snippet+'\nend subroutine\n'+bulk+'''
end module
program p3_driver
use isolated_p3
real::T,D,V,r(1),m,mr,vr,rr
integer::ios
do
 read(*,*,iostat=ios) T,D,V,m,mr,vr
 if(ios/=0)exit
 call density(T,D,V,r)
 call calc_bulkRhoRime(m,mr,vr,rr)
 write(*,'(4ES26.17)')r(1),mr,vr,rr
enddo
end program
'''
(p/'p3_extracted.f90').write_text(driver)
html=(r/'hw10.html').read_text()
js=re.search(r'function temp\(form\).*?\n}',html,re.S).group()
(p/'hw10_reference.js').write_text(js+'''
const fs=require('fs');
for(const x of JSON.parse(fs.readFileSync(0,'utf8'))){
 const form={TC:{value:x.T-273.15},press:{value:x.p/100},m:{value:x.m*1e9},D:{value:x.D*1e6},Ar:{value:x.A/(Math.PI*x.D*x.D/4)},Xstar:{},Re:{},V:{}};
 temp(form);
 console.log(JSON.stringify({v:+form.V.value,Re:+form.Re.value,X:+form.Xstar.value}));
}
''')
base='https://raw.githubusercontent.com/GRIPS-code/cloud_rad_scheme/fe1faba475479c873c88bc98755bcb8c5bb911b1/'
meta=[rec(source,'https://raw.githubusercontent.com/wrf-model/WRF/a8eb846859cb39d0acfd1d3297ea9992ce66424a/phys/module_mp_p3.F'),rec(r/'hw10.html','https://www.met.reading.ac.uk/~sws04cdw/fallspeed_calc.html')]
tables={}
for f in sorted(r.glob('*/data/MIR/*/Rough050/isca.dat')):
 a=np.loadtxt(f); h=f.parent.parent.name
 # geometry is invariant with wavelength; preserve the shortest wavelength and 0.55-ish as optical evidence;
 # check all wavelengths before reduction.
 w=np.unique(a[:,0]);t=a[a[:,0]==w[0]][:,1:4]
 err=max(float(np.max(np.abs(a[a[:,0]==z][:,1:4]-t)/np.maximum(t,1e-30))) for z in w)
 print(h,err)
 z=w[np.argmin(abs(w-.55))]; b=a[a[:,0]==z]
 t=b[:,1:4]; tables[h]=dict(D_um=t[:,0].tolist(),V_um3=t[:,1].tolist(),A_um2=t[:,2].tolist(),wavelength_um=float(z),Qext=b[:,4].tolist(),ssa=b[:,5].tolist(),g=b[:,6].tolist(),geometry_repeat_error=err)
 meta.append(rec(f,base+str(f.relative_to(r).parts[1] and pathlib.Path(*f.relative_to(r).parts[1:]))))
json.dump(tables,open('yang-geometry.json','w'),indent=2)
json.dump(dict(inputs=meta,archive=rec(r/'yang.tar.gz','https://codeload.github.com/GRIPS-code/cloud_rad_scheme/tar.gz/fe1faba475479c873c88bc98755bcb8c5bb911b1'),papers=['https://doi.org/10.1175/JAS-D-14-0065.1','https://doi.org/10.1175/2010JAS3379.1','https://doi.org/10.1175/JAS-D-16-0224.1','https://doi.org/10.1175/JAS-D-23-0122.1','https://acp.copernicus.org/articles/24/5989/2024/','https://doi.org/10.1029/2024MS004478']),open('REFERENCES.json','w'),indent=2)
