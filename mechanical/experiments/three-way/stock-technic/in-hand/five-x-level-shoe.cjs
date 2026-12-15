'use strict';
// One independent stock parallelogram refusal-first coupon. Main palm and stand not changed.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const root=process.argv[2]??path.resolve(__dirname,'../../../../..');
const dy=Number(process.argv[3]??0);assert(Math.abs(dy)<=.25);
const ctx={window:{}};
vm.runInNewContext(fs.readFileSync(path.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),ctx);
const M=ctx.window.QUADCUBER_MESHES;
const q=(i,d)=>[0,1,2].map(j=>j===i?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const cv=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
function rr(v,[x,y,z,w]){const A=[x,y,z],t=cv(A,v).map(a=>a*2),u=cv(A,t);return v.map((n,j)=>n+w*t[j]+u[j]);}
const angle=Math.asin(dy/16)*180/Math.PI,dz=16*(1-Math.cos(angle*Math.PI/180));
const move=[0,dy,dz],list=[];
function push(id,p,xyz,Q=q(0,0),type='fixed',pivot=null){
   const pm=M[p]?.positions;assert(pm,p);
   let center=xyz.slice(),quat=Q.slice();
   if(type==='lifted')center=center.map((x,i)=>x+move[i]);
   if(type==='bar'){
      const r=q(0,angle);
      center=rr(center.map((x,i)=>x-pivot[i]),r).map((x,i)=>x+pivot[i]);
      quat=qm(r,quat);
   }
   const positions=[];
   for(let k=0;k<pm.length;k+=3)positions.push(...rr(pm.slice(k,k+3),quat).map((v,i)=>v+center[i]));
   list.push({id,part:p+'.dat',center,quat,side:1,group:type,positions});
}
// Stock round holes at +Z/0 separated16 and fixed uprights separated8 vertically.
push('fixed-3L-reference','32523',[48,-48,16],q(0,90));
push('moving-5L-upright','32316',[48,-40,0],q(0,90),'lifted');
for(const y of [-40,-48]){
   const lower=y===-48;
   push('rod-3L-'+y,'32523',[lower?64:56,y,8],q(0,0),'bar',[0,y,16]);
   push('fixed-eye-pin-'+y,lower?'6558':'2780',[lower?56:52,y,16]);
   push('moving-eye-pin-'+y,lower?'6558':'2780',[lower?56:52,y,0],q(0,0),'lifted');
   if(lower){
      push('fixed-lower-rod-spacer','3713',[56,y,16],q(1,90));
      push('moving-lower-rod-spacer','3713',[56,y,0],q(1,90),'lifted');
   }
}
for(const y of [-24,-32]){
   push('crossbar-5L-'+y,'32316',[64,y,0],q(0,0),'lifted');
   push('centre-crossbar-axle-'+y,'3705',[56,y,0],q(0,0),'lifted');
   for(const x of [42,70])push('centre-crossbar-collar-'+x+'-'+y,'32123a',[x,y,0],q(1,90),'lifted');
}
for(const z of [-1,1]){
   // Two outboard links close the moving carrier rectangle so the upper bar
   // cannot pivot independently about its single common central attachment.
   push('vertical-carrier-tie-'+z,'43857',[72,-28,8*z],[-.5,-.5,-.5,.5],'lifted');
   for(const y of [-24,-32])push('carrier-tie-pin-'+y+'-'+z,'2780',[68,y,8*z],q(0,0),'lifted');
   push('shoe-coupling-'+z,'6536',[48,-24,16*z],q(0,0),'lifted');
   push('shaft-to-carrier-'+z,'3705',[56,-24,16*z],q(0,0),'lifted');
   for(const x of [42,70])push('carrier-shaft-collar-'+x+'-'+z,'32123a',[x,-24,16*z],q(1,90),'lifted');
   push('shoe-anchor-pin-'+z,'2780',[48,-32,12*z],q(1,-90*z),'lifted');
   push('real-flat-shoe-'+z,'32316',[32,-32,8*z],q(1,90),'lifted');
}
console.log(JSON.stringify({parts:list,theta_deg:angle,dy_mm:dy,dz_mm:dz,bar_pitch_mm:16,vertical_pin_pitch_mm:8,
 reference_mount_present_in_single_palm:false,standMotionMm:0,commits:0,benchRelease:false}));
