import ctypes as C, numpy as np
def readgrid(file):
 n=C.CDLL('libnetcdf.so.22');nc=C.c_int()
 def ok(x):assert x==0,x
 ok(n.nc_open(str(file).encode(),0,C.byref(nc)))
 names={};meta={}
 for name in ['lon','lat','z']:
  vid=C.c_int();ok(n.nc_inq_varid(nc,name.encode(),C.byref(vid)))
  nd=C.c_int();ok(n.nc_inq_varndims(nc,vid,C.byref(nd)));di=(C.c_int*nd.value)();ok(n.nc_inq_vardimid(nc,vid,di))
  shape=[]
  for d in di:
   l=C.c_size_t();ok(n.nc_inq_dimlen(nc,d,C.byref(l)));shape.append(l.value)
  a=np.empty(shape,np.float64);ok(n.nc_get_var_double(nc,vid,C.c_void_p(a.ctypes.data)))
  sf=C.c_double(1);rv=n.nc_get_att_double(nc,vid,b'scale_factor',C.byref(sf));sf=sf.value if rv==0 else 1.
  off=C.c_double(0);rv=n.nc_get_att_double(nc,vid,b'add_offset',C.byref(off));off=off.value if rv==0 else 0.
  missing=C.c_double(-32768);rv=n.nc_get_att_double(nc,vid,b'_FillValue',C.byref(missing));m=missing.value if rv==0 else None
  if m is not None:a[a==m]=np.nan
  a=a*sf+off;names[name]=a;meta[name]={'shape':shape,'scale_factor':sf,'offset':off,'fillvalue':m,'min':float(np.nanmin(a)),'max':float(np.nanmax(a))}
 attrs={}
 for key in ('title','source','remark','history','Conventions','description'):
  al=C.c_size_t()
  if n.nc_inq_attlen(nc,-1,key.encode(),C.byref(al))==0:
   v=C.create_string_buffer(al.value+1);rc=n.nc_get_att_text(nc,-1,key.encode(),v)
   if rc==0:attrs[key]=v.value.decode(errors='replace')
 ok(n.nc_close(nc));return names,meta,attrs
