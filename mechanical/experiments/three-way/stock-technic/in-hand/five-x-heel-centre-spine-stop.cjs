'use strict';
// A2 with four genuine hinged shoe groups; the tag marks moving members, not permission.
const fs=require('node:fs'), vm=require('node:vm'), path=require('node:path'), cp=require('node:child_process'), a=require('node:assert/strict');
const root=process.argv[2]??path.resolve(__dirname,'../../../../..');
const base=JSON.parse(cp.execFileSync(process.execPath,[path.join(__dirname,'five-x-tolerant-a.cjs'),root],{maxBuffer:100*1024*1024}));
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(path.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),ctx);
const meshes=ctx.window.QUADCUBER_MESHES;
const q=(i,d)=>[0,1,2].map(j=>j===i?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const cv=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
function rr(v,[x,y,z,w]){const A=[x,y,z],t=cv(A,v).map(a=>a*2),u=cv(A,t);return v.map((n,j)=>n+w*t[j]+u[j]);}
const parts=[],removed=[];
for(const x of base.parts){
 if(/^x-[pn]-couple-torque-pin-1-(48|56)$/.test(x.id)){removed.push(x.id);continue;}
 if(/-shelf-(?:under-brace|bridge-pin|shoe-pin|angle-pin)-?1$|-v5-longer-5l-gravity-shoe--?1$/.test(x.id)){removed.push(x.id);continue;}
 parts.push({...x,added:false});
}
for(const side of [-1,1]){
 const m=q(1,side===1?0:180), arm='x-'+(side===1?'p':'n');
 for(const z of [-1,1]){
  const pivot=rr([0,-40,16*z],m),n=arm+'-heel-'+z;
  function add(label,p,origin,Q=q(0,0),turn=false){
   a(meshes[p]?.positions,p);
   const world=rr(origin,m),quat=qm(m,Q),v=meshes[p].positions,positions=[];
   for(let i=0;i<v.length;i+=3)positions.push(...rr(v.slice(i,i+3),quat).map((x,j)=>x+world[j]));
   parts.push({id:n+'-'+label,part:p+'.dat',center:world,quat,side,group:'sliding',added:true,localZ:z,pivot,turnBy:turn?n:null,positions});
  }
  // Lower spine leaves the turning links above it; the elbow and original upper
  // A2 fork share X=48 / z=24. Preserve the original outer brace and top pin.
  const angleQ=z===1?q(1,-90):qm(q(0,180),q(1,-90));
  add('main-spine','32140',[24,-48,16*z],angleQ);
  // Independent #16 and #24 Y-axis holes in the same native 43857 shell fork,
  // and the same lower 32140. They prevent yaw without relying on friction in one bore.
  add('spine-outside-molded-stop','87083',[48,-36.8,24*z],q(2,-90));
  add('spine-inside-axle','3705',[48,-40,16*z],q(2,90));
  for(const y of [-54,-26])add('spine-inside-keeper-'+y,'32123a',[48,y,16*z],q(0,90));
  add('spine-tube-24','32123a',[48,-42,24*z],q(0,90));
  // Opposite-facing keyed half liftarms share both true vertical square
  // members and create a lower angular stop without drawing a pin through the roller.
  const towardIn=z===1?q(0,0):q(0,180),towardOut=z===1?q(0,180):q(0,0);
  add('lower-positive-shoe-stop','41677',[48,-42,16*z],towardIn);
  add('lower-stop-anti-rotation','41677',[48,-38,16*z],towardOut);
  for(const x of [32,40]){
   const stem=q(2,-90); // local +X -> down, local Y -> +X to bear the shaft.
   add('fixed-round-eye-'+x,'15100',[x,-40,16*z],stem);
  }
  // 4L native molded stop faces outside the second eye. A keyed inner link
  // abuts the first eye for the opposite axial direction. This axis ends
  // before X=45.6, unlike the rejected 6L intersecting perpendicular Y shaft.
  add('short-keyed-shoe-axis','87083',[28.4,-40,16*z],q(0,0),true);
  for(const x of [16,24]){
   add('keyed-heel-link-'+x,'6536',[x,-40,16*z],q(0,180),true);
   add('shoe-anchor-pin-'+x,'2780',[x,-32,12*z],q(1,-90*z),true);
  }
  add('native-5l-shoe','32316',[32,-32,8*z],q(1,90),true);
 }
 // This single stock crosspiece, rather than the rejected stop roller, is
 // itself the shallow lower stop for BOTH mirrored shoes on this X cup.
 function shared(label,p,origin,Q=q(0,0)){
   a(meshes[p]?.positions,p);
   const world=rr(origin,m),quat=qm(m,Q),v=meshes[p].positions,positions=[];
   for(let i=0;i<v.length;i+=3)positions.push(...rr(v.slice(i,i+3),quat).map((x,j)=>x+world[j]));
   parts.push({id:arm+'-shared-'+label,part:p+'.dat',center:world,quat,side,group:'sliding',added:true,positions});
 }
 shared('shallow-square-capture-spine','32523',[48,-32,0],[.5,.5,.5,.5]);
 // Two native 3L friction pins replace the previous 2L pins, each traversing
 // the existing cup/coupling beam and the added stop beam in ONE native hole.
 for(const x of [48,56])shared('shallow-square-stack-pin-'+x,'6558',[x,-24,0],q(2,90));

}
console.log(JSON.stringify({parts,removed,standMotionMm:0,commits:0,scope:'actual stock trial, NO POWER, positive and negative contacts pending strict audit'}));
