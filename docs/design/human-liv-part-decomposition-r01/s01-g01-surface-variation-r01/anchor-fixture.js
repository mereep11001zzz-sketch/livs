function run(){
 const vertices={a:[0,0,0],b:[10,0,0],c:[0,10,0],d:[10,10,0],e:[0,0,.1],f:[10,0,.1],g:[0,10,.1]};
 const mesh={person:"M01-fixture",version:"v1",vertices,faces:{t:{region:"SK07",side:"R",ids:["a","b","c"]},u:{region:"SK07",side:"R",ids:["b","d","c"]},near:{region:"SK07",side:"L",ids:["e","f","g"]}}};
 const mark={id:"mark01",person:mesh.person,version:"v1",region:"SK07",side:"R",face:"t",weights:{a:.2,b:.3,c:.5},color:"natural",radius:1.2};
 const root={id:"follicle01",person:mesh.person,version:"v1",region:"SK07",side:"R",face:"t",weights:{a:.45,b:.45,c:.1},generation:2,length:8};
 const clone=x=>JSON.parse(JSON.stringify(x));
 const subtract=(a,b)=>a.map((v,i)=>v-b[i]);
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 function evaluate(m,a){
  if(a.person!==m.person||a.version!==m.version)throw Error("identity/version");
  const f=m.faces[a.face];if(!f||f.region!==a.region||f.side!==a.side)throw Error("region/side");
  const ids=f.ids, weights=ids.map(id=>a.weights[id]);
  if(new Set(ids).size!==3||Object.keys(a.weights).length!==3||weights.some(w=>!Number.isFinite(w)||w<0)||Math.abs(weights.reduce((s,w)=>s+w,0)-1)>1e-9)throw Error("weights");
  const vs=ids.map(id=>m.vertices[id]);
  if(vs.some(v=>!v||v.length!==3||v.some(x=>!Number.isFinite(x))))throw Error("vertex");
  const n=cross(subtract(vs[1],vs[0]),subtract(vs[2],vs[0])),l=Math.hypot(...n);if(l<1e-9)throw Error("degenerate");
  return {point:[0,1,2].map(i=>vs.reduce((s,v,j)=>s+v[i]*weights[j],0)),normal:n.map(v=>v/l)};
 }
 const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>Math.abs(x-b[i])<1e-9);
 const out=[];function check(name,fn){let pass=false,detail;try{detail=fn();pass=detail===true}catch(e){detail=e.message}out.push({name,pass,detail})}
 function reject(m,a){try{evaluate(m,a);return false}catch{return true}}
 check("reference mark material point",()=>eq(evaluate(mesh,mark).point,[3,5,0]));
 check("root material point",()=>eq(evaluate(mesh,root).point,[4.5,1,0]));
 const moved=clone(mesh);moved.version="v2";moved.vertices.b=[20,0,4];moved.vertices.c=[0,12,2];
 const mappedMark={...mark,version:"v2"},mappedRoot={...root,version:"v2"};
 check("deformed mark follows material point",()=>eq(evaluate(moved,mappedMark).point,[6,6,2.2]));
 check("deformed root follows material point",()=>eq(evaluate(moved,mappedRoot).point,[9,1.2,2]));
 check("stale revision rejected",()=>reject(moved,mark));
 check("other individual rejected",()=>reject({...mesh,person:"F01-fixture"},mark));
 check("opposite side near-surface rejected",()=>reject(mesh,{...mark,face:"near",weights:{e:.2,f:.3,g:.5}}));
 check("invalid coordinate rejected",()=>reject(mesh,{...mark,weights:{a:-.1,b:.6,c:.5}}));
 check("wrong region rejected",()=>reject(mesh,{...mark,region:"SK08"}));
 check("degenerate triangle rejected",()=>{const m=clone(mesh);m.vertices.c=[5,0,0];return reject(m,mark)});
 check("face cyclic reordering preserves point and normal",()=>{const m=clone(mesh);m.faces.t.ids=["c","a","b"];let a=evaluate(m,mark),b=evaluate(mesh,mark);return eq(a.point,b.point)&&eq(a.normal,b.normal)});
 check("reversed winding detectable separately",()=>{const m=clone(mesh);m.faces.t.ids=["c","b","a"];return eq(evaluate(m,mark).normal,[0,0,-1])});
 check("unmapped remesh rejected",()=>{const m=clone(moved);delete m.faces.t;return reject(m,mappedMark)});
 check("serialized marks and roots preserve ids and values",()=>{const x=clone({mark:mappedMark,root:mappedRoot});return JSON.stringify(x)===JSON.stringify({mark:mappedMark,root:mappedRoot})&&eq(evaluate(moved,x.root).point,evaluate(moved,mappedRoot).point)});
 check("hair cut preserves follicle anchor/identity",()=>{let cut={...root,length:3};return cut.id===root.id&&cut.generation===root.generation&&eq(evaluate(mesh,root).point,evaluate(mesh,cut).point)});
 return {fixture:"artificial triangles; no real human geometry, UV migration, rendering or dynamics",count:out.length,passed:out.filter(r=>r.pass).length,tests:out};
}
console.log(JSON.stringify(run(),null,2));
