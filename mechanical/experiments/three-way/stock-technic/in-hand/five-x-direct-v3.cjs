'use strict';
const fs=require('fs'),vm=require('vm'),p=require('path'),cp=require('child_process'),assert=require('assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const run=n=>JSON.parse(cp.execFileSync(process.execPath,[p.join(__dirname,n),root],{maxBuffer:100*1024*1024}));
const chosen=run('five-x-direct.cjs').configs.find(x=>x.id==='outside-cup');
const motors=run('five-ev3-medium-split.cjs').parts.slice(0,2);
for(const motor of motors){motor.center=motor.center.map((x,i)=>x+[20,0,40][i]);motor.positions=motor.positions.map((x,i)=>x+[20,0,40][i%3]);}
const g={window:{}};vm.runInNewContext(fs.readFileSync(p.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),g);
const catalog=g.window.QUADCUBER_MESHES;
const parts=[...motors];
const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
const q=(axis,d)=>[0,1,2].map(i=>i===axis?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
function r(v,[x,y,z,w]){const a=[x,y,z],t=cross(a,v).map(x=>2*x),u=cross(a,t);return v.map((x,i)=>x+w*t[i]+u[i]);}
function add(id,part,center,quat){
 const x=catalog[part]?.positions;assert.ok(x,part);
 const positions=[];for(let i=0;i<x.length;i+=3)positions.push(...r(x.slice(i,i+3),quat).map((a,j)=>a+center[j]));
 parts.push({id,part,center,quat,positions,side:1});
}
const beam=qm(q(0,90),q(1,90));
for(const s of [-1,1]){
 add('motor-case-coaxial-truss-'+s,'32525',[120,-16,16*s],beam);
 for(const x of [136,152])add('coax-native-case-insert-'+s+'-'+x,'2780',[x,-16,12*s],q(1,90));
 add('coaxial-truss-back-link-'+s,'43857',[76,-16,40*s],beam);
 add('coaxial-truss-drop-insert-'+s,'2780',[72,-16,36*s],q(1,90));
 add('cross-shaft-structural-tie-'+s,'3706',[80,-16,28*s],q(1,90));
 for(const z of [24,32])add('cross-shaft-spacer-'+s+'-'+z,'18654',[80,-16,s*z],q(0,90));
 for(const z of [10,46])add('cross-shaft-tie-stop-'+s+'-'+z,'32123a',[80,-16,s*z],q(0,0));
}
// Two real circular-bearing planes on the same translating carriage load path.
for(const x of [80,104]){
 add('coax-shaft-bearing-crossrail-'+x,'32525',[x,0,0],q(2,-90));
 for(const s of [-1,1]){
  add('coax-shaft-upright-'+x+'-'+s,'32523',[x+8,-8,24*s],q(0,90));
  add('coax-shaft-upright-pin-'+x+'-'+s,'2780',[x+8,-16,20*s],q(1,90));
  add('coax-shaft-crossrail-eye-'+x+'-'+s,'15100',[x+8,0,32*s],qm(q(0,90*s),q(2,-90)));
  add('coax-shaft-crossrail-pin-'+x+'-'+s,'2780',[x+4,0,32*s],q(0,0));
 }
}
// Keyed 32140 and cup pin placements reuse the validated exterior coupling coupon.
parts.push(...chosen.parts.filter(x=>x.part!=='3708'));
add('positive-1to1-drive-axle','3708',[84,0,0],q(0,0));
for(const x of [74,110])add('axial-shaft-retainer-'+x,'32123a',[x,0,0],q(1,90));
console.log(JSON.stringify({electrical:false,scope:'Coaxial 1:1 candidate, no gear. Empty motion inspection only, no powered or loaded release.',
   motor_hub_axis_x:[124,132],shaft_x_mm:[36,132],rotation_axis:[1,0,0],gear_ratio:1,parts}));
