"use strict";
const $ = id=>document.getElementById(id);
const txt=(id,str)=>$(id).textContent=str;
const set=(id,value)=>{
  if(Array.from($(id).options).some(op=>op.value===value))$(id).value=value;
};
const fill=(id,options)=>{
  $(id).replaceChildren(...options.map(([v,name])=>new Option(name,v)));
};
const D=JSON.parse($("catalog").textContent);
const fmt = (n,d=1)=>(n>0?"+":"")+Number(n).toFixed(d);
const editions=Object.keys(D.M01.records);
const ed=r=>r==="art"?"採用原画":"第"+Number(r.slice(1))+"稿";
const titles={pupil:"瞳の中心",outer_canthus:"目尻",inner_canthus:"目頭",upper_lid:"上瞼",lower_lid:"下瞼",
 brow_outer:"眉尻",brow_inner:"眉頭",nose_wing:"鼻翼",nostril:"鼻孔",nose_tip_projection:"鼻先",
 subnasal_projection:"鼻下",mouth_corner:"口角",cupid_peak:"上唇の山",lip_contact_mid:"口裂中央",
 lower_lip_bottom:"下唇の下縁",chin_tip:"顎先",cheek_outline:"頬の輪郭",jaw_turn:"顎の曲がり",
 ear_rim_top:"耳輪の上端",ear_rim_outer:"耳輪の外端",ear_lobe:"耳垂",ear_root_left:"左の耳根",
 ear_root_right:"右の耳根",skull_vertex:"頭頂",occiput:"後頭部"};
const nameOf=k=>{
  const key=k.split("_screen_")[0];
  return (titles[key]||key)+(k.endsWith("_screen_left")?"　画面左":k.endsWith("_screen_right")?"　画面右":"");
};
const kinds={visible:"明瞭",estimate_visible:"推定",reference:"登録",unobserved:"未観測",occluded:"遮蔽"};
const known=a=>a.cls==="visible"||a.cls==="estimate_visible";
const colorOf=a=>a.cls==="reference"?"#145586":a.cls==="visible"?"#006659":"#a83712";
const valid=(a,b,f)=>known(a)&&Math.max(...b.d.map(Math.abs))<=a.radius+f*b.radius+1e-6;
const ctx=$("board").getContext("2d"), C=$("chart").getContext("2d");
const cache={};
let p,x0,y0,mag=1,W=0,H=0,drag,panels=[],hint="one",dpr=1,seq=0;
const who=()=>$("who").value;
const one=()=>p.ref.findIndex(r=>r.k===$("feature").value);
const rp=()=>p.records[$("rhs").value];
const xy=(k,i)=>k==="art"?p.ref[i]:p.records[k].points[i];
const mix=()=>Number($("mix").value)*.01;
const isPair=()=>$("view").value==="pair";
const factor=()=>Number($("width").value);
function center(local=false){
  const a=p.ref[one()],b=rp().points[one()];
  if(local&&a?.xy&&b){
    x0=(a.xy[0]+b.xy[0])*.5+.5;y0=(a.xy[1]+b.xy[1])*.5+.5;
    mag=Math.min(3.6,.78*Math.min(p.w,p.h)/(Math.max(...b.d.map(Math.abs))+32));
  }else{
    x0=p.w/2;y0=p.h/2;mag=1;
  }
  redraw();
}
function limit(){
  x0=Math.min(p.w,Math.max(0,x0));y0=Math.min(p.h,Math.max(0,y0));
  mag=Math.max(1,Math.min(9,mag));
}
function dimensions(){
  const r=$("board").getBoundingClientRect();
  if(!r.width||!r.height)return;
  W=r.width;H=r.height;
  dpr=Math.min(3,window.devicePixelRatio||1);
  $("board").width=Math.round(W*dpr);$("board").height=Math.round(H*dpr);
  ctx.setTransform(dpr,0,0,dpr,0,0);
  redraw();
}
function base(panel,id,alpha=1){
  const im=cache[who()+id];
  if(!im||!im.width)return;
  const {cx,cy,s}=panel;
  ctx.save();
  ctx.globalAlpha=alpha;
  ctx.translate(cx-x0*s,cy-y0*s);ctx.scale(s,s);
  ctx.beginPath();ctx.rect(0,0,p.w,p.h);ctx.clip();
  ctx.fillStyle="#e7eae5";ctx.fillRect(0,0,p.w,p.h);
  if(id==="art"){
    ctx.drawImage(im,0,0,p.w,p.h);
  }else{
    const a=p.face;
    ctx.drawImage(im,p.centre[0]+.5-a/2,p.centre[1]+.5-a/2,a,a);
  }
  ctx.restore();
}
function mark(panel,id,i,on){
  const a=p.ref[i],pt=xy(id,i);
  if(!a.xy||!pt)return;
  const {cx,cy,s}=panel;
  const at=q=>[cx+(q[0]+.5-x0)*s,cy+(q[1]+.5-y0)*s];
  const [u,v]=at(pt.xy),[au,av]=at(a.xy);
  const r=on?5:3.45;
  const color=colorOf(a);
  ctx.save();
  if(on){
    const size=s*(a.radius+(id==="art"?0:pt.radius*factor()));
    ctx.setLineDash([5,3]);
    ctx.fillStyle="rgba(255,255,255,.10)";
    ctx.fillRect(au-size,av-size,2*size,2*size);
    for(const [stroke,lw] of [["#fff",3],[color,1.6]]){
      ctx.strokeStyle=stroke;ctx.lineWidth=lw;ctx.strokeRect(au-size,av-size,2*size,2*size);
    }
    ctx.setLineDash([]);
  }
  if(id!=="art"){
    ctx.beginPath();ctx.moveTo(au,av);ctx.lineTo(u,v);
    for(const [stroke,lw] of [["#fff",3],["#a33713",1.5]]){
      ctx.lineWidth=lw;ctx.strokeStyle=stroke;ctx.stroke();
    }
  }
  ctx.beginPath();
  if(a.cls==="estimate_visible"){
    ctx.moveTo(u,v-r-1.3);ctx.lineTo(u+r+1.3,v);ctx.lineTo(u,v+r+1.3);ctx.lineTo(u-r-1.3,v);ctx.closePath();
  }else ctx.arc(u,v,r,0,2*Math.PI);
  ctx.fillStyle=color;ctx.fill();ctx.lineWidth=1.5;ctx.strokeStyle="#fff";ctx.stroke();
  if(id!=="art"){
    ctx.beginPath();ctx.arc(au,av,on?2.5:1.85,0,Math.PI*2);
    ctx.fillStyle="white";ctx.fill();ctx.lineWidth=1.15;ctx.strokeStyle="#a33713";ctx.stroke();
  }
  ctx.restore();
}
function redraw(){
  if(!p||!W||!H||!rp())return;
  limit();
  ctx.clearRect(0,0,W,H);
  const a=$("lhs").value,b=$("rhs").value,details=$("view").value;
  const double=isPair(), gap=double?4:0, width=double?(W-gap)/2:W;
  const scale=Math.min(width/p.w,H/p.h)*mag;
  const views=double?[a,b]:[b];
  panels=views.map((id,i)=>({id,cx:(width+gap)*i+width/2,cy:H/2,s:scale,lo:(width+gap)*i,width}));
  for(const panel of panels){
    const {id,lo}=panel;
    ctx.save();ctx.beginPath();ctx.rect(lo,0,width,H);ctx.clip();
    if(double)base(panel,id);
    else if(details==="wipe"){
      const split=mix()*W;
      for(const [xx,ww,v] of [[0,split,a],[split,W-split,b]]){
        ctx.save();ctx.beginPath();ctx.rect(xx,0,ww,H);ctx.clip();base(panel,v);ctx.restore();
      }
      ctx.fillStyle="white";ctx.fillRect(split-1.5,0,3,H);
      ctx.fillStyle="#075d54";ctx.fillRect(split-.6,0,1.2,H);
    }else{
      // Composite the second image on an opaque background before applying opacity.
      base(panel,a);
      const s=panel.s,x=panel.cx-x0*s,y=panel.cy-y0*s;
      const f=cache[who()+b];
      if(f&&f.width){
        ctx.save();ctx.translate(x,y);ctx.scale(s,s);
        ctx.beginPath();ctx.rect(0,0,p.w,p.h);ctx.clip();ctx.globalAlpha=mix();
        ctx.drawImage(f,p.centre[0]+.5-p.face/2,p.centre[1]+.5-p.face/2,p.face,p.face);
        ctx.restore();
      }
    }
    const active=one();
    if($("marks").value==="all"){
      p.ref.forEach((v,i)=>{if(i!==active)mark(panel,id,i,false);});
    }
    if($("marks").value!=="off"&&active>=0)mark(panel,id,active,true);
    ctx.restore();
  }
  if(double){ctx.fillStyle="white";ctx.fillRect(width,0,gap,H);}
}
function graph(i){
  const aa=p.ref[i];
  $("history").hidden=!known(aa);
  if(!known(aa))return;
  const data=editions.map(v=>p.records[v].points[i].d);
  const max=Math.max(4,Math.ceil(Math.max(...data.flat().map(Math.abs))/2)*2);
  const x=j=>116+708*j/Math.max(1,editions.length-1), y=a=>208-116*a/max;
  C.clearRect(0,0,900,420);
  C.lineJoin="round";C.lineCap="round";C.font='32px "Noto Sans CJK JP",sans-serif';
  C.textAlign="right";C.fillStyle="#45625c";
  for(const v of [max,0,-max]){
    C.fillText(v,79,y(v)+10);C.beginPath();C.strokeStyle=v===0?"#7a9185":"#d0dad5";
    C.lineWidth=v===0?3:2;C.moveTo(95,y(v));C.lineTo(852,y(v));C.stroke();
  }
  C.textAlign="center";
  editions.forEach((r,j)=>{
    C.fillStyle=$("rhs").value===r?"#006b61":"#455c5a";
    if($("rhs").value===r)C.fillRect(x(j)-23,401,46,6);
    C.fillText(j+1,x(j),385);
  });
  C.fillText("稿",875,385);
  for(const [k,color,label] of [[0,"#00695d","横 u"],[1,"#b34426","縦 v"]]){
    C.strokeStyle=color;C.fillStyle=color;C.lineWidth=5;
    C.setLineDash(k===1?[14,11]:[]);
    C.beginPath();data.forEach((q,j)=>C.lineTo(x(j),y(q[k])));C.stroke();
    C.beginPath();C.moveTo(206+k*340,33);C.lineTo(287+k*340,33);C.stroke();
    C.setLineDash([]);C.fillText(label,358+k*340,44);
    data.forEach((q,j)=>{
      if(k===1)C.fillRect(x(j)-8,y(q[k])-8,16,16);
      else{C.beginPath();C.arc(x(j),y(q[k]),10,0,2*Math.PI);C.fill();}
    });
  }
}
function details(){
  const i=one();
  if(!p||i<0)return;
  const a=p.ref[i],b=rp().points[i],lhs=$("lhs").value,rev=$("rhs").value;
  const out=known(a)&&!valid(a,b,factor());
  const strength=factor()===1?"全幅":factor()===0?"原画の幅":"立体の半幅を加算";
  txt("rule",ed(rev)+"　／　横と縦が読取幅内　・　"+strength);
  for(const [tag,id] of [["visible","visible"],["estimate_visible","guess"]]){
    let n=0,k=0;
    p.ref.forEach((z,j)=>{if(z.cls===tag){n++;if(valid(z,rp().points[j],factor()))k++;}});
    txt(id,k+" / "+n);
  }
  txt("unknown",p.ref.filter(a=>!a.xy).length+" 点");
  $("status").classList.toggle("warn",out||!a.xy);
  txt("status",kinds[a.cls]+(known(a)?"　／　"+(out?"読取幅の外":"読取幅の中")+
    "　±"+(a.radius+factor()*b.radius).toFixed(1)+" px":a.cls==="reference"?"　／　位置合わせのみ":"　／　対応なし"));
  const table=$("values").querySelector("tbody");table.replaceChildren();
  $("values").hidden=!a.xy;
  const append=(header,cols)=>{
    const tr=document.createElement("tr"),th=document.createElement("th");th.textContent=header;tr.append(th);
    for(const val of cols){const td=document.createElement("td");td.textContent=val;tr.append(td);}
    table.append(tr);
  };
  let note="";
  if(a.xy){
    for(const k of ["art",...(lhs==="art"||lhs===rev?[]:[lhs]),rev]){
      const r=xy(k,i);
      append(ed(k),[...r.xy.map(t=>t.toFixed(1)),r.radius.toFixed(1)]);
    }
    append("立体 − 原画",[...b.d.map(q=>fmt(q)),"—"]);
    note="右・下への差が正。";
    if(a.cls==="reference")note+="両瞳は判定に含みません。";
    if(who()==="F01"&&a.k.startsWith("cheek"))note+="第6稿と第7稿で初読の高さが異なります。原画の行 195 で測った横位置は両稿で同じです。第8・9稿はこの高さで記録しています。";
    else if(who()==="F01"&&a.k.includes("ear_rim"))note+="髪の縁と裸耳の最外端が同じ場所かは未確認です。";
    else if(who()==="F01"&&a.k.includes("ear_lobe"))note+="見えている耳垂です。髪に隠れる耳輪とは区別します。";
    else if(who()==="F01"&&a.k.includes("nose_wing"))note+="第5・6稿では同じ形を別の位置で読みました。第7稿は面の傾きを変更しています。";
    else if(who()==="M01"&&a.k.includes("lower_lid"))note+="第7稿で下瞼下の明線と頬の勾配を修正。第8稿から第9稿までの正面の開きは、0.25 mm 刻みの全断面で同じです。";
    else if(a.cls==="estimate_visible")note+="輪郭や陰から推定した位置です。";
    else note+="初読のばらつきと面の広がりを分けて見ます。";
  }else note="原画からは位置を特定できません。立体側の設計点を原画の観測値として数えていません。";
  txt("comment",note);
  graph(i);
  $("focus").disabled=!a.xy;
  $("clean").setAttribute("aria-pressed",String($("marks").value==="off"));
  txt("clean",$("marks").value==="off"?"目印を戻す":"目印を隠す");
  $("key").hidden=$("marks").value==="off";
  const single=!isPair();$("images").classList.toggle("single",single);$("blend").hidden=!single;
  txt("kind",$("view").value==="wipe"?"境の位置":"立体の濃さ");
  txt("part",$("mix").value+"%");
  txt("aName",ed(lhs)+(lhs==="art"?"":"　"+p.records[lhs].samples+" samples"));
  txt("bName",ed(rev)+"　"+rp().samples+" samples");
  $("origin").replaceChildren();
  const lines=["両瞳の中央 ("+p.centre.join(", ")+") に原画角のカメラを固定。原画の顔 "+p.w+" × "+p.h+
    " px、立体の撮影 1,000 × 1,000 px。立体 1 px が原画 0.4 px に対応します。",
    "下の値は保存画像の SHA-256。髪と肌色は原画だけにあり、立体は低光沢の灰色です。目や眉には明度差があります。初稿は 16 サンプルで、以降は 48 サンプルです。",
    "原画の登録範囲　"+p.sha,...new Set([lhs,rev].filter(r=>r!=="art").map(r=>ed(r)+"　"+p.records[r].sha)),
    "選択した撮影原本　"+rp().study];
  for(const l of lines){const para=document.createElement("p");para.textContent=l;$("origin").append(para);}
  redraw();saveHash();
}

function saveHash(){
  const q=new URLSearchParams();
  for(const id of ["who","lhs","rhs","view","feature","marks","mix","width"])q.set(id,$(id).value);
  try{history.replaceState(null,"","#"+q);}catch{}
}
function setFeature(keep){
  p=D[who()];
  const opts=p.ref.map(r=>[r.k,nameOf(r.k)+(r.xy?"":"　・"+kinds[r.cls])]);
  fill("feature",opts);
  set("feature",keep|| (who()==="M01"?"lower_lid_screen_left":"nose_wing_screen_left"));
}
function active(local){
  if(local)center(true);
  details();
}
function advance(d){
  const pos=(one()+d+p.ref.length)%p.ref.length;
  $("feature").selectedIndex=pos;active(mag>1.02);
}
function selectAt(x,y){
  const panel=panels.find(q=>q.lo<=x&&q.lo+q.width>=x);
  if(!panel||$("marks").value==="off")return;
  let best=20,k=null;
  p.ref.forEach((r,i)=>{
    if(!r.xy)return;
    const idx=xy(panel.id,i);
    for(const item of [idx,r]){
      const dx=panel.cx+(item.xy[0]+.5-x0)*panel.s-x,dy=panel.cy+(item.xy[1]+.5-y0)*panel.s-y;
      const d=Math.hypot(dx,dy);
      if(d<best){best=d;k=i;}
    }
  });
  if(k!==null){$("feature").selectedIndex=k;active(false);}
}
function zoom(f,e=null){
  let pin=e?panels.find(q=>q.lo<=e.offsetX&&e.offsetX<=q.lo+q.width):null;
  const before=mag;
  mag=mag*f;limit();
  if(pin){
    x0+=(e.offsetX-pin.cx)*(1-before/mag)/pin.s;
    y0+=(e.offsetY-pin.cy)*(1-before/mag)/pin.s;
  }
  if(mag===1)return center();
  redraw();
}
function download(){
  const header="person,revision,id,observation,source_u,source_v,source_width,read_u,read_v,read_width,native_x,native_y,du,dv,render_fraction,selected_interval,saved_interval,render_sha256";
  const result=[header];
  for(const rev of editions){
    const rec=p.records[rev];
    p.ref.forEach((a,i)=>{
      const b=rec.points[i];
      const yes=f=>!known(a)?"":valid(a,b,f)?"True":"False";
      const row=[who(),rev,a.k,a.cls,...(a.xy||["",""]),a.radius??"",...(b?.xy||["",""]),b?.radius??"",
        ...(b?.native||["",""]),...(b?.d||["",""]),factor(),yes(factor()),yes(1),rec.sha];
      result.push(row.join(","));
    });
  }
  const url=URL.createObjectURL(new Blob([result.join("\r\n")+"\r\n"],{type:"text/csv;charset=utf-8"}));
  const a=document.createElement("a");
  a.href=url;a.download="DV01-"+who()+"-faces.csv";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
async function fetchPicture(pid,rev){
  const key=pid+rev;
  if(cache[key])return;
  const im=new Image();
  im.src=rev==="art"?D[pid].art:D[pid].records[rev].image;
  await im.decode();
  const picture=document.createElement("canvas");
  picture.width=im.naturalWidth;picture.height=im.naturalHeight;
  const c=picture.getContext("2d");
  c.fillStyle="#e7eae5";c.fillRect(0,0,picture.width,picture.height);c.drawImage(im,0,0);
  cache[key]=picture;
}
async function sync(){
  const serial=++seq;
  document.documentElement.dataset.ready="loading";
  const pid=who();
  await Promise.all([$("lhs").value,$("rhs").value].map(r=>fetchPicture(pid,r)));
  if(seq!==serial)return;
  details();dimensions();
  document.documentElement.dataset.ready="true";
}
function bind(){
  $("who").onchange=()=>{setFeature();center(false);sync();};
  $("lhs").onchange=$("rhs").onchange=sync;
  $("width").onchange=details;
  $("feature").onchange=()=>active(mag>1.02);
  $("view").onchange=()=>{details();dimensions();};
  $("mix").oninput=()=>{txt("part",$("mix").value+"%");redraw();saveHash();};
  $("marks").onchange=()=>{if($("marks").value!=="off")hint=$("marks").value;details();};
  $("clean").onclick=()=>{$("marks").value=$("marks").value==="off"?hint:"off";details();};
  $("prev").onclick=()=>advance(-1);$("next").onclick=()=>advance(1);
  $("full").onclick=()=>center(false);$("focus").onclick=()=>center(true);
  $("plus").onclick=()=>zoom(1.36);$("minus").onclick=()=>zoom(1/1.36);
  $("save").onclick=download;
  $("help").onclick=()=>document.querySelector("dialog").showModal();
  const c=$("board");
  c.addEventListener("wheel",e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0014),e);},{passive:false});
  c.onpointerdown=e=>{
    if(e.button!==0||!e.isPrimary)return;
    c.setPointerCapture(e.pointerId);
    drag={id:e.pointerId,x:e.offsetX,y:e.offsetY,x0,y0,s:panels[0].s,moved:false};
  };
  c.onpointermove=e=>{
    if(!drag||drag.id!==e.pointerId)return;
    const dx=e.offsetX-drag.x,dy=e.offsetY-drag.y;
    if(Math.hypot(dx,dy)<3&&!drag.moved)return;
    drag.moved=true;x0=drag.x0-dx/drag.s;y0=drag.y0-dy/drag.s;redraw();
  };
  c.onpointerup=e=>{
    if(!drag||drag.id!==e.pointerId)return;
    if(!drag.moved)selectAt(e.offsetX,e.offsetY);
    drag=null;
  };
  c.onpointercancel=c.onlostpointercapture=()=>{drag=null;};
  c.onkeydown=e=>{
    const actions={ArrowLeft:()=>x0-=.09*p.w/mag,ArrowRight:()=>x0+=.09*p.w/mag,
      ArrowUp:()=>y0-=.09*p.h/mag,ArrowDown:()=>y0+=.09*p.h/mag,"0":()=>center(false),
      "+":()=>zoom(1.3),"-":()=>zoom(1/1.3),"=":()=>zoom(1.3)};
    if(Object.hasOwn(actions,e.key)){e.preventDefault();actions[e.key]();redraw();}
  };
  new ResizeObserver(dimensions).observe(c);
}
async function main(){
  const args=new URLSearchParams(location.hash.slice(1));
  const opts=editions.slice().reverse().map(k=>[k,ed(k)]);
  fill("lhs",[["art","採用原画"],...opts]);fill("rhs",opts);
  for(const id of ["who","lhs","rhs","view","marks","width"])set(id,args.get(id));
  if(args.has("mix"))$("mix").value=Number(args.get("mix"));
  if($("marks").value!=="off")hint=$("marks").value;
  setFeature(args.get("feature"));bind();
  $("busy").hidden=true;document.querySelector("main").hidden=false;
  center();await sync();
}
main().catch(err=>{$("busy").hidden=false;txt("busy","表示できません。"+String(err));});
