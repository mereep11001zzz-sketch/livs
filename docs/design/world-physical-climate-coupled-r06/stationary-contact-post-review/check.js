// Reduced 1D periodic equatorial ring of R06; not the full spherical model.
const R=1250000,RD=287,dt=60,CP=1000,M0=4000,T0=280;
const sum=a=>a.reduce((s,v)=>s+v,0),mean=a=>sum(a)/a.length;
function run(n,mode,steps=1){
  const dx=2*Math.PI*R/n, x=Array.from({length:n},(_,i)=>Math.cos(2*Math.PI*i/n));
  const arr=f=>Array.from({length:n},(_,i)=>f(i)), right=i=>(i+1)%n,left=i=>(i+n-1)%n;
  let m=arr(i=>M0*(mode==='contact'?1+.01*x[i]:1));
  let T=arr(i=>mode==='contact'?T0*M0/m[i]:T0*(mode==='pressure'?1+.01*x[i]:1));
  let u=arr(()=>0),A=arr(i=>CP*m[i]*(T[i]-273.15));
  const mass0=sum(m), energy0=sum(A), p0=RD*M0*T0, amp0=sum(m.map((v,i)=>(v-mean(m))*x[i]));
  let maxCfl=0;
  for(let k=0;k<steps;k++){
    T=arr(i=>A[i]/(CP*m[i])+273.15);
    const p=arr(i=>RD*m[i]*T[i]),c=arr(i=>Math.sqrt(1.32*RD*Math.max(T[i],100)));
    maxCfl=Math.max(maxCfl,...arr(i=>(Math.abs(u[i])+c[i])*dt/dx));
    const f=arr(i=>.5*(m[i]*u[i]+m[right(i)]*u[right(i)]-Math.max(Math.abs(u[i])+c[i],Math.abs(u[right(i)])+c[right(i)])*(m[right(i)]-m[i]))*dt/dx);
    const diff=a=>arr(i=>a[left(i)]-a[i]);
    const adv=a=>{const d=diff(arr(i=>f[i]*(f[i]>=0?a[i]/m[i]:a[right(i)]/m[right(i)])));return arr(i=>a[i]+d[i]);};
    const E=arr(i=>A[i]+.5*m[i]*u[i]**2);
    const work=arr(i=>.25*(p[i]+p[right(i)])*(u[i]+u[right(i)])*dt/dx);
    const mw=adv(arr(i=>m[i]*u[i])),mm=arr(i=>m[i]+f[left(i)]-f[i]),ee=adv(E),dw=diff(work);
    const uu=arr(i=>(mw[i]-dt*(p[right(i)]-p[left(i)])/(2*dx))/mm[i]*Math.exp(-dt/18000));
    A=arr(i=>ee[i]+dw[i]-.5*mm[i]*uu[i]**2); m=mm;u=uu;
  }
  const pp=arr(i=>RD*m[i]*(A[i]/(CP*m[i])+273.15));
  const E=arr(i=>A[i]+.5*m[i]*u[i]**2);
  return {n,mode,steps,dry_mass_mean_error:(sum(m)-mass0)/n,energy_mean_error:(sum(E)-energy0)/n,retention_percent:amp0?100*sum(m.map((v,i)=>(v-mean(m))*x[i]))/amp0:null,pressure_departure_ppm:Math.max(...pp.map(v=>Math.abs(v/p0-1)))*1e6,max_speed_m_s:Math.max(...u.map(Math.abs)),maxCfl};
}
const results=[20,40,80].flatMap(n=>['uniform','contact','pressure'].flatMap(m=>[1,10].map(s=>run(n,m,s))));
console.log(JSON.stringify(results,null,2));
