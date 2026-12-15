'use strict';
const fs=require('fs'),vm=require('vm'),p=require('path'),cp=require('node:child_process'),assert=require('assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
function src(n){return JSON.parse(cp.execFileSync(process.execPath,[p.join(__dirname,n),root],{maxBuffer:100*1024*1024})).parts;}
const ctx={window:{}};
vm.runInNewContext(fs.readFileSync(p.join(root,'mechanical/experiments/three-way/viewer/meshes.js'),'utf8'),ctx);
const M=ctx.window.QUADCUBER_MESHES, parts=[];
const q=(axis,d)=>[0,1,2].map(i=>i===axis?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qM=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const c=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
function r(v,[x,y,z,w]){const a=[x,y,z],t=c(a,v).map(x=>2*x),u=c(a,t);return v.map((x,i)=>x+w*t[i]+u[i]);}
function make(id,part,xyz,quat,side){
 const g=M[part]?.positions;assert.ok(g,part);const pos=[];
 for(let i=0;i<g.length;i+=3)pos.push(...r(g.slice(i,i+3),quat).map((a,b)=>a+xyz[b]));
 return {id,part:part+'.dat',center:xyz,quat,positions:pos,side,group:'sliding'};
}
const old=src('five-x-module-v2.cjs').concat(src('five-x-cup-link.cjs'),src('five-x-direct-v3.cjs').map(p=>({...p,side:1,group:'sliding'})));
const changed=[];
function move(p,dx){
 return {...p,center:p.center.map((n,i)=>i===0?n+dx:n),positions:p.positions.map((n,i)=>i%3===0?n+dx:n)};
}
for(const b of old){
 const id=b.id,side=b.side;
 if(id.includes('-native-cup-link-bridge-')||id.includes('-axial-end-stop')||id.includes('-shell-rim0-v')||id.includes('-shelf-shoe')&&!id.includes('-pin')){
  changed.push({id,change:'removed for native substitution'});continue;
 }
 let a=b;
 if(id.includes('-native-cup-link-core-axle-'))a=make(id,'4519',b.center,b.quat,side);
 else if(id.includes('-native-cup-link-shell-stop-14-'))a=move(b,side*28);
 else if(id.includes('-native-cup-link-shell-stop-62-'))a=move(b,side*-12);
 else if(id.includes('-shelf-inner-bush'))a=move(b,side*32);
 else if(id.includes('-shelf-angle')||id.includes('-shelf-outer-brace')||id.includes('-shelf-under-brace')||id.includes('-shelf-bridge-pin')||
         id.includes('-shelf-shoe-pin')||id.includes('-shelf-outer-bush'))a=move(b,side*4);
 else if(/-shelf-ax-?1$/.test(id))a=make(id,'3707',move(b,side*7).center,b.quat,side);
 if(a!==b)changed.push({id,change:'repositioned',part:a.part});
 parts.push(a);
}
for(const side of [-1,1]){
 const mir=side===1?q(0,0):q(1,180),pre=side===1?'x-p':'x-n';
 const add=(n,pp,xyz,qq)=>{const id=pre+'-v5-'+n;parts.push(make(id,pp,r(xyz,mir),qM(mir,qq),side));changed.push({id,change:'new',part:pp+'.dat'});};
 for(const z of [-1,1]){
  add('thin-captured-x-stop-'+z,'11478',[34,0,24*z],qM(q(1,90),q(0,90)));
  for(const y of [-16,16])add('short-true-axle-bridge-'+z+'-'+y,'41677',[54,y,32*z],qM(q(0,z===1?0:180),q(2,-90)));
  add('perimeter-height-stack-'+z,'3713',[20,32,32*z],q(1,90));
  add('longer-5l-gravity-shoe-'+z,'32316',[32,-32,8*z],q(1,90));
 }
}
console.log(JSON.stringify({claims_scope:'stock collision-probe, not power, not loaded, not released',changed,parts,stand_mm:0,commits:0}));
