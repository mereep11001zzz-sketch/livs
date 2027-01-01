! Standalone support for WRF v4.5.2. Constants exact from module_model_constants.
module module_model_constants
real,parameter :: RE_QC_BG=2.49e-6, RE_QI_BG=4.99e-6, RE_QS_BG=9.99e-6
end module
module module_wrf_error
contains
subroutine wrf_debug(level,msg)
integer,intent(in)::level
character(*),intent(in)::msg
! diagnostic output only
if(level<0) print *,msg
end subroutine
end module
! WRF vector intrinsics standalone equivalent
subroutine vrec(out,inp,n)
integer,intent(in)::n
real,intent(out)::out(n)
real,intent(in)::inp(n)
out=1./inp
end subroutine
subroutine vsqrt(out,inp,n)
integer,intent(in)::n
real,intent(out)::out(n)
real,intent(in)::inp(n)
out=sqrt(inp)
end subroutine
