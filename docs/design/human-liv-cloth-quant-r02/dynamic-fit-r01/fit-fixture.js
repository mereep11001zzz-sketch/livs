function run(){
 const clothing={id:"J1",owner:"L1",structure:1,material:1,condition:1,path:100,cap:.10,history:["bought","worn"]}, twin={...clothing,id:"J2",history:["bought"]};
 const body={id:"L1",shape:1,ability:1,demand:{rest:100,reach:108},canReach:true},grown={...body,shape:2,demand:{rest:103,reach:113}};
 const setup={layers:"base1",pose:"reach",target:"shelf1",solver:1};
 function key(c,b,s){return JSON.stringify([c.id,c.structure,c.material,c.condition,b.id,b.shape,b.ability,s.layers,s.pose,s.target,s.solver])}
 function sample(c,b,s){const stretch=b.demand[s.pose]/c.path-1;return {key:key(c,b,s),stretch:Number(stretch.toFixed(8)),passes:stretch<=c.cap+1e-9,bodyControl:b.canReach}}
 function lookup(cache,c,b,s){const v=cache[key(c,b,s)];return v??{status:"unverified"}}
 const cache={},before=sample(clothing,body,setup);cache[before.key]=before;
 const rest={...setup,pose:"rest"},after=sample(clothing,grown,setup),tailored={...clothing,structure:2,path:105,history:[...clothing.history,"tailored"]};
 const checks=[
 ["both rests pass",sample(clothing,body,rest).passes&&sample(clothing,grown,rest).passes],
 ["before reach passes and after reach fails",before.passes&&!after.passes],
 ["body-only control unaffected",before.bodyControl&&after.bodyControl],
 ["growth alone invalidates old fit",lookup(cache,clothing,grown,setup).status==="unverified"],
 ["untested pose unknown",lookup(cache,clothing,body,rest).status==="unverified"],
 ["layer change invalidates",lookup(cache,clothing,body,{...setup,layers:"base2"}).status==="unverified"],
 ["condition change invalidates",lookup(cache,{...clothing,condition:2},body,setup).status==="unverified"],
 ["material change invalidates",lookup(cache,{...clothing,material:2},body,setup).status==="unverified"],
 ["body ability change invalidates",lookup(cache,clothing,{...body,ability:2},setup).status==="unverified"],
 ["solver change invalidates",lookup(cache,clothing,body,{...setup,solver:2}).status==="unverified"],
 ["unrelated time or item change does not invalidate",lookup(cache,{...clothing,time:9,otherItemChanged:true},body,setup).passes===true],
 ["saved old result remains stale after growth",lookup(JSON.parse(JSON.stringify(cache)),clothing,grown,setup).status==="unverified"],
 ["tailoring restores synthetic reach and key changes",sample(tailored,grown,setup).passes&&lookup(cache,tailored,grown,setup).status==="unverified"],
 ["tailor same item identity and append history",tailored.id===clothing.id&&tailored.owner===clothing.owner&&tailored.history.slice(0,-1).join()===clothing.history.join()],
 ["twin unchanged",twin.id!==tailored.id&&twin.path===100&&twin.structure===1&&twin.history.length===1],
 ["growth does not resize garment",clothing.path===100&&clothing.structure===1]];
 return {scope:"Synthetic scalar and cache key demonstration only",beforeReach:before,afterReach:after,tailoredReach:sample(tailored,grown,setup),passed:checks.filter(r=>r[1]).length,count:checks.length,checks};
}
console.log(JSON.stringify(run(),null,2));
