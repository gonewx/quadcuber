'use strict';
// Fit probe of the no-power level coupon into the closed native A2 palm.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),cp=require('node:child_process'),a=require('node:assert/strict');
const root=process.argv[2]??path.resolve(__dirname,'../../../../..');
const base=process.argv[3]?JSON.parse(fs.readFileSync(process.argv[3],'utf8')):
 JSON.parse(cp.execFileSync(process.execPath,[path.join(__dirname,'five-x-tolerant-a.cjs'),root],{maxBuffer:100*1024*1024}));
a(process.argv[4],'Use an independently generated level-shoe coupon JSON input');
const sample=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(path.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),ctx);
const M=ctx.window.QUADCUBER_MESHES;
const q=(i,d)=>[0,1,2].map(j=>j===i?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const cv=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
function rr(v,[x,y,z,w]){const A=[x,y,z],t=cv(A,v).map(a=>a*2),u=cv(A,t);return v.map((n,j)=>n+w*t[j]+u[j]);}
const removed=[],P=[];
for(const p of base.parts){
 if(/^x-[pn]-couple-torque-pin-1-(48|56)$/.test(p.id)){removed.push(p.id);continue;}
 if(/shelf-(?:under-brace|bridge-pin|shoe-pin)-?1$|-v5-longer-5l-gravity-shoe--?1$/.test(p.id)||
    /^(?:x-p-shelf-(?:outer-brace|inner-bush|outer-bush)1|x-n-shelf-(?:outer-brace|inner-bush|outer-bush)-1|x-p-shell-corner-1-1b|x-n-shell-corner-1-1b)$/.test(p.id)){
  removed.push(p.id);continue;
 }
 P.push({...p,added:false});
}
for(const side of [-1,1]){
 const mir=q(1,side===1?0:180),prefix='x-'+(side===1?'p':'n')+'-level-';
 for(const p of sample.parts){
  if(['fixed-3L-reference','fixed-eye-pin--40','fixed-rod-spacer--40-56'].includes(p.id))continue;
  const positions=[];for(let k=0;k<p.positions.length;k+=3)positions.push(...rr(p.positions.slice(k,k+3),mir));
  P.push({...p,id:prefix+p.id,part:p.part,group:'sliding',side,positions,center:rr(p.center,mir),quat:qm(mir,p.quat),
          couponPart:p.id,couponGroup:p.group,added:true});
 }
 function add(id,k,C,Q=q(0,0)){
  a(M[k]?.positions,k);const m=M[k].positions,position=rr(C,mir),quat=qm(mir,Q),world=[];
  for(let i=0;i<m.length;i+=3)world.push(...rr(m.slice(i,i+3),quat).map((z,j)=>z+position[j]));
  P.push({id:prefix+id,part:k+'.dat',center:position,quat,group:'sliding',side,positions:world,added:true,couponGroup:'mount'});
 }
 // Fixed 3707 shelf axis and existing 32073 corner axis pass the same
 // keyed stock two-hole thin part. Their two centres are independent real
 // holes in the old 40490 shell, not friction in one round bore.
 add('shell-positive-shelf-index','41677',[42,-24,32],[-.5,-.5,-.5,.5]);
 add('stock-shelf-second-key','6536',[56,-24,32],q(0,90));
 add('stock-shelf-outer-collar','32123a',[62,-24,32],q(1,90));
 add('shell-drilled-stock-link','32523',[48,-32,24],[.5,.5,.5,.5]);
 add('shell-second-double-level-pin-56','6558',[56,-32,24],q(2,90));
 for(const x of [40,56])add('perpendicular-anchor-key-'+x,'6536',[x,-40,16],q(0,-90));
 add('perpendicular-anchor-pin-40','2780',[40,-36,24],q(2,90));
 add('fix-keyed-32140-tower','32140',[48,-40,16],[-.5,-.5,-.5,.5]);
 add('single-fixed-crossshaft','3708',[52,-40,16]);
 for(const x of [24,32,70,86])add('single-fixed-crossshaft-collar-'+x,'32123a',[x,-40,16],q(1,90));
 // Sub-grid lower limiting surface: y = -40 + 3.6, from native half-beam
 // curvature, not a synthetic shim. Square axle fixes its orientation.
 add('one-stock-lower-compression-stop','41677',[28,-40,16],q(2,-90));
 // This bracket is keyed to the rotating CUP's existing A-axis, not EV3 or ground.
 add('fixed-band-first-half-key','41677',[82,-40,16],q(2,-90));
 add('fixed-band-second-half-key','41677',[86,-40,8],qm(q(0,90),q(2,-90)));
 add('fixed-band-offset-key','32062',[84,-40,8],q(0,0));
 for(const x of [78,90])add('fixed-band-offset-keeper-'+x,'32123a',[x,-40,8],q(1,90));
 add('fixed-band-pulley-axle','4519',[94,-32,8],q(0,0));
 for(const x of [82,90,102])add('fixed-band-pulley-keeper-'+x,'32123a',[x,-32,8],q(1,90));
 add('fixed-stock-groove-wheel','3713',[96,-32,8],q(1,90));
 // Same confirmed existing ring/cup bores; longer pins extend DOWN only.
 // Stationary underside at y=-36 forms an independent positive upper stop.
 add('one-stock-upper-compression-stop','32523',[48,-32,0],[.5,.5,.5,.5]);
 for(const x of [48,56])add('upper-stop-same-hole-longpin-'+x,'6558',[x,-24,0],q(2,90));

}
console.log(JSON.stringify({scope:'ISOLATED INTEGRATION SCREEN, NO LOAD OR COMMANDS',parts:P,removed,dy_mm:sample.dy_mm,
 dz_mm:sample.dz_mm,theta_deg:sample.theta_deg,standMotionMm:0,layerCommits:0}));
