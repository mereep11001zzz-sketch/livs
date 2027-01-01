program driver
use module_mp_wsm6,only:wsm6,wsm6init
implicit none
integer::n,k,j,steps
real::dt,tt,pp,rr,dz
real,allocatable::th(:,:,:),v(:,:,:),c(:,:,:),r(:,:,:),i(:,:,:),s(:,:,:),gra(:,:,:),den(:,:,:),pii(:,:,:),p(:,:,:),delz(:,:,:)
real,allocatable::rc(:,:,:),ri(:,:,:),rs(:,:,:)
real::rain(1,1),rn(1,1),snow(1,1),sn(1,1),gp(1,1),gn(1,1),sr(1,1)
read(*,*) n,dt,steps
allocate(th(1,n,1),v(1,n,1),c(1,n,1),r(1,n,1),i(1,n,1),s(1,n,1),gra(1,n,1),den(1,n,1),pii(1,n,1),p(1,n,1),delz(1,n,1),rc(1,n,1),ri(1,n,1),rs(1,n,1))
do k=1,n
 read(*,*) tt,pp,rr,dz,v(1,k,1),c(1,k,1),r(1,k,1),i(1,k,1),s(1,k,1)
 p(1,k,1)=pp;den(1,k,1)=rr;delz(1,k,1)=dz
 pii(1,k,1)=(pp/100000.)**(287.05/1004.);th(1,k,1)=tt/pii(1,k,1)
enddo
gra=0.;rain=0.;rn=0.;snow=0.;sn=0.;gp=0.;gn=0.;sr=0.;rc=0.;ri=0.;rs=0.
call wsm6init(1.225,1000.,100.,4180.,1850.,0,.true.)
do j=1,steps
 call wsm6(th,v,c,r,i,s,gra,den,pii,p,delz,dt,9.81,1004.,1850.,287.05,461.5,273.15,461.5/287.05-1.,287.05/461.5,1.e-12,2834500.,2500800.,333700.,1.225,1000.,4180.,2106.,611.21,rain,rn,snow,sn,sr,graupel=gp,graupelncv=gn,has_reqc=0,has_reqi=0,has_reqs=0,re_cloud=rc,re_ice=ri,re_snow=rs,ids=1,ide=1,jds=1,jde=1,kds=1,kde=n,ims=1,ime=1,jms=1,jme=1,kms=1,kme=n,its=1,ite=1,jts=1,jte=1,kts=1,kte=n)
enddo
write(*,'(A,3ES25.16)') 'GROUND ',rain(1,1),snow(1,1),gp(1,1)
do k=1,n
 write(*,'(7ES25.16)') th(1,k,1)*pii(1,k,1),v(1,k,1),c(1,k,1),r(1,k,1),i(1,k,1),s(1,k,1),gra(1,k,1)
enddo
end program
