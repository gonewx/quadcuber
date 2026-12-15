'use strict';
const fs=require('node:fs'),p=require('node:path'),vm=require('node:vm'),cp=require('node:child_process'),assert=require('node:assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const src=JSON.parse(cp.execFileSync(process.execPath,[p.join(__dirname,'five-ev3-medium-layout.cjs'),root],{maxBuffer:100*1024*1024}));
const ctx={window:{}};
vm.runInNewContext(fs.readFileSync(p.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),ctx);
const catalog=ctx.window.QUADCUBER_MESHES;
const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
const q=(axis,d)=>[0,1,2].map(i=>i===axis?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
function r(v,[x,y,z,w]){const a=[x,y,z],t=cross(a,v).map(x=>2*x),u=cross(a,t);return v.map((x,i)=>x+w*t[i]+u[i]);}
const motor=src.parts[0];
motor.center[0]-=4;motor.positions=motor.positions.map((n,i)=>i%3===0?n-4:n);
const parts=[motor];
const beam=qm(q(0,90),q(1,90));
const pin=q(1,90);
function add(id,part,center,quat){
 const s=catalog[part]?.positions;assert.ok(s,part);
 const positions=[];
 for(let j=0;j<s.length;j+=3)positions.push(...r(s.slice(j,j+3),quat).map((n,i)=>n+center[i]));
 parts.push({id,part,center,quat,positions});
}
for(const [y,l,xc,ports] of [[-16,'32524',104,[112,128]],[8,'32316',96,[104]]]){
 add('x-p-real-case-near-rail-'+y,l,[xc,y,-24],beam);
 const bridgeY=y===8?16:y;
 add('x-p-real-case-to-drop-link-'+y,'43857',[76,bridgeY,-40],beam);
 add('x-p-real-case-drop-pin-'+y,'2780',[72,bridgeY,-36],pin);
 if(y===8){
  add('x-p-upper-offset-dogleg','43857',[80,12,-32],q(0,90));
  add('x-p-upper-offset-back-pin','2780',[80,16,-36],pin);
  add('x-p-upper-offset-front-pin','2780',[80,8,-28],pin);
 }else{
  add('x-p-real-case-link-3L-through-'+y,'6558',[80,y,-32],pin);
  add('x-p-real-case-link-1L-spacer-'+y,'18654',[80,y,-32],q(0,90));
 }
 for(const x of ports)add('x-p-real-case-native-receiver-'+y+'-'+x,'2780',[x,y,-28],pin);
}
add('x-p-output-axle-8L','3707',[76,0,-40],q(0,0));
add('x-p-20t-test-gear','32269',[64,0,-40],q(2,90));
const remaining={...src,parts,stage:'test-only, three real case pins at y=-16 and +8, two bridges to carrier',remaining:'Both shaft bearing supports, load fit and qualified tooth mesh are still required'};
process.stdout.write(JSON.stringify(remaining));
