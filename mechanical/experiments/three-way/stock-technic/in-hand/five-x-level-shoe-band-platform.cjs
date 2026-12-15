'use strict';
// One independent stock parallelogram refusal-first coupon. Main palm and stand not changed.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const root=process.argv[2]??path.resolve(__dirname,'../../../../..');
const dy=Number(process.argv[3]??0);assert(Math.abs(dy)<=.82);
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
// Both platform standards have a square X bore at the top C. This clocks
// the platform and its central 6536 sole yoke to the same moving shaft;
// neither upper Y=-24 crossbar nor outsole clearance proxy is needed.
const shift=process.env.QC_LEVEL_RODS_OUTBOARD?8:0;
const uprightQ=[-.5,-.5,-.5,.5];
const outX=72+shift;
push('fixed-3L-reference','32523',[48,-48,16],q(0,90));
for(const x of [40,outX])
 push('moving-keyed-upright-'+x,'32140',[x,-40,0],uprightQ,'lifted');
for(const y of [-40,-48]){
   const lower=y===-48;
   const X=(lower?64:56)+shift;
   push('rod-3L-'+y,'32523',[X,y,8],q(0,0),'bar',[0,y,16]);
   if(X===56)push('fixed-eye-pin-'+y,'2780',[52,y,16]);
   if(X===64){
      push('fixed-eye-pin-'+y,'6558',[56,y,16]);
      push('fixed-rod-spacer-'+y+'-56','3713',[56,y,16],q(1,90));
   }
   if(X===72){
      push('fixed-eye-pin-'+y,'32073',[60,y,16]);
      for(const r of [56,64])push('fixed-rod-spacer-'+y+'-'+r,'3713',[r,y,16],q(1,90));
      for(const r of [42,78])push('fixed-rod-keeper-'+y+'-'+r,'32123a',[r,y,16],q(1,90));
   }
   push('moving-crossshaft-'+y,y===-40?'3708':'3707',[52+shift/2,y,0],q(0,0),'lifted');
   const roddes=lower?[48,56,64]:[56,64];
   for(const r of roddes.filter(r=>r!==48||lower).filter(r=>r!==X).filter(r=>r<outX))
     push('moving-spacer-'+y+'-'+r,'3713',[r,y,0],q(1,90),'lifted');
   for(const r of [y===-40?26:34,y===-40?102:outX+6])push('moving-collar-'+y+'-'+r,'32123a',[r,y,0],q(1,90),'lifted');
}
push('moving-stock-belt-spacer','32123a',[86,-40,0],q(1,90),'lifted');
push('moving-stock-belt-spacer-forward','32123a',[90,-40,0],q(1,90),'lifted');
push('moving-stock-groove-wheel','42610',[96,-40,0],q(1,90),'lifted');
push('moving-shared-double-pad-key','6536',[32,-40,0],q(0,180),'lifted');
push('moving-one-stock-three-eye-pin','6558',[32,-32,0],q(1,90),'lifted');
for(const z of [-1,1])push('real-flat-shoe-'+z,'32316',[32,-32,8*z],q(1,90),'lifted');
console.log(JSON.stringify({parts:list,theta_deg:angle,dy_mm:dy,dz_mm:dz,bar_pitch_mm:16,vertical_pin_pitch_mm:8,
 reference_mount_present_in_single_palm:false,standMotionMm:0,commits:0,benchRelease:false}));
