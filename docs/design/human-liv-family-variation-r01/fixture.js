// Design-only, dimensionless artificial fixture. No human genomes, real allele weights, or phenotype prediction.
const keys=["face_width","nose_projection","eye_spacing","jaw_plane","body_length","limb_ratio","skin_base","hair_curve","soft_tissue","mark_tendency"];
const W=[[1,1,0,0,-1,0,0,0,1,0,0,0],[0,1,1,0,0,-1,0,0,0,1,0,0],[1,0,-1,1,0,0,0,0,0,0,1,0],[0,1,0,-1,1,0,0,0,0,0,0,1],[0,0,1,0,1,1,-1,0,0,0,0,0],[0,0,0,-1,0,1,1,0,1,0,0,0],[0,0,0,0,0,0,0,1,1,-1,0,1],[0,0,0,0,0,0,1,0,-1,1,1,0],[0,1,0,0,1,0,0,0,0,1,0,-1],[0,0,0,1,0,0,0,1,0,0,1,-1]];
function hash(s){let h=2166136261>>>0;for(const c of s){h=Math.imul(h^c.charCodeAt(0),16777619)>>>0}return h}
function rng(key){let s=hash(key);return ()=>{s=(s+0x6D2B79F5)>>>0;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}
function founder(id){const r=rng("founder/"+id);return Array.from({length:12},()=>[r()<.5?-1:1,r()<.5?-1:1])}
function child(a,b,id){const r=rng("inherit/"+id);return a.map((pair,i)=>[pair[Math.floor(r()*2)],b[i][Math.floor(r()*2)]])}
function score(g){return W.map(w=>w.reduce((s,v,i)=>s+v*(g[i][0]+g[i][1]),0)/8)}
const stages=[.10,.20,.39,.74,1,1,1]; // illustrative, not ages/biological rates
function growth(stage){if(!Number.isFinite(stage)||stage<0||stage>6)throw Error('invalid developmental clock');const lo=Math.floor(stage),hi=Math.min(6,lo+1),t=stage-lo;return stages[lo]*(1-t)+stages[hi]*t}
function phenotype(record,stage,dev,life){
 const s=score(record.inherited),g=growth(stage),grown=Math.min(stage,4);
 const v=s.map((x,i)=>x*g);
 // "environment" only state parameters designed explicitly; not country/race/culture descriptors.
 // Development effects are retained from earlier life, current habits affect soft tissue/surface only.
 v[1]+=.1*dev*g;v[3]+=.15*dev*g;v[4]+=.15*dev*growth(grown);
 v[8]+=.20*dev+.25*life.activity; // arbitrary design coefficients
 return {traits:Object.fromEntries(keys.map((k,i)=>[k,Math.round(v[i]*1e5)/1e5])),
  shapeEdit:record.initialEdit??{},surface: {temporaryTint:life.sun*.25,markIds:record.markIds.slice()}, 
  acquired:{skill:life.practice,knowledge:life.knowledge},id:record.id}
}
function born(id,g){const r=rng("marks/"+id);return {id,inherited:g,initialEdit:{},markIds:[id+"/mark/"+Math.floor(r()*1000000)]}}
function distance(a,b){return Math.sqrt(a.reduce((s,x,i)=>s+(x-b[i])**2,0))}
function summary(xs){xs=xs.slice().sort((a,b)=>a-b);return {n:xs.length,mean:+(xs.reduce((s,x)=>s+x,0)/xs.length).toFixed(5),p10:+xs[Math.floor(xs.length*.1)].toFixed(5),p50:+xs[Math.floor(xs.length*.5)].toFixed(5),p90:+xs[Math.floor(xs.length*.9)].toFixed(5)}}
function run(){
 const checks=[];function ck(n,v){checks.push({name:n,passed:!!v});if(!v)throw Error(n)}
 const N=1024,siblings=[],unrelated=[],parentChild=[],data=[];
 for(let f=0;f<N;f++){
  const a=founder("a"+f),b=founder("b"+f),x=child(a,b,"x"+f),y=child(a,b,"y"+f),z=founder("z"+f);
  siblings.push(distance(score(x),score(y)));unrelated.push(distance(score(x),score(z)));parentChild.push(distance(score(x),score(a)));
  ck("parental copies/"+f,x.every((p,i)=>a[i].includes(p[0])&&b[i].includes(p[1])));
  const yr=score(y);data.push([f,+siblings[f].toFixed(5),+unrelated[f].toFixed(5),+parentChild[f].toFixed(5)]);
 }
 const a=founder("A"),b=founder("B"),g=child(a,b,"C1"),r=born("C1",g),r2=born("C2",child(a,b,"C2"));const life={activity:.1,sun:.2,practice:.4,knowledge:"book"};const altered={activity:.9,sun:.8,practice:.9,knowledge:"lesson"};
 const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
 const S=summary(siblings),U=summary(unrelated),P=summary(parentChild);
 ck("siblings mean lower than unrelated (fixture only)",S.mean<U.mean);
 ck("distributions overlap",S.p90>U.p10);
 ck("parent-child average resemblance",P.mean<U.mean);
 ck("siblings not guaranteed clones",!same(g,r2.inherited));
 ck("same seed same inheritance",same(g,child(a,b,"C1")));
 child(a,b,"C2");ck("order independence",same(g,child(a,b,"C1")));
 ck("same latent different life inputs",!same(phenotype(r,4,0,life),phenotype(r,4,0,altered)));
 ck("identical inherited vector retained",same(r.inherited,g));
 ck("adult bone input unaffected by current habits",phenotype(r,4,0,life).traits.body_length===phenotype(r,6,0,altered).traits.body_length);
 ck("early development retained",phenotype(r,4,.2,life).traits.body_length!==phenotype(r,4,-.2,life).traits.body_length);
 ck("temporary tint separated from base skin",phenotype(r,4,0,life).traits.skin_base===phenotype(r,4,0,altered).traits.skin_base);
 ck("mark ID retained across growth",same(phenotype(r,0,0,life).surface.markIds,phenotype(r,6,0,altered).surface.markIds));
 const edit={...r,initialEdit:{jaw_plane:.04}};
 ck("initial edit not inheritable",same(child(edit.inherited,b,"new"),child(r.inherited,b,"new")));
 ck("learned data not inherited",!JSON.stringify(born("new",child(r.inherited,b,"new"))).includes("book"));
 ck("region label not phenotype direct input",same(phenotype({...r,region:"X"},4,0,life),phenotype({...r,region:"Y"},4,0,life)));
 ck("save/reload stable",same(phenotype(JSON.parse(JSON.stringify(r)),4,0,life),phenotype(r,4,0,life)));
 ck("continuous piecewise growth",Array.from({length:60},(_,i)=>i/10).every(t=>growth(t+0.1)>=growth(t)-1e-9&&growth(t+0.1)-growth(t)<.04));
 ck("adult growth plateau",growth(4)===growth(5.5));
 const ageFromClock=(elapsed,rate)=>Math.min(6,elapsed*rate);
 ck("world scaling changes developmental evaluation not inheritance",!same(phenotype(r,ageFromClock(2,.5),0,life).traits,phenotype(r,ageFromClock(2,1),0,life).traits)&&same(r.inherited,g));
 const report={source:"synthetic abstract units, no real genes or empirical parameter distributions",families:N,traits:keys,related:S,unrelated:U,parentChild:P,nonTransmission:checks.slice(-15),parentalCopyChecks:N,testsPassed:checks.length,examples:{A:{id:"A",score:score(a)},B:{id:"B",score:score(b)},C1:{id:"C1",score:score(g)},C2:{id:"C2",score:score(r2.inherited)},adultA:phenotype(r,4,-.2,life),adultB:phenotype(r,4,.2,altered)},data};
 return report;
}
if(typeof process!=="undefined"&&process.argv?.[1])console.log(JSON.stringify(run(),null,2));
