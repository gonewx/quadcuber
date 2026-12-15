'use strict';
// Positively preloaded horizontal spring / right-angle toe coupon; no full palm power.
const fs=require('fs'),vm=require('vm'),p=require('path'),cp=require('node:child_process'),assert=require('assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const skipB=process.argv.includes('--no-b');
const f=n=>fs.readFileSync(p.join(root,n),'utf8'),kit=JSON.parse(f('web/native-presentation.json'));
const {THREE,LDrawLoader,LDrawConditionalLineMaterial}=new Function(kit.library+'\nreturn {THREE,LDrawLoader,LDrawConditionalLineMaterial};')();
const ctx={window:{}};vm.runInNewContext(f('mechanical/experiments/three-way/viewer/meshes.js'),ctx);
const catalog=ctx.window.QUADCUBER_MESHES, zip=p.join(__dirname,'five-89953-soft-shock-source.zip');
const normal=n=>n.replace(/^(parts|p)\//,'').replaceAll('\\','/').toLowerCase();
const names=cp.execFileSync('unzip',['-Z1',zip],{encoding:'utf8'}).trim().split('\n').filter(x=>x.endsWith('.dat'));
const native=new Map(names.map(n=>[normal(n),cp.execFileSync('unzip',['-p',zip,n],{encoding:'utf8'}).replaceAll('\r','')]));
for(const x of native.values())for(const match of x.matchAll(/^1\s+(?:\S+\s+){13}(.+?)\s*$/gm))assert(native.has(normal(match[1])),match[1]);
let network=0;global.fetch=()=>{++network;throw Error('external native fetch');};
const Q=(axis,d)=>[0,1,2].map(i=>i===axis?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d],qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
function r(v,[x,y,z,w]){const a=[x,y,z],t=cross(a,v).map(x=>2*x),u=cross(a,t);return v.map((x,i)=>x+w*t[i]+u[i]);}

async function main(){
 const text='0 FILE soft-shock-components.ldr\n'+f('web/candidate-colors.ldr')+
  '\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 4255.dat\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 4254.dat\n'+
   [...native].map(([n,s])=>'0 FILE '+n+'\n'+s).join('\n');
 const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
 loader.setFileMap(Object.fromEntries([...native.keys()].map(n=>[n,n])));
 const o=await new Promise((r,s)=>loader.parse(text,r,s));o.updateMatrixWorld(true);
 assert.equal(o.children.length,2);assert.equal(network,0);
 const vec=new THREE.Vector3(),surfaces=[];
 for(const group of o.children){
  const pts=[];group.traverse(x=>{if(!x.isMesh)return;const a=x.geometry.attributes.position,ix=x.geometry.index;
   for(let i=0;i<(ix?.count??a.count);i++){vec.fromBufferAttribute(a,ix?ix.getX(i):i).applyMatrix4(x.matrixWorld);pts.push(vec.x*.4,-vec.y*.4,-vec.z*.4);}
  });assert(pts.length>9);surfaces.push(pts);
 }
 const B=skipB?[]:JSON.parse(cp.execFileSync(process.execPath,[p.join(__dirname,'five-x-tolerant-b.cjs'),root],{maxBuffer:100*1024*1024})).parts;
 const parts=B.filter(x=>! /(^actual-rubber|^spring-|^moving-toe-key|^two-cheek-hard-pivot-16|^genuine-pivot|^pivot-retainer|^base-mount-pin-48-|^base-mount-pin-32-.*-28$|^base-mount-pin-40-.*-28$|^base-tie-(16|56)$|^base-tie-retainer-.*-38$|^coupon-local-base-)/.test(x.id));
 function add(id,part,xyz,q,group,external){
  const m=external??catalog[part]?.positions;assert(m,part);const positions=[];
  for(let i=0;i<m.length;i+=3)positions.push(...r(m.slice(i,i+3),q).map((x,j)=>x+xyz[j]));
  parts.push({id,part:part+'.dat',center:xyz,quat:q,group,side:1,positions, ...(external?{local_mesh:external}:{} )});
 }
 const Z=Q(1,90),vertical=Q(0,90),long=qm(Q(0,90),Q(1,90));
 add('outer-pivot-cheek-32','32316',[48,-40,32],vertical,'fixed');
 add('new-four-stack-pivot-axle','3706',[48,-32,16],Z,'fixed');
 add('pivot-middle-sleeve','3713',[48,-32,24],Z,'fixed');
 for(const z of [-6,38])add('pivot-positive-axial-stop-'+z,'32123a',[48,-32,z],Q(0,0),'fixed');
 add('stock-32140-right-angle-lever','32140',[24,-32,16],[.5,-.5,-.5,.5],'moving-toe');
 add('shoe-lever-native-pin','2780',[40,-32,12],Z,'moving-toe');
 add('shock-mobile-eye-native-pin','2780',[48,-40,20],Z,'moving-toe');
 for(const z of [16,32]){
  add('positive-shock-anchor-post-'+z,'32316',[88,-48,z],vertical,'fixed');
 }
 add('shock-fixed-eye-axle','3705',[88,-40,24],Z,'fixed');
 for(const z of [10,38])add('shock-fixed-eye-axle-stop-'+z,'32123a',[88,-40,z],Q(0,0),'fixed');
 add('shock-base-two-lane-tie','3707',[88,-56,24],Z,'fixed');
 add('shock-base-two-lane-spacer-24','18654',[88,-56,24],vertical,'fixed');
 for(const z of [2,46])add('shock-base-two-lane-stopper-'+z,'32123a',[88,-56,z],Q(0,0),'fixed');
 add('shoe-base-inner-pivot-to-spine','2780',[48,-56,4],Z,'fixed');
 add('shoe-base-outer-pivot-to-spine','2780',[48,-56,36],Z,'fixed');
 add('three-plane-lower-stop-post-anchor','6558',[32,-56,32],Z,'fixed');
 add('lower-stop-post-sole-spacer','18654',[32,-56,32],vertical,'fixed');
 for(const x of [16,56]){
  add('two-sole-long-tie-'+x,'3707',[x,-56,24],Z,'fixed');
  add('outer-tie-retainer-'+x,'32123a',[x,-56,46],Q(0,0),'fixed');
 }
 for(const z of [8,40])add('stock-extension-base-beam-'+z,'32278',[56,-56,z],long,'fixed');
 add('shock-anchor-native-shell','4255',[88,-40,24],Q(2,-90),'shock-shell',surfaces[0]);
 add('shock-anchor-native-piston','4254',[48,-40,24],Q(2,-90),'shock-piston',surfaces[1]);
 const vals=native.get('89953.dat').match(/^1 16 0 (\d+) 0 .*4254\.dat/m);assert(vals);
 console.log(JSON.stringify({pivot:[48,-32,8],fixed_eye:[88,-40,24],mobile_eye:[48,-40,24],
  native_free_eye_to_eye_mm:.4*Number(vals[1]),parts,shock_ref:'https://library.ldraw.org/parts/list?tableSearch=89953.dat',
  parsed_libraries:native.size,coil_left_undeformed_and_not_rendered:true,commands_implemented:false,stand_mm:0,physical_force_status:'unknown'}));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
