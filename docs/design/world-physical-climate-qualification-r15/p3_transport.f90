program test
implicit none
real :: T,p,mu,dv,kap
integer :: i,j
do i=0,6
T=223.15+15*i
do j=0,4
p=50000.+12500*j
mu     = 1.496e-6*T**1.5/(T+120.)
dv     = 8.794e-5*T**1.81/p
kap    = 1.414e+3*mu
write(*,'(5ES26.17)') T,p,mu,dv,kap
enddo
enddo
end program
