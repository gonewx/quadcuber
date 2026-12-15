'use strict';
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm'), assert=require('node:assert/strict'), crypto=require('node:crypto');
const base=process.env.QC_FROZEN;
const web=path.join(base,'web'), {LDrawLoader,LDrawConditionalLineMaterial}=require(path.join(web,'dependencies-classic.cjs'));
const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(web,'candidate-source-adapter.js'),'utf8'),ctx);
const colors=fs.readFileSync(path.join(web,'candidate-colors.ldr'),'utf8');
let fetches=0;global.fetch=()=>{fetches++;throw Error('Unexpected external native geometry lookup');};
function fileKey(v){return v.trim().replace(/[\\]/g,'/').toLowerCase();}
async function inspect(file){
 const raw=fs.readFileSync(file,'utf8');assert(!/\b32017\.dat\b/i.test(raw));
 const sections=new Set(), refs=[];
 let count=0;
 for(const l of raw.split(/\r?\n/)){
  const m=l.match(/^0\s+FILE\s+(.+)$/i);
  if(m)sections.add(fileKey(m[1]));
  const a=l.trim().split(/\s+/);
  if(a[0]==='1'){refs.push(fileKey(a.slice(14).join(' ')));if(sections.size===1)count++;}
 }
 for(const n of ['3706.dat','32525.dat','32526.dat','32269.dat','18938.dat'])assert(sections.has(n),n);
 const missing=refs.filter(n=>!sections.has(n));assert.deepEqual(missing,[]);
 assert.equal(count,600);
 const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
 const src=ctx.CandidateSourceAdapter.prepare(loader,raw,colors);
 const scene=await new Promise((ok,fail)=>{const timeout=setTimeout(()=>fail(Error('offline loader timeout')),120000);
  loader.parse(src,x=>{clearTimeout(timeout);ok(x)},e=>{clearTimeout(timeout);fail(e)});});
 assert.equal(scene.children.length,count);
 assert.equal(fetches,0);
 let tri=0,objects=0;
 scene.traverse(a=>{if(a.isMesh){objects++;tri+=(a.geometry.index?.count??a.geometry.attributes.position.count)/3;}});
 assert(tri>400000);
 return {file:path.basename(file),sha256:crypto.createHash('sha256').update(raw).digest('hex'),originalNativeRootParts:count,
    embeddedFileDefinitions:sections.size,triangularFaces:tri,meshObjects:objects,externalRequests:fetches};
}
(async()=>{const out=[];for(const f of process.argv.slice(2))out.push(await inspect(f));console.log(JSON.stringify({physicalAcceptance:false,frames:out},null,2));})().catch(e=>{console.error(e);process.exitCode=1;});
