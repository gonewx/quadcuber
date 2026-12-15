'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const cp=require('node:child_process');
const root=process.argv[2]??'/tmp/qc-stock-base';
const zip=p.join(__dirname,'five-ev3-medium-source.zip');
const kit=JSON.parse(fs.readFileSync(p.join(root,'web/native-presentation.json'),'utf8'));
const {THREE,LDrawLoader,LDrawConditionalLineMaterial}=new Function(kit.library+'\nreturn {THREE,LDrawLoader,LDrawConditionalLineMaterial};')();
const normalized=n=>n.replace(/^(parts|p)\//,'').toLowerCase().replaceAll('\\','/');
const nfiles=cp.execFileSync('unzip',['-Z1',zip],{encoding:'utf8'}).trim().split('\n').filter(n=>n.endsWith('.dat'));
const sources=new Map(nfiles.map(n=>[normalized(n),cp.execFileSync('unzip',['-p',zip,n],{encoding:'utf8'}).replaceAll('\r','')]));
assert(sources.has('99455.dat'));
assert([...sources.values()].every(s=>s.includes('!LICENSE')));
const rx=/^1\s+(?:\S+\s+){13}(.+?)\s*$/gm;
for(const [n,b] of sources)for(const hit of b.matchAll(rx))assert(sources.has(normalized(hit[1])),[n,hit[1]]);
let net=0;global.fetch=()=>{net++;throw Error('native package attempted external dependency');};
function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}
const q=(axis,d)=>[0,1,2].map(j=>j===axis?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
function r(v,[x,y,z,w]){const A=[x,y,z],t=cross(A,v).map(x=>2*x),b=cross(A,t);return v.map((x,i)=>x+w*t[i]+b[i]);}

async function main(){
 const pack='0 FILE medium-pose.ldr\n'+fs.readFileSync(p.join(root,'web/candidate-colors.ldr'),'utf8')+
  '\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 99535c01.dat\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 99543.dat\n'+[...sources].map(([n,b])=>'0 FILE '+n+'\n'+b).join('\n');
 const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
 loader.setFileMap(Object.fromEntries([...sources.keys()].map(n=>[n,n])));
 const group=await new Promise((res,rej)=>loader.parse(pack,res,rej));group.updateMatrixWorld(true);
 assert.equal(group.children.length,2);
 const real=[];const hub=[];const v=new THREE.Vector3();
 for(const [child,array] of [[group.children[0],real],[group.children[1],hub]])child.traverse(o=>{
  if(!o.isMesh)return;const a=o.geometry.attributes.position,ix=o.geometry.index;
  for(let j=0;j<(ix?.count||a.count);j++){v.fromBufferAttribute(a,ix?ix.getX(j):j).applyMatrix4(o.matrixWorld);array.push(v.x*.4,-v.y*.4,-v.z*.4);}
 });
 assert.equal(net,0);assert(real.length>0);
 const ctx={window:{}};vm.runInNewContext(fs.readFileSync(p.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),ctx);
 const stock=ctx.window.QUADCUBER_MESHES;
 const parts=[];
 const add=(id,part,c,quat,x=stock[part]?.positions)=>{
  assert(x,id);
  const positions=[];
  for(let i=0;i<x.length;i+=3)positions.push(...r(x.slice(i,i+3),quat).map((v,j)=>v+c[j]));
  parts.push({id,part,center:c,quat,positions});
 };
 const C=[104,0,-40], motorTransform=q(1,-90);
 add('actual-ev3-medium-housing','99535c01',C,motorTransform,real);
 add('actual-ev3-medium-moving-hub','99543',C,motorTransform,hub);
 add('common-splined-output-candidate','3707',[80,0,-40],q(0,0));
 add('rotor-pinion-candidate','32269',[64,0,-40],q(2,90));
 for(const z of [-24,-56]){
  add('real-motor-side-beam-'+z,'32523',[124,-16,z],qm(q(0,90),q(1,90)));
  for(const x of [116,132])add('native-mount-pin-'+z+'-'+x,'2780',[x,-16,z===-24?-28:-52],q(1,90));
 }
 const shell=sources.get('99535.dat');
 const mounts=shell.split('\n').filter(l=>l.endsWith('peghole.dat')).map(l=>l.trim().split(/\s+/)).filter(x=>Math.abs(Number(x[2]))===30 && Number(x[3])===40);
 assert.equal(mounts.length,4);
 const nominalHoles=mounts.map(x=>r([x[2]*.4,-x[3]*.4,-x[4]*.4],motorTransform).map((v,j)=>Math.round(C[j]+v)));
 const data={geometry_only:true,hardware_powers:false,part_page:'https://library.ldraw.org/parts/15118',
 zip_sha256:crypto.createHash('sha256').update(fs.readFileSync(zip)).digest('hex'),licenses:[...new Set([...sources.values()].map(x=>x.split('\n').find(l=>l.includes('!LICENSE')).trim()))],
 dependencies:sources.size,motor_triangles:(real.length+hub.length)/9,source_mount_mouths_xyz_mm:nominalHoles,
 nominal_splined_hub_x_span_mm:[104,112],shaft_x_span_mm:[48,112],pinion_center_mm:[64,0,-40],parts};
 console.log(JSON.stringify(data));
}
main().catch(e=>{ console.error(e);process.exitCode=1; });
