// Exercise the public download handler locally using the generated files.
const fs=require("fs"),vm=require("vm"),assert=require("assert/strict");
const path=require('node:path');
process.chdir(path.resolve(__dirname,'..'));
const versions=require('../data/releases.json');
const artifacts=path.resolve(process.env.MCLG_RELEASES || '../releases','iOS');
const html=fs.readFileSync("dist/index.html","utf8");
const script=html.split("<script>")[1].split("</script>")[0];
const elements={"ipa-sha":{textContent:html.match(/id="ipa-sha">([^<]+)/)[1]},"ipa-info":{},"get-ipa":{dataset:{}}};
elements['old-ipa']={dataset:{}};elements['old-info']={};
elements['old-sha']={textContent:html.match(/id="old-sha">([^<]+)/)[1]};
let broken=false,clicked=0;
const document={getElementById:id=>elements[id],body:{appendChild:a=>elements[a.id]=a},createElement:()=>({click(){clicked++}})};
const fetch=async file=>({ok:true,arrayBuffer:async()=>broken?new Uint8Array(5):fs.readFileSync("dist/"+file)});
vm.runInNewContext(script,{fetch,document,crypto:require('crypto').webcrypto,Blob,URL});
(async()=>{
 for(const [key,save,name] of [['get-ipa','save-ipa',path.join(artifacts,versions.horizon,'MCLG-Horizon.ipa')],['old-ipa','save-old',path.join(artifacts,versions.legacy,'MCLG-iOS-0.1.ipa')]]){
 const button=elements[key]; clicked=0;broken=true;await button.onclick();assert.equal(clicked,0);assert.equal(button.disabled,false);
 broken=false;await button.onclick();assert.equal(clicked,1);
 const link=elements[save];assert.equal(link.download,path.basename(name));
 const file=require('node:buffer').resolveObjectURL(link.href);
 assert(Buffer.from(await file.arrayBuffer()).equals(fs.readFileSync(name)));
 await button.onclick();assert.equal(clicked,2);
 URL.revokeObjectURL(link.href);}
 console.log('PASS truncated download rejected, retry, exact IPA, save again');
})().catch(e=>{console.error(e);process.exit(1)});
