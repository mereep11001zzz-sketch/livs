const v=require('./validator/package');
const fs=require('fs'),path=require('path');
(async()=>{const results={version:v.version(),files:{}};
for(const n of fs.readdirSync('fixtures').filter(n=>n.endsWith('.glb')).sort()){
 const b=fs.readFileSync(path.join('fixtures',n));
 try{const report=await v.validateBytes(new Uint8Array(b),{uri:n,format:'glb',maxIssues:1000});
 results.files[n]={errors:report.issues.numErrors,warnings:report.issues.numWarnings,infos:report.issues.numInfos,messages:report.issues.messages};}
 catch(e){results.files[n]={failure:String(e)}}
}
fs.writeFileSync('validator-result.json',JSON.stringify(results,null,2)+'\n');
console.log(JSON.stringify(Object.fromEntries(Object.entries(results.files).map(([k,v])=>[k,{errors:v.errors,warnings:v.warnings,failure:v.failure}]))));
})()
