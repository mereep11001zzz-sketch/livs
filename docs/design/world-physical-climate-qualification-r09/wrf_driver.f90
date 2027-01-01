program wrf_column
use module_mp_kessler
implicit none
integer :: n,k,it,nt,i
real :: dt, duration, tK, pp, rhod, zi, qvi,qci,qri, wt0, wt
real,allocatable :: t(:,:,:),qv(:,:,:),qc(:,:,:),qr(:,:,:),rho(:,:,:),pii(:,:,:),z(:,:,:),dz8w(:,:,:)
real :: rain(1,1),rainv(1,1),dz
read(*,*) n,dt,duration
allocate(t(1,n,1),qv(1,n,1),qc(1,n,1),qr(1,n,1),rho(1,n,1),pii(1,n,1),z(1,n,1),dz8w(1,n,1))
do k=1,n
 read(*,*) zi,tK,pp,rhod,qvi,qci,qri
 z(1,k,1)=zi;rho(1,k,1)=rhod;pii(1,k,1)=(pp/100000.)**(287./1004.)
 t(1,k,1)=tK/pii(1,k,1);qv(1,k,1)=qvi;qc(1,k,1)=qci;qr(1,k,1)=qri
enddo
dz=z(1,2,1)-z(1,1,1);dz8w=dz;rain=0.;rainv=0.
wt0=sum((qv+qc+qr)*rho*dz8w)
nt=nint(duration/dt)
do it=1,nt
 call kessler(t,qv,qc,qr,rho,pii,dt,z,2.5e6,1004.,0.622,0.6112,17.67,29.65,273.15,1000.,dz8w, &
   rain,rainv,1,1,1,1,1,n,1,1,1,1,1,n,1,1,1,1,1,n)
 if(mod(it,max(1,nint(60./dt)))==0 .or. it==nt) then
  wt=sum((qv+qc+qr)*rho*dz8w)+rain(1,1)
  write(*,'(a,7(1x,es24.16))') 'H',real(it)*dt,sum(qv*rho*dz8w),sum(qc*rho*dz8w),sum(qr*rho*dz8w),rain(1,1),t(1,1,1)*pii(1,1,1),(wt-wt0)/wt0
 endif
enddo
do k=1,n
 write(*,'(a,5(1x,es24.16))') 'P',z(1,k,1),qv(1,k,1),qc(1,k,1),qr(1,k,1),t(1,k,1)*pii(1,k,1)
enddo
end program
