// R06 supplementary frozen column regression, independent scalar algebra.
// No climate state changes; same mean optical depth does not mean same transmission.
const SIG=5.670374419e-8;
const m=[4000,4000,2200], tempC=[12,-20,-53], surfaceC=17;
const B=t=>SIG*(t+273.15)**4;
const dry=(1.71-Math.log(.18));
const sum=x=>x.reduce((a,b)=>a+b,0);
function run(mode,q){
 const bands=mode==="grey"?[[1,1,1]]:[[.25,.07,.18],[.75,(1-.25*.07)/.75,(1-.25*.18)/.75]];
 let OLR=0,down=0,escape=0,heating=[0,0,0];
 for(const [w,sd,sw] of bands){
   const tr=m.map((v,i)=>Math.exp(-(sd*dry*v/sum(m)+sw*.037*q[i])));
   const U=[0,0,0], D=[0,0,0];
   let fd=0;for(let i=2;i>=0;i--){D[i]=fd;fd=tr[i]*fd+(1-tr[i])*w*B(tempC[i]);}
   let fu=w*B(surfaceC);for(let i=0;i<3;i++){U[i]=fu;fu=tr[i]*fu+(1-tr[i])*w*B(tempC[i]);}
   for(let i=0;i<3;i++)heating[i]+=(1-tr[i])*(U[i]+D[i]-2*w*B(tempC[i]));
   OLR+=fu;down+=fd;escape+=w*tr.reduce((a,b)=>a*b,1);
 }
 return {mode,q_kg_m2:q,OLR_W_m2:OLR,surface_down_LW_W_m2:down,direct_surface_escape_percent:100*escape,layer_net_heating_W_m2:heating,closure_error_W_m2:B(surfaceC)-down-OLR-sum(heating)};
}
const wet=[30,8,1],dryQ=[0,0,0];
const cases=[run("grey",wet),run("band",wet),run("grey",dryQ),run("band",dryQ)];
const result={scope:"synthetic frozen column, no calibration or climate response; R06 scalar independent regression",r06_fixed_commit:"c685cfea12185affbf0c018d12059261c1653c4d",surface_C:surfaceC,layer_C:tempC,dry_mass_kg_m2:m,cases,wet_difference_band_minus_grey:{OLR:cases[1].OLR_W_m2-cases[0].OLR_W_m2,surface_down_LW:cases[1].surface_down_LW_W_m2-cases[0].surface_down_LW_W_m2},dry_difference_band_minus_grey:{OLR:cases[3].OLR_W_m2-cases[2].OLR_W_m2},numeric_ledger_pass:cases.every(x=>Math.abs(x.closure_error_W_m2)<1e-10),spectral_accuracy_verified:false};
console.log(JSON.stringify(result,null,2));
