/* Rebuild offline meshes with the repository's embedded Three / LDraw Loader. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const repo=path.resolve(__dirname,'../../../..');
const deck=JSON.parse(fs.readFileSync(path.join(repo,'web/native-presentation.json'),'utf8'));
const {THREE,LDrawLoader,LDrawConditionalLineMaterial}=new Function(deck.library+'\nreturn {THREE,LDrawLoader,LDrawConditionalLineMaterial};')();
const colors=fs.readFileSync(path.join(repo,'web/candidate-colors.ldr'),'utf8');
const lib=new Map(),defaults=new Set();
const normalize=s=>s.trim().replace(/\\/g,'/').toLowerCase();
const type1=/^1\s+(?:\S+\s+){13}(.+?)\s*$/;
function ingest(file){
 const data=fs.readFileSync(file,'utf8').replace(/\r/g,'');
 const blocks=data.split(/^0 FILE /m).slice(1).map(b=>{const i=b.indexOf('\n');return [b.slice(0,i).trim(), b.slice(i+1)];});
 if(!blocks.length)return;
 for(const line of blocks[0][1].split('\n')){const m=line.match(type1);if(m&&m[1].endsWith('.dat'))defaults.add(normalize(m[1]));}
 for(const [name,body] of blocks.slice(1)) if(!lib.has(name.toLowerCase()))lib.set(name.toLowerCase(),body.replace(/^0 NOFILE.*$/gm,''));
}
const models=path.join(repo,'generated/mechanical/models');
for(const file of fs.readdirSync(models).filter(n=>n.endsWith('.mpd')).sort())ingest(path.join(models,file));
for(const d of ['four-arm','in-hand','turntable']){const root=path.resolve(__dirname,'..',d);if(fs.existsSync(root))for(const f of fs.readdirSync(root).filter(n=>n.endsWith('.mpd')).sort())ingest(path.join(root,f));}
for(const f of process.env.QC_EXTRA_MPD?.split(path.delimiter).filter(Boolean)||[])ingest(f);
function declared(){const names=new Set(defaults);for(const scheme of ['four-arm','in-hand','turntable']){
 const dir=path.resolve(__dirname,'..',scheme);if(!fs.existsSync(dir))continue;
 for(const f of fs.readdirSync(dir).filter(f=>/\.js$/.test(f))){
 const data=fs.readFileSync(path.join(dir,f),'utf8');
 for(const m of data.matchAll(/["']((?:[a-z]*\d)[a-z\d_-]{2,}(?:\.dat)?)["']/gi)){
 const v=m[1].toLowerCase().replace(/\.dat$/,'')+'.dat';if(lib.has(v))names.add(v);
 }}
 }return [...names].filter(n=>lib.has(n)).sort();}
async function main(){
 const names=declared();
 for(const n of process.argv.slice(2)) if(!names.includes(n)){assert(lib.has(n),'Repository geometry missing: '+n);names.push(n);}
 assert(names.length,'No embedded parts located');
 const head=names.map(n=>'1 16 0 0 0 1 0 0 0 1 0 0 0 1 '+n).join('\n');
 const mpd='0 FILE three-way-assets.ldr\n'+colors+'\n'+head+'\n'+[...lib].map(([n,b])=>'0 FILE '+n+'\n'+b).join('\n');
 const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
 loader.setFileMap(Object.fromEntries([...lib.keys()].map(n=>[n,n])));
 let ext=0;global.fetch=(url)=>{ext++;throw Error('External dependency '+url);};
 const group=await new Promise((resolve,reject)=>loader.parse(mpd,resolve,reject));group.updateMatrixWorld(true);
 assert.equal(group.children.length,names.length);
 const out={};
 const used=new Set();
 function trace(n){if(used.has(n)||!lib.has(n))return;used.add(n);for(const l of lib.get(n).split('\n')){const m=l.match(type1);if(m) trace(normalize(m[1]));}}
 names.forEach(trace);
 const notices=[...used].sort().map(n=>{
   const b=lib.get(n),head=b.split('\n').filter(l=>/^0 (?:Name:|Author:|!LICENSE|!LDRAW_ORG)/.test(l.trim()));return n+'\n'+head.join('\n');
 }).join('\n\n');
 fs.writeFileSync(path.join(__dirname,'LDRAW-NOTICES.txt'),'LDraw part and primitive credits, from the existing embedded repository MPD library.\nUpstream: https://library.ldraw.org/ . See individual license records below.\nMeshes transformed to millimeters and converted to a triangle buffer.\nThe embedded Geekservo mesh is an approximate model from the existing project, not an official LDraw part.\n\n'+notices+'\n');

 for(let i=0;i<names.length;i++){
   const positions=[],vec=new THREE.Vector3();
   group.children[i].traverse(obj=>{
    if(!obj.isMesh)return;
    const a=obj.geometry.attributes.position, ix=obj.geometry.index;
    for(let k=0;k<(ix?.count||a.count);k++){
     vec.fromBufferAttribute(a,ix?ix.getX(k):k).applyMatrix4(obj.matrixWorld);
     positions.push(...[vec.x*.4,-vec.y*.4,-vec.z*.4].map(x=>Math.round(x*1000)/1000));
    }
   });
   assert(positions.length>0 && positions.length%9===0,names[i]);
   out[names[i].replace(/\.dat$/,'')]={positions,...(/^geekservo\.dat$/i.test(names[i])?{approximate:true}:{})};
 }
 assert.equal(ext,0);
 fs.writeFileSync(path.join(__dirname,'runtime.js'),deck.library+'\nwindow.THREE=THREE;\n');
 fs.writeFileSync(path.join(__dirname,'meshes.js'),'window.QUADCUBER_MESHES='+JSON.stringify(out)+';\n');
 console.log(names.length+' LDraw part meshes, 0 network requests');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
