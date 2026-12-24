// R01 synthetic design counterexample, run with Node.js from this directory.
import fs from 'node:fs';
function evaluatePrivacy(data) {
  const fields=["id","name","age","region","activity","public_history"];
  const clone=a=>JSON.parse(JSON.stringify(a));
  const eligible=c=>c.world===data.world.id&&c.live&&c.controller===null&&c.reserved===null;
  function result(cs,bad=false){
    const preferences=data.prefs;
    const items=cs.filter(eligible).map(c=>{
      const reasons=["region","activity"].filter(k=>preferences[k]&&preferences[k]===c[k]);
      if(preferences.age&&preferences.age[0]<=c.age&&preferences.age[1]>=c.age)reasons.push("age");
      let score=reasons.length;
      if(bad&&c.private_memory==="fixture-secret-mutant")score+=2;
      return {row:Object.fromEntries(fields.map(k=>[k,c[k]])),reasons,score};
    }).sort((a,b)=>b.score-a.score||a.row.id.localeCompare(b.row.id));
    return {count:items.length,visible:items.map(x=>({...x.row,matching:x.reasons}))};
  }
  const base=clone(data.candidates);
  const privateChange=clone(base);privateChange.find(c=>c.id==="L02").private_memory="fixture-secret-mutant";privateChange.find(c=>c.id==="L02").revision++;
  const visibleChange=clone(base);visibleChange.find(c=>c.id==="L02").region="街";visibleChange.find(c=>c.id==="L02").revision++;
  const eligibilityChange=clone(base);eligibilityChange.find(c=>c.id==="L02").controller="fixture-other-player";eligibilityChange.find(c=>c.id==="L02").revision++;
  const a=result(base),b=result(privateChange),c=result(privateChange,true),d=result(visibleChange),e=result(eligibilityChange);
  const eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
  const noSecret=x=>x.visible.every(c=>!Object.hasOwn(c,"private_memory")&&!Object.hasOwn(c,"revision"));
  const checks=[
    {id:"EP01",pass:eq(a,b),description:"Visible output unchanged with private-only mutation, excluding authoritative revision"},
    {id:"EP02",pass:!eq(a,c)&&noSecret(c),description:"Negative-control private scorer alters ranking despite no secret in output; reject scorer"},
    {id:"EP03",pass:!eq(a,d)&&d.visible.find(x=>x.id==="L02").matching.includes("region"),description:"Positive control: public region changes match reasons"},
    {id:"EP04",pass:e.count===a.count-1&&!e.visible.some(x=>x.id==="L02"),description:"Positive control: actual eligibility changes candidate count"},
    {id:"EP05",pass:privateChange.find(c=>c.id==="L02").revision!==base.find(c=>c.id==="L02").revision,description:"Separate authoritative version changed; visible output isn't reservation authority"}
  ];
  return {scope:"Synthetic JS design counterexample from R01 sample data. Does not execute Python fixture, runtime, game UI or free-text parser. Adaptive follow-up output, actual reservation and transport authority tests remain open.",checks,passed:checks.filter(x=>x.pass).length,total:checks.length,ranking:{base:a.visible.map(x=>x.id),privateOnly:b.visible.map(x=>x.id),badPrivateScorer:c.visible.map(x=>x.id),visibleRegionChange:d.visible.map(x=>x.id),eligibleChange:e.visible.map(x=>x.id)},counts:{base:a.count,privateOnly:b.count,badPrivateScorer:c.count,eligibleChange:e.count},visibleOutput:{base:a,privateOnly:b,badPrivateScorer:c,visibleRegionChange:d,eligibleChange:e}};
}
const data=JSON.parse(fs.readFileSync(new URL('./sample-data.json',import.meta.url),'utf8'));
const result=evaluatePrivacy(data);
console.log(JSON.stringify(result,null,2));
if(result.passed!==result.total)process.exitCode=1;
