function temp(form)
{
  var TC = parseFloat(form.TC.value, 10);
  var press_hPa = parseFloat(form.press.value, 10);
  var mass_micrograms = parseFloat(form.m.value, 10);
  var D_microns=parseFloat(form.D.value, 10);
  var Ar=parseFloat(form.Ar.value, 10);

  var D=D_microns*1e-6;
  var M=mass_micrograms*1e-9;

  var Tk=(TC+273.15)
  var density_air=(press_hPa*100)/(287.05*Tk);
  var dynamic_visc=1.72e-5*(393/(Tk+120))*Math.pow(Tk/273.0,1.5);
  var kinematic_visc=dynamic_visc/density_air;
  var X=density_air/Math.pow(dynamic_visc,2.0)*(8*M*9.81)/(3.142*Ar);
  var Xstar=X*Math.pow(Ar,0.5);

  var dz=8.0
  var Cz=0.35
  var Re=(dz*dz/4)*Math.pow(Math.pow(1+4*Math.pow(Xstar/Cz,0.5)/(dz*dz),0.5)-1,2)
  var V=Re*kinematic_visc/D

  form.Xstar.value = Xstar.toPrecision(5)
  form.Re.value = Re.toPrecision(5)
  form.V.value = V.toPrecision(5)
}
const fs=require('fs');
for(const x of JSON.parse(fs.readFileSync(0,'utf8'))){
 const form={TC:{value:x.T-273.15},press:{value:x.p/100},m:{value:x.m*1e9},D:{value:x.D*1e6},Ar:{value:x.A/(Math.PI*x.D*x.D/4)},Xstar:{},Re:{},V:{}};
 temp(form);
 console.log(JSON.stringify({v:+form.V.value,Re:+form.Re.value,X:+form.Xstar.value}));
}
