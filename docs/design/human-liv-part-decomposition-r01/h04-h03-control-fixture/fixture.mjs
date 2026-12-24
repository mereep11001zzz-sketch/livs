const run = function(){
  const baselines=[
    {id:"adult-independent-A",anchor:"A-stable",base:8,profile:[-4,2,7],other:{eye:2,ear:-1,body:4}},
    {id:"adult-independent-B",anchor:"B-stable",base:9,profile:[-2,5,10],other:{eye:-3,ear:2,body:1}}
  ];
  const neutral={bridge:0,leftWing:0,rightWing:0,cheek:0};
  const axes=Object.keys(neutral);
  const clone=x=>JSON.parse(JSON.stringify(x));
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const resolve=(base,p,expression=0)=>{
    const thickness=base.base-p.leftWing-p.cheek;const thicknessR=base.base-p.rightWing-p.cheek;
    return {identity:base.id,anchor:base.anchor,other:clone(base.other),neutralProxy:[base.profile[0]+p.bridge,base.profile[1]+p.leftWing+p.cheek,base.profile[2]+p.rightWing+p.cheek],support:[thickness,thicknessR],expressionProxy:[base.profile[1]+p.leftWing+p.cheek+expression,base.profile[2]+p.rightWing+p.cheek+expression]};
  };
  const validate=(base,p)=>{
    if(!axes.every(k=>Number.isInteger(p[k])&&p[k]>=-3&&p[k]<=3))return {ok:false,why:"axis-range"};
    const s=resolve(base,p).support;
    if(Math.min(...s)<3)return {ok:false,why:"coupled-support",left:s[0],right:s[1],minimum:3,allowance:base.base-3};
    return {ok:true};
  };
  const make=(base)=>({id:base.id,version:1,draft:clone(neutral),undo:[]});
  const edit=(base,state,patch)=>{
    if(state.id!==base.id||Object.keys(patch).some(k=>!axes.includes(k)))return {ok:false,state,why:"identity-or-axis"};
    const proposal=Object.assign({},state.draft,patch);const v=validate(base,proposal);
    if(!v.ok)return {ok:false,state,...v};
    return {ok:true,state:{...state,draft:proposal,undo:[...state.undo,clone(state.draft)]}};
  };
  const undo=state=>state.undo.length?{...state,draft:state.undo[state.undo.length-1],undo:state.undo.slice(0,-1)}:state;
  const direct=(base,patches)=>patches.reduce((state,patch)=>{let e=edit(base,state,patch);if(!e.ok)throw Error("unexpected invalid");return e.state;},make(base));
  const tests=[];const check=(id,condition,details)=>tests.push({id,pass:Boolean(condition),details});
  const a=baselines[0], b=baselines[1];
  const end={bridge:1,leftWing:2,rightWing:-1,cheek:1};
  const d=direct(a,[{bridge:1},{leftWing:2},{rightWing:-1},{cheek:1}]);
  const rev=direct(a,[{cheek:1},{rightWing:-1},{leftWing:2},{bridge:1}]);
  check("H0401-order",equal(d.draft,rev.draft)&&equal(resolve(a,d.draft),resolve(a,rev.draft)),"Canonical neutral input and support equivalent for valid reverse path.");
  const batch=direct(a,[{bridge:1,leftWing:1,rightWing:-1},{leftWing:2,cheek:1}]);
  check("H0402-conditional-preset-path",equal(batch.draft,end)&&equal(resolve(a,batch.draft),resolve(a,d.draft)),"Hypothetical preset then drag; D04 awaiting decision.");
  const rewind=undo(d);
  check("H0403-undo",equal(rewind.draft,{bridge:1,leftWing:2,rightWing:-1,cheek:0}),"Undo restores full prior draft exactly.");
  const again=edit(a,rewind,{cheek:1});
  check("H0404-reapply",again.ok&&equal(resolve(a,again.state.draft),resolve(a,d.draft)),"Redo produces same synthetic state.");
  const reload=JSON.parse(JSON.stringify(d));
  check("H0405-reload",equal(reload,d)&&equal(resolve(a,reload.draft,1),resolve(a,d.draft,1)),"Save/reload plus smile proxy preserves support and canonical geometry.");
  const left=edit(a,make(a),{leftWing:3}), cheek=edit(a,make(a),{cheek:3});
  check("H0406-axis-alone",left.ok&&cheek.ok&&resolve(a,left.state.draft).support[0]===5&&resolve(a,cheek.state.draft).support[0]===5,"Endpoints alone pass: synthetic support 5.");
  const bad=edit(a,left.state,{cheek:3});
  check("H0407-combined-reject",!bad.ok&&bad.why==="coupled-support"&&bad.left===2&&bad.minimum===3&&equal(bad.state,left.state),"Both endpoints combine into 2 < 3; preserve last valid draft; report actual coupled boundary.");
  const badRev=edit(a,cheek.state,{leftWing:3});
  check("H0408-reverse-invalid",!badRev.ok&&equal(badRev.state,cheek.state),"Reversed invalid path preserves its own last valid state; no silent correction.");
  check("H0409-asymmetry",resolve(a,d.draft).support[0]!==resolve(a,d.draft).support[1]&&d.draft.rightWing===-1,"Left and right not unintentionally mirrored.");
  check("H0410-non-target",equal(resolve(a,d.draft).other,a.other)&&equal(resolve(a,neutral).other,resolve(a,d.draft,1).other),"Untouched properties and identity anchored.");
  check("H0411-expression",equal(resolve(a,d.draft).support,resolve(a,d.draft,1).support)&&equal(resolve(a,d.draft).neutralProxy,resolve(a,d.draft,1).neutralProxy)&&!equal(resolve(a,d.draft).expressionProxy,resolve(a,d.draft,1).expressionProxy),"Temporary expression does not overwrite neutral state.");
  const bEdit=direct(b,[end]), bRepeat=direct(b,[{cheek:1},{bridge:1,rightWing:-1},{leftWing:2}]);
  check("H0412-two-independent",equal(resolve(b,bEdit.draft),resolve(b,bRepeat.draft))&&!equal(resolve(a,d.draft).neutralProxy,resolve(b,bEdit.draft).neutralProxy)&&resolve(a,d.draft).identity!==resolve(b,bEdit.draft).identity,"Different independently defined fixtures remain distinct with same normalized edits.");
  const ra=edit(a,d,{bridge:4});const rb=edit(b,d,{cheek:0});const rc=edit(a,d,{bogus:0});
  check("H0413-range-identity-axis",!ra.ok&&!rb.ok&&!rc.ok&&equal(ra.state,d)&&equal(rb.state,d)&&equal(rc.state,d),"Reject out-of-range, wrong identity, unrecognized axis.");
  return {fixture:"H04/H03 parameter transaction",synthetic_only:true,unit:"arbitrary dimensionless integers; no anatomy/geometry/UI claims",D04:"conditional preset path unapproved",tests,passed:tests.filter(t=>t.pass).length,total:tests.length,example:{individual:left.state.draft,rejected:{left:bad.left,minimum:bad.minimum,allowance:bad.allowance},independent:[resolve(a,d.draft),resolve(b,bEdit.draft)]}};
};
const result=run();
console.log(JSON.stringify(result,null,2));
if(result.passed!==result.total)process.exitCode=1;
