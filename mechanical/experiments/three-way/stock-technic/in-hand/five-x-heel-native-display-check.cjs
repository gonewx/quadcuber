'use strict';
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict');
const input=p.resolve(process.argv[2]??p.join(__dirname,'five-x-heel-short-stop-inspection.mpd'));
const expected=Number(process.argv[3]??427);
const root=process.argv[4]??p.resolve(__dirname,'../../../../..');
const pack=fs.readFileSync(input,'utf8');
assert.match(pack,/^0 FILE .+\n0 DIGITAL STOCK HOLD/m);
const names=[...pack.matchAll(/^0 FILE (.+)$/gm)].map(m=>m[1]);
const deck=JSON.parse(fs.readFileSync(p.join(root,'web/native-presentation.json'),'utf8'));
const {LDrawLoader,LDrawConditionalLineMaterial}=new Function(deck.library+'\nreturn {LDrawLoader,LDrawConditionalLineMaterial};')();
const colors=fs.readFileSync(p.join(root,'web/candidate-colors.ldr'),'utf8');
let urls=0;global.fetch=()=>{urls++;throw Error('No network may load a native picture.');};
const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
loader.setFileMap(Object.fromEntries(names.map(n=>[n,n])));
const d=pack.replace('\n','\n'+colors+'\n');
async function main(){
 const G=await new Promise((resolve,reject)=>loader.parse(d,resolve,reject));
 assert.equal(G.children.length,expected);
 let faces=0;G.traverse(o=>{if(o.isMesh)faces+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;});
 assert(faces>400000);
 assert.equal(urls,0);
 const fixedId=[...pack.matchAll(/^0 QC (center-(?:cap|rod)-[-0-9]+)\n(1 .+)$/gm)].map(m=>[m[1],m[2]]);
 const a=fs.readFileSync(p.join(__dirname,'five-x-direct-v4.mpd'),'utf8');
 const old=new Map([...a.matchAll(/^0 QC (center-(?:cap|rod)-[-0-9]+)\n(1 .+)$/gm)].map(m=>[m[1],m[2]]));
 assert.equal(fixedId.length,8);
 assert(fixedId.every(([n,l])=>old.get(n).trim().split(/\s+/).slice(2).join(' ')===l.trim().split(/\s+/).slice(2).join(' ')));
 console.log(JSON.stringify({status:'OFFLINE_RENDER_HOLD',partRoots:G.children.length,nativeMeshTriangles:faces,networkRequests:urls,fixedOriginalCenterCapRodCount:8,layerCommits:0,loadTest:false},null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
