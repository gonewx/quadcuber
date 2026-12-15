"use strict";
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const base=process.env.QC_FROZEN||'/tmp/qc-stock-base';
const web=path.join(base,'web');
const {LDrawLoader,LDrawConditionalLineMaterial}=require(path.join(web,'dependencies-classic.cjs'));
const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(web,'candidate-source-adapter.js'),'utf8'),ctx);
const colors=fs.readFileSync(path.join(web,'candidate-colors.ldr'),'utf8');
let fetches=0;global.fetch=()=>{fetches++;throw Error('Unexpected external geometry request')};
const normalized=v=>v.trim().replace(/\\/g,'/').toLowerCase();
async function load(file){
 const raw=fs.readFileSync(file,'utf8');assert(!/\b32017\.dat\b/i.test(raw),'prohibited all-round thin beam');
 const sections=new Set(),uses=new Set();
 let parts=0;
 for(const line of raw.split(/\r?\n/)){
  const f=/^0\s+FILE\s+(.+)$/i.exec(line);
  if(f)sections.add(normalized(f[1]));
  const type=line.trim().split(/\s+/);
  if(type[0]==='1'){uses.add(normalized(type.slice(14).join(' ')));if(sections.size===1)parts++}
 }
 const unresolved=[...uses].filter(z=>!sections.has(z));
 assert.equal(unresolved.length,0,JSON.stringify(unresolved));
 for(const n of ['5713.dat','15462.dat','18654.dat','11478.dat','32062.dat'])assert(sections.has(n),n);
 const loader=new LDrawLoader();
 loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
 const src=ctx.CandidateSourceAdapter.prepare(loader,raw,colors);
 const scene=await new Promise((resolve,reject)=>{
   const timeout=setTimeout(()=>reject(new Error('Offline parse timeout')),120000);
   loader.parse(src,v=>{clearTimeout(timeout);resolve(v)},e=>{clearTimeout(timeout);reject(e)});
 });
 assert.equal(scene.children.length,parts);
 let meshes=0,triangles=0,unknown=0;
 scene.traverse(o=>{
  if(o.isMesh){meshes++;triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3}
  for(const m of(Array.isArray(o.material)?o.material:o.material?[o.material]:[]))
     if(m.color?.getHexString()==='ff00ff')unknown++;
 });
 assert.equal(unknown,0);assert.equal(fetches,0);
 return {file:path.basename(file),parts,mesh_objects:meshes,native_triangles:triangles,defined_sections:sections.size,sha256:crypto.createHash('sha256').update(raw).digest('hex'),external_geometry_requests:fetches};
}
(async()=>{
 const res=[];
 for(const name of process.argv.slice(2)){
   const a=await load(name);res.push(a);console.log(JSON.stringify(a));
 }
 fs.writeFileSync(path.join(__dirname,'stock-cross-ended-offline-proof.json'),JSON.stringify({physicalAcceptance:false,cases:res},null,2)+'\n');
})().catch(e=>{console.error(e);process.exit(1)});
