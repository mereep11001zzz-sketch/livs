"use strict";
const $ = id => document.getElementById(id);
const text = (id, s) => $(id).textContent = s;
const opt = (el, value, caption) => el.add(new Option(caption, value));
const fill = (el, rows, value) => {
  el.replaceChildren();
  rows.forEach(([k,s]) => opt(el, k, s));
  if (rows.some(([k]) => k === value)) el.value = value;
};
const B = JSON.parse($("catalog").textContent);
const ed = r => "第" + Number(r.slice(1)) + "稿";
const poses = {1:"立位", 2:"A"};
const roles = {encloses_anchor:"基準点を囲む輪郭",nearest_only:"基準点に最も近い輪郭",
  joined_region:"隣の部位を含む輪郭",aux:"別の輪郭",profile:"断面の交線"};
const reg = {head:"頭・頸の横断",sagittal:"顔・体の矢状",neck:"頸の長軸",coronal:"顔・体の冠状",torso:"胴の横断",
  UA:"上腕",FA:"前腕",PA:"手掌",TH:"大腿",SH:"下腿",knee:"膝の縦断",foot:"足の横断",sole:"足の縦断",contact:"床上の水平面",
  fingers:"手指",toes:"足趾"};
const nfmt = (x, k=1) => Number(x).toFixed(k);
const vec = (v, k) => v.map(x => nfmt(x,k)).join("　");
const norm = v => Math.hypot(...v);
const sub = (a,b) => a.map((x,i)=>x-b[i]);
const dot = (a,b) => a.reduce((q,x,i)=> q+x*b[i],0);
const deg = (a,b) => Math.acos(Math.min(1,Math.abs(dot(a,b)/norm(a)/norm(b))))*180/Math.PI;
const world = (p,x,y) => p.center.map((q,i)=>q+x*p.u[i]+y*p.v[i]);
const body = () => $("person").value+$("revision").value+$("pose").value;
const canvas = $("chart"), C=canvas.getContext("2d"), V=$("actor").getContext("2d");
const primary="#076d61", light="#6f938b", orange="#b54b26", iris="#4a58a0";
let points, model, cut, cmp, pick, thumb, scale=1,cx=0,cy=0,w,h,grab,measuring=false,measure=[],last;
function arr(r) {return points.subarray(r[0],r[0]+2*r[1]);}
function extent(data,amount=1){
  let [x0,x1,y0,y1]=data;
  let dx=Math.max(.1,x1-x0),dy=Math.max(.1,y1-y0);
  scale=amount*Math.min(w*.737/dx,h*.76/dy);
  cx=(x0+x1)/2; cy=(y0+y1)/2;
}
function limits(curves){
  const a = curves.map(r=>r.d);
  return [Math.min(...a.map(d=>d[4])), Math.max(...a.map(d=>d[5])),
          Math.min(...a.map(d=>d[6])), Math.max(...a.map(d=>d[7]))];
}
function reset(local=true){
  const k=cut.region,H=model.h;
  const curves=cmp ? [...cut.curves,...cmp.curves] : cut.curves;
  if(!local || k==="head" || k==="torso" || k==="contact") extent(limits(curves));
  else if (k==="sagittal" && !$("align").hidden) extent([98,179,1493,1575]);
  else if (k==="sagittal") extent([-108,198,H-315,H+4]);
  else if (k==="coronal") extent([-120,120,-H-4,315-H]);
  else if (k==="knee") extent([-155,155,H*.22,H*.36]);
  else if (k==="foot" && pick===cut.selected) {
    extent([-110,110,cut.center[2]-142,cut.center[2]+15]);
  }
  else if (k==="sole" && cut.v[2]>.9) extent([-184,198,-49,120]);
  else if (pick===cut.selected && cut.probe?.flags.includes("joined")) {
    const r=({fingers:33,toes:32,UA:153,FA:128,PA:82,TH:170,SH:110})[k]||128;
    extent([-r,r,-r,r]);
  }
  else {
    const choice=[cut.curves[pick]];
    if(cmp && cmp.selected!==null && pick===cut.selected)choice.push(cmp.curves[cmp.selected]);
    extent(limits(choice),.86);
  }
  measure=[];last=null;draw();
}
function at(x,y){return [w*.475+(x-cx)*scale,h*.48-(y-cy)*scale];}
function toLocal(x,y){return [cx+(x-w*.475)/scale,cy-(y-h*.48)/scale];}
function zoom(f,x=w*.475,y=h*.48){
  const [u,v]=toLocal(x,y);
  scale=Math.max(.01,Math.min(700,scale*f));
  const [a,b]=toLocal(x,y);cx+=u-a;cy+=v-b;draw();
}
function line(ct,x0,y0,x1,y1,col,sw=1){
  ct.strokeStyle=col;ct.lineWidth=sw;ct.beginPath();ct.moveTo(x0,y0);ct.lineTo(x1,y1);ct.stroke();
}
function grid(){
  const target=66/scale, base=10**Math.floor(Math.log10(target));
  const step=([1,2,5,10].find(k=>k*base>=target)||10)*base;
  const [x0,y0]=toLocal(0,h), [x1,y1]=toLocal(w,0);
  const digits=Math.max(0,-Math.floor(Math.log10(step)));
  C.fillStyle="#5c736d";C.font="11px ui-monospace, monospace";
  for(let k=Math.ceil(x0/step);k<=Math.floor(x1/step);k++){
    const x=at(k*step,0)[0];
    line(C,x,0,x,h,k?"#dbe4df":"#b8cec5",k ? .75 : 1.4);
    if(x>39&&x<w-30)C.fillText(nfmt(k*step,digits),x+4,h-12);
  }
  for(let k=Math.ceil(y0/step);k<=Math.floor(y1/step);k++){
    const y=at(0,k*step)[1];
    line(C,0,y,w,y,k?"#dbe4df":"#b8cec5",k ? .75 : 1.4);
    if(y>33&&y<h-35)C.fillText(nfmt(k*step,digits),6,y-3);
  }
  C.fillStyle="#33625a";C.fillText("+V ↑",7,18);C.fillText("+U →",w-36,h-12);
  C.fillText("1 目盛 "+nfmt(step,digits)+" mm",54,18);
}
function path(ct,q,proj,col,sw,dashed=false,fill=false) {
  const a=arr(q);ct.beginPath();
  for(let i=0;i<a.length;i+=2){
    const [x,y]=proj(a[i],a[i+1]);
    if (i===0)ct.moveTo(x,y);else ct.lineTo(x,y);
  }
  ct.closePath();
  if(fill){ct.fillStyle=col+"10";ct.fill("evenodd");}
  ct.strokeStyle=col;ct.lineWidth=sw;ct.lineJoin="round";
  ct.setLineDash(dashed?[6,5]:[]);ct.stroke();ct.setLineDash([]);
}
function loc(){
  if(!thumb || !thumb.naturalWidth)return;
  V.drawImage(thumb,0,0);
  const proj=(x,y)=>{const [X,,Z]=world(cut,x,y);return [180-X*.25,260-(Z-900)*.25];};
  cut.curves.forEach((r,i)=>path(V,r.pos,proj,i===pick?orange:primary,i===pick?6:3));
  const d=cut.curves[pick].d;
  const [x,y]=proj((d[4]+d[5])/2,(d[6]+d[7])/2);
  if(Math.max(d[0],d[1])<170){V.beginPath();V.strokeStyle=orange;V.lineWidth=3;V.arc(x,y,20,0,2*Math.PI);V.stroke();}
}
function draw(){
  if(!cut || !w || !h || pick===undefined)return;
  C.clearRect(0,0,w,h);grid();
  cut.curves.forEach((r,i)=>{if(i!==pick)path(C,r.pos,at,light,1.45);});
  path(C,cut.curves[pick].pos,at,primary,2.35,false,true);
  (cut.eye||[]).forEach(r=>path(C,r,at,iris,2,false,true));
  if(cmp)cmp.curves.forEach(r=>path(C,r.pos,at,orange,1.5,true));
  internal();
  lineMeasure();
  if(measuring && measure.length){
    const b=measure[1]||last||measure[0];
    line(C,...at(...measure[0]),...at(...b),"#9c4165",2);
    measure.forEach(m=>{C.beginPath();C.arc(...at(...m),4,0,2*Math.PI);C.fillStyle="#9c4165";C.fill();});
    text("reading","２点間　"+nfmt(norm(sub(b,measure[0])),2)+" mm　"+(measure.length===2?"次の点を選ぶと再測定":"２点目を指定"));
  } else coordinate();
}
function coordinate(){
  if(measuring)text("reading","１点目を指定してください");
  else if(last){
    const xyz=world(cut,...last);
    text("reading","U・V　"+vec(last,2)+"　／　XYZ　"+vec(xyz,1)+" mm");
  } else text("reading","ドラッグで移動　／　ホイールで拡大・縮小");
}
const layers={axis:["骨軸","#305a99"],muscle:["筋の経路","#b8492d"],passage:["通路","#42836b"],tendon:["腱","#986324"],rib:["肋骨","#3f7192"],digit:["指・趾","#714985"]};
function internal(){
  const marks=cut.marks||[], selected=$("point").value;
  if(marks.length && selected!=="none"){
    const drawMark=(m,i)=>{
      const [name,type,u,v,edge,ok]=m;
      const [x,y]=at(u,v),active=String(i)===selected;
      if(!active && selected!=="all") C.globalAlpha=.32;
      C.beginPath();C.arc(x,y,active?6:3.7,0,Math.PI*2);
      C.fillStyle=ok?layers[type][1]:"#f00";C.fill();C.lineWidth=active?2:1.15;
      C.strokeStyle=active?"#162c2b":"#fff";C.stroke();C.globalAlpha=1;
    };
    marks.forEach(drawMark);
    if(selected!=="all"&&marks[Number(selected)])drawMark(marks[Number(selected)],Number(selected));
  }
  if(cut.layer){
    const {direction,span,fat}=cut.layer;
    const skin=Number($("skin").value),sat=fat[Number($("adipose").value)];
    const lineAt=(p,q,col,sw)=>line(C,...at(...direction.map(d=>p*d)),...at(...direction.map(d=>q*d)),col,sw);
    lineAt(0,span,"#305a99",1.9);
    lineAt(span,span-skin,"#70559d",6);
    lineAt(span-skin,span-skin-sat,"#af7017",5);
  }
}
function showTrack(){
  const m=(cut.marks||[])[Number($("point").value)];
  let prompt="点は中心線の交点。青は骨・肋骨、赤茶は筋、緑は通路、紫は指趾、黄土は腱の案。";
  if(m)prompt=layers[m[1]][0]+"の案　"+m[0]+"　U "+nfmt(m[2],2)+"、V "+nfmt(m[3],2)+" mm。最も近い交線まで面内 "+nfmt(m[4],2)+" mm。"+(m[5]?"":"体表外・要確認。")+(m[6]==="coplanar_vertex"?"面に沿う線の端点。":"");
  text("tracknote",prompt);
  if(cut.layer){
    const {code,site,span,fat}=cut.layer;
    const sk=Number($("skin").value),sat=fat[Number($("adipose").value)];
    text("scenario",code+"　"+site+"。軸から外面まで "+nfmt(span,1)+" mm。仮の皮膚 "+nfmt(sk)+" mm と資料の脂肪 "+nfmt(sat)+" mm を引くと "+nfmt(span-sk-sat,1)+" mm 残ります。実際の組織厚は未検証です。");
  }
  draw();
}
function reload(newRegion=false, requested=""){
  const old=$("plane").value, key=body();
  model=B.book[key];
  const list=Object.values(model.planes);
  const target=model.planes[requested]||model.planes[old];
  let desired=newRegion?$("region").value:target?.region;
  const options=[...new Set(list.map(c=>c.region))].map(r=>[r,reg[r]||r]);
  fill($("region"),options,desired);
  const rows=list.filter(p=>p.region===$("region").value).map(p=>[p.id,p.id+"　"+p.title]);
  fill($("plane"),rows,requested||old);
  const image=new Image();
  image.onload=()=>{if(thumb===image)loc();};
  thumb=image;image.src="data:image/jpeg;base64,"+model.pic;
  select();
}
function select(){
  cut=model.planes[$("plane").value];
  const table=[["","なし"]];
  for(const r of B.editions){
    const id=$("person").value+r+$("pose").value;
    if(id!==body() && B.book[id].planes[cut.id])table.push([id,ed(r)+"・"+poses[$("pose").value]]);
  }
  const o=$("pose").value==="1"?"2":"1";
  const id=$("person").value+$("revision").value+o;
  if(B.book[id].planes[cut.id])table.push([id,"同版・"+poses[o]]);
  const previous=$("compare").value;
  fill($("compare"),table,previous);
  text("name",cut.id+"　"+cut.title);
  text("note",cut.definition+"　／　"+cut.curves.length+" 本の閉曲線");
  let pref=cut.selected;
  if(pref===null)pref=cut.curves.reduce((prev,r,i,rows)=>Math.abs(r.d[3])>Math.abs(rows[prev].d[3])?i:prev,0);
  fill($("loop"),cut.curves.map((r,i)=>[String(i),String(i+1)+"　"+roles[r.role]+" ・ "+r.pos[1]+"点"]),String(pref));
  $("eye").hidden=!cut.eye;
  $("axes").replaceChildren();
  for(let [k,d,m] of [["O",cut.center,2],["U",cut.u,3],["V",cut.v,3],["N",cut.normal,3]]){
    let el=document.createElement("div");el.textContent=k+"  "+vec(d,m);$("axes").append(el);
  }
  text("mapping","原点 O は mm。U・V は面内の方向、N は法線。世界座標の X、Y、Z 順に記載。");
  const cp=B.cp[cut.id]||{};
  $("cp").hidden=!Object.keys(cp).length;
  $("cp").replaceChildren();
  for(let [k,r] of Object.entries(cp)){
    const t=document.createElement("b");t.textContent=k+"　"+r.region;
    const p=document.createElement("p");p.textContent="未検証　"+r.not_verified;
    $("cp").append(t,p);
  }
  text("identity",[$("person").value,ed($("revision").value),poses[$("pose").value]].join(" ／ ")+"　study.blend SHA-256　"+model.sha);
  text("summary",Object.keys(model.planes).length+" 断面　／　"+model.h+" mm　／　単位 mm");
  const marks=cut.marks||[];
  $("tracks").hidden=!marks.length;
  $("density").hidden=!cut.layer;
  fill($("point"),[["all","全て表示　"+marks.length+" 点"],["none","表示しない"],...marks.map((m,i)=>[String(i),String(i+1)+" "+m[0]])],"all");
  const options = [["off","非表示"]];
  if(cut.footHeights){
    cut.footHeights.forEach(([z,v,segs],i)=>options.push([String(i),"床上 "+z+" mm ・ "+segs.length+" 区間"]));
  }else if(cut.probe){
    cut.probe.ranges.forEach((a,i)=>{if(a)options.push([String(i),"原点を通る "+(i===0?"U":"V")+" 方向"]);});
  }
  fill($("axis"),options,cut.footHeights?"3":"off");
  loop();showTrack();
}
function measuredLines(){
  if(!cut.probe || cut.selected!==pick || $("axis").value==="off")return [];
  const k=Number($("axis").value);
  if(cut.footHeights){
    const [,v,segs]=cut.footHeights[k];
    return segs.map(([a,b])=>[[a,v],[b,v]]);
  }
  const [a,b]=cut.probe.ranges[k];
  return k?[[[0,a],[0,b]]]:[[[a,0],[b,0]]];
}
function lineMeasure(){
  for (const [a,b] of measuredLines()){
    const m=at(...a),n=at(...b);
    line(C,...m,...n,"#fffdf6",6);
    line(C,...m,...n,"#a23c61",2.7);
    [m,n].forEach(q=>{C.beginPath();C.arc(...q,4,0,2*Math.PI);C.fillStyle="#a23c61";C.fill();});
  }
}
function worldHeight(r){
  const xy=arr(r.pos);
  let lo=Infinity,hi=-Infinity;
  for(let i=0;i<xy.length;i+=2){
    const z=world(cut,xy[i],xy[i+1])[2];
    lo=Math.min(lo,z);
    hi=Math.max(hi,z);
  }
  return [lo,hi];
}
function describeMeasure(){
  const active=cut.probe && pick===cut.selected;
  const flags=active?cut.probe.flags:[];
  let warning="";
  if(flags.includes("vertical_foot"))warning="縦に長い面です。脚・胴まで同一輪郭に含む場合があるため、足の幅は下の高さ別の測線で読んでください。";
  else if(flags.includes("arms"))warning="中央の輪郭は上腕の中心線案も囲みます。胴だけの寸法には使えません。";
  else if(flags.includes("neck_base"))warning="肩へ広がる範囲です。頸部の単独寸法には使えません。";
  else if(flags.includes("check_ears"))warning="この高さの輪郭には耳が入る場合があります。";
  else if(flags.includes("outside"))warning="基準点は内側にありません。最も近い輪郭を示します。";
  if(cut.region==="foot"){
    const [lo,hi]=worldHeight(cut.curves[pick]);
    const role=pick===cut.selected?"基準の輪郭":"補助輪郭";
    const range=role+"　床から "+nfmt(lo,2)+"〜"+nfmt(hi,2)+" mm。";
    warning=range+(pick===cut.selected?warning:"同じ平面が別の位置を横切った結果です。足の基準寸法には加えません。");
  }
  text("warning",warning);$("warning").hidden=!warning;
  $("chords").hidden=!active||$("axis").options.length<2;
  $("bridge").hidden=!active||!cut.join?.length;
  if(cut.join?.length){
    const parts=cut.join.map(([side,a,b])=>(side==="R"?"右":"左")+nfmt(a,2)+" 〜 "+nfmt(b,2));
    text("bridge","上腕の軸と胴が同じ輪郭に入る高さの区間　"+parts.join("、")+" mm。断面を上下にずらした結果です。");
  }
  const lines=measuredLines();
  let desc="原点から両側で最初に出会う体表までを合わせて測ります。";
  if(lines.length){
    const total=lines.reduce((s,[a,b])=>s+norm(sub(a,b)),0);
    const full=norm(sub(lines[0][0],lines.at(-1)[1]));
    desc=lines.length>1?"外端間 "+nfmt(full,2)+" mm。隙間を除いた合計 "+nfmt(total,2)+" mm。":
         "線の長さ "+nfmt(total,2)+" mm。輪郭全体の最大幅とは異なります。";
  }else if(cut.footHeights){
    desc=$("axis").value==="off"?"床からの高さを選びます。":"この高さでは体表を横切りません。";
  }
  text("chordValue",desc);
}
function metric(id,d,unit){
  const cell=$(id);cell.textContent=nfmt(d,2)+" ";
  const small=document.createElement("small");small.textContent=unit;cell.append(small);
}
function loop(){
  pick=Number($("loop").value);
  describeMeasure();
  const c=cut.curves[pick],d=c.d;
  metric("du",d[0],"mm");metric("dv",d[1],"mm");metric("circ",d[2],"mm");metric("area",d[3],"mm²");
  text("details",c.role==="joined_region"?"隣接部とつながった面。１本の指や腕だけの寸法には使えません。":
       c.role==="profile"?"表示を拡大しても数値は選択した交線全体です。局所の幅と区別してください。":
       "選択した閉曲線のみ。周長は凹凸を含み、他の輪郭や布の長さを加えていません。");
  const target=$("band");target.replaceChildren();
  if(cut.bands && pick===cut.selected){
    const t=document.createElement("table");
    t.createCaption().textContent="切断位置をずらした比較　mm";
    const titles=["移動","幅 U","幅 V","周長","本数"];
    const tr=t.createTHead().insertRow();
    titles.forEach(a=>{let th=document.createElement("th");th.textContent=a;tr.append(th);});
    const tb=t.createTBody();
    cut.bands.forEach(row=>{
      const tr=tb.insertRow();row.forEach((d,i)=>tr.insertCell().textContent=nfmt(d,i===4||i===0?0:1));
    });
    target.append(t);
  }
  loc();overlay();
}
function overlay(){
  const peer=$("compare").value, original=B.book[peer]?.planes[cut.id];
  const has=Boolean(cut.fixed && cut.fixed.peer===peer);
  $("align").hidden=!has;
  if(!has)$("which").value="fixed";
  const match=has && $("which").value==="fixed";
  cmp=match?{...original,center:cut.center,curves:cut.fixed.curves}:original;
  $("vs").hidden=!cmp;
  text("vs",cmp?$("compare").selectedOptions[0].text+(match?"・再切断":""):"");
  if(has)text("message","選択版 X = "+nfmt(cut.center[0],3)+" mm。比較版の鼻翼点は X = "+
         nfmt(original.center[0],3)+" mm。"+(match?"比較版も選択版と同じ位置で切り直しました。":
         "各版の鼻翼点を通る別々の断面です。奥行きの差には切る位置の移動も含まれます。"));
  const moved=cmp && ["center","u","v","normal"].some(k=>norm(sub(cut[k],cmp[k]))>1e-6);
  $("units").classList.toggle("shifted",Boolean(moved));
  text("units",!cmp?"体表の実測値。下着と内部構造は計測対象外。":moved?
       "原点または軸が異なります。局所軸で比較。中心間 "+nfmt(norm(sub(cut.center,cmp.center)),3)+
       " mm、法線差 "+nfmt(deg(cut.normal,cmp.normal),2)+"°。同じ位置での変化量には使えません。":
       "同じ原点、同じ軸の断面です。寸法と座標 CSV は選択版の値です。");
  reset();
  const q=new URLSearchParams({id:$("person").value,rev:$("revision").value,frame:$("pose").value,cut:cut.id});
  if(cmp)q.set("compare",$("compare").value);
  if(has && !match)q.set("align","moving");
  try {history.replaceState(null,"","#"+q.toString());} catch {}
}
function file(){
  const rows=["person,revision,frame,plane,object,curve,index,u_mm,v_mm,x_mm,y_mm,z_mm"];
  const write=(positions,object)=>positions.forEach((pos,i)=>{
    const q=arr(pos),id=[$("person").value,$("revision").value,$("pose").value,cut.id,object,i].join(",");
    for(let j=0;j<q.length;j+=2){
      const u=q[j],v=q[j+1],xyz=world(cut,u,v);
      rows.push([id,j/2,u,v,...xyz.map(x=>nfmt(x,6))].join(","));
    }
  });
  write(cut.curves.map(r=>r.pos),"Body");
  if(cut.eye)write(cut.eye,"Eye."+cut.id.slice(-1));
  let el=document.createElement("a");
  const uri=URL.createObjectURL(new Blob([rows.join("\r\n")+"\r\n"],{type:"text/csv;charset=utf-8"}));
  el.href=uri;el.download=[body(),cut.id,"mm"].join("-")+".csv";el.click();
  setTimeout(()=>URL.revokeObjectURL(uri),3000);
}
function step(by){
  const all=Object.keys(model.planes),i=(all.indexOf(cut.id)+all.length+by)%all.length;
  reload(false,all[i]);
}
function ruler(flag){
  measuring=flag;measure=[];last=null;
  $("ruler").setAttribute("aria-pressed",flag?"true":"false");
  canvas.classList.toggle("ruler",flag);
  text("ruler",flag?"計測を終了":"２点間を測る");draw();
}
function onresize(){
  const rect=canvas.getBoundingClientRect(),dpr=Math.min(3,window.devicePixelRatio||1);
  w=rect.width;h=rect.height;
  if(!w||!h)return;
  canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);C.setTransform(dpr,0,0,dpr,0,0);
  if(cut)reset();
}
function listen(){
  ["person","revision","pose"].forEach(k=>$(k).onchange=()=>reload());
  $("region").onchange=()=>reload(true);$("plane").onchange=select;
  ["point","skin","adipose"].forEach(key=>$(key).onchange=showTrack);
  $("axis").onchange=()=>{describeMeasure();draw();};
  $("compare").onchange=()=>{$("which").value="fixed";overlay();};
  $("which").onchange=overlay;$("loop").onchange=loop;
  $("plus").onclick=()=>zoom(1.32);$("minus").onclick=()=>zoom(1/1.32);
  $("fit").onclick=()=>reset(false);$("focus").onclick=()=>reset(true);
  $("prev").onclick=()=>step(-1);$("next").onclick=()=>step(1);
  $("ruler").onclick=()=>ruler(!measuring);$("save").onclick=file;
  canvas.addEventListener("wheel",e=>{
    e.preventDefault();zoom(Math.exp(-Math.max(-360,Math.min(360,e.deltaY))*.002),e.offsetX,e.offsetY);
  },{passive:false});
  canvas.onpointerdown=e=>{
    if(e.button!==0)return;
    const m=toLocal(e.offsetX,e.offsetY);
    if(measuring){measure=measure.length===1?[measure[0],m]:[m];last=m;draw();}
    else {canvas.setPointerCapture(e.pointerId);grab=[e.clientX,e.clientY,cx,cy];}
  };
  canvas.onpointermove=e=>{
    if(grab) {cx=grab[2]-(e.clientX-grab[0])/scale;cy=grab[3]+(e.clientY-grab[1])/scale;}
    last=toLocal(e.offsetX,e.offsetY);
    if(grab||measuring)draw();else coordinate();
  };
  canvas.onpointerleave=()=>{if(!grab&&!measuring){last=null;coordinate();}};
  canvas.onlostpointercapture=()=>{grab=null;};
  canvas.onkeydown=e=>{
    let actions={ArrowRight:()=>cx+=w*.1/scale,ArrowLeft:()=>cx-=w*.1/scale,
      ArrowUp:()=>cy+=h*.1/scale,ArrowDown:()=>cy-=h*.1/scale,
      "+":()=>zoom(1.2),"=":()=>zoom(1.2),"-":()=>zoom(1/1.2),"0":()=>reset()};
    if(actions[e.key]){e.preventDefault();actions[e.key]();last=null;draw();}
  };
  window.addEventListener("keydown",e=>{if(e.key==="Escape"&&measuring)ruler(false);});
  new ResizeObserver(onresize).observe(canvas);
}
async function ready(){
  $("help").onclick=()=>document.querySelector("dialog").showModal();
  const a=atob($("binary").textContent.trim()), buf=new Uint8Array(a.length);
  for(let i=0;i<a.length;i++)buf[i]=a.charCodeAt(i);
  const stream=new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"));
  const raw=await new Response(stream).arrayBuffer();
  points=new Float32Array(raw);
  if(points.length!==2*B.stored)throw Error("収録点数の不一致");
  if(window.crypto?.subtle){
    const check=new Uint8Array(await crypto.subtle.digest("SHA-256",raw));
    const sha=Array.from(check,x=>x.toString(16).padStart(2,"0")).join("");
    if(sha!==B.digest)throw Error("断面座標の整合性検査で不一致");
  }
  const args=new URLSearchParams(location.hash.slice(1));
  fill($("revision"),[...B.editions].reverse().map(r=>[r,ed(r)]),args.get("rev"));
  if(args.get("id")==="F01")$("person").value="F01";
  if(args.get("frame")==="2")$("pose").value="2";
  $("loading").hidden=true;document.querySelector("main").hidden=false;
  listen();onresize();reload(false,args.get("cut")||"H06");
  if([...$("compare").options].some(o=>o.value===args.get("compare"))){
    $("compare").value=args.get("compare");
    if(args.get("align")==="moving")$("which").value="moving";
    overlay();
  }
  document.documentElement.dataset.ready="true";
}
ready().catch(e=>{
  $("loading").hidden=false;
  text("loading","表示できませんでした。新しいブラウザーで保存済みの HTML を開いてください。"+String(e));
  console.error(e);
});
