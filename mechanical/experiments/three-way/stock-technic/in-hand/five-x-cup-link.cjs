'use strict';
// Original stock bridges for the inherited cup-core vs sleeve disconnect.
const fs=require('fs'),vm=require('vm'),p=require('path'),assert=require('assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const g={window:{}};vm.runInNewContext(fs.readFileSync(p.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),g);
const M=g.window.QUADCUBER_MESHES,parts=[];
const Q=[0,0,0,1],mirror=[0,1,0,0],axisBush=[0,Math.SQRT1_2,0,Math.SQRT1_2],axisBeam=[0,0,-Math.SQRT1_2,Math.SQRT1_2];
const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d],qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
function r(v,[x,y,z,w]){const a=[x,y,z],t=cross(a,v).map(x=>2*x),u=cross(a,t);return v.map((x,i)=>x+w*t[i]+u[i]);}
for(const side of [-1,1]){
 const base=side===1?Q:mirror,sideName=side===1?'x-p':'x-n';
 function add(n,part,c,rot){
  const q=qm(base,rot),center=r(c,base),b=M[part]?.positions;assert.ok(b,part);
  const positions=[];
  for(let i=0;i<b.length;i+=3)positions.push(...r(b.slice(i,i+3),q).map((x,j)=>x+center[j]));
  parts.push({id:sideName+'-native-cup-link-'+n,part:part+'.dat',center,quat:q,positions,side,group:'sliding'});
 }
 for(const y of [-16,16])for(const sign of [-1,1]){
  const suffix=y+'-'+sign;
  add('bridge-'+suffix,'43857',[56,y,28*sign],axisBeam);
  // Axial-end-stop at x32, 64179 cup-core at x48 and bridge x56 share the bore.
  add('core-axle-'+suffix,'3705',[44,y,24*sign],Q);
  for(const x of [38,42])add('core-stop-'+x+'-'+suffix,'32123a',[x,y,24*sign],axisBush);
  // The two inherited sleeve side rails and the outboard bridge share the exterior bore.
  add('shell-axle-'+suffix,'3707',[34,y,32*sign],Q);
  for(const x of [14,62])add('shell-stop-'+x+'-'+suffix,'32123a',[x,y,32*sign],axisBush);
 }
}
console.log(JSON.stringify({purpose:'Connect the inherited cup-core, axial stop, two side rails, and existing stock shoes through physical fastener paths.',parts}));
