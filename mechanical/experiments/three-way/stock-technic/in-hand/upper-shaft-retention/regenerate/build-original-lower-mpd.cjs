'use strict';
// Exports stock source triangle vertices in millimeters, right-handed Y up.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto'),a=require('node:assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const f=rel=>path.join(root,rel);
const dir='mechanical/experiments/three-way';
const ctx={QUADCUBER_3D:{register:m=>ctx.scene=m}};
const rawModel=fs.readFileSync(f(dir+'/in-hand/model.js'),'utf8');
a.equal(crypto.createHash('sha256').update(rawModel).digest('hex'),'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86');
vm.runInNewContext(rawModel,ctx);
const nodes=new Map(ctx.scene.nodes.map(n=>[n.id,n]));
const e=[0,0,0,1],zero=[0,0,0];
const plus=(a,b)=>a.map((v,i)=>v+b[i]),scale=(a,s)=>a.map(v=>v*s),cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const rot=(p,[x,y,z,w])=>{const t=scale(cross([x,y,z],p),2);return plus(p,plus(scale(t,w),cross([x,y,z],t)));};
const q=(i,d)=>[0,1,2].map(j=>j===i?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const joints=new Map(ctx.scene.joints.map(j=>[j.nodeId,j]));
const pose={'center-palm-slide':0,'lower-slide':0,'upper-slide':0,'layer-roll':0,'x-p-slide':48,'x-n-slide':48,'z-p-slide':48,'z-n-slide':48};
function transform(n,P){
 const b=n.parent?transform(nodes.get(n.parent),P):{t:zero,q:e},joint=joints.get(n.id);
 let p=n.position,r=n.quaternion,v=joint?(P[joint.id]??0):0;
 if(joint?.type==='prismatic')p=plus(p,rot(scale(joint.axis,v),r));
 if(joint?.type==='revolute')r=qm(r,[...scale(joint.axis,Math.sin(v*Math.PI/360)),Math.cos(v*Math.PI/360)]);
 return {t:plus(b.t,rot(p,b.q)),q:qm(b.q,r)};
}
function scope(n){
 const ancestors=[];let x=n;
 while(x){ancestors.push(x.id);x=nodes.get(x.parent);}
 if(ancestors.includes('upper-dial'))return 'U_dial';
 if(ancestors.includes('upper'))return 'U_station';
 if(ancestors.includes('lower'))return 'lower_candidate_slider_not_reaction_mount';
 if(ancestors.includes('center-palm'))return 'original_center_unchanged';
 if(ancestors.some(a=>/^[xz]-[pn]-slide$/.test(a)))return 'other_cup_at_48_withdrawn';
 return 'original_palm_static';
}
function mpd(){
 const T=ctx.scene.nodes.filter(n=>n.partId);
 const frameCases=[['A_ZERO.ldr',0,-900],['B_NEG_075_STOP.ldr',-.75,0],['C_POS_075_STOP.ldr',.75,900]];
 const out=['0 FILE lower-reaction-contacts.mpd','0 Lower reaction coupon: static CAD poses, no loads, no safe movement implied.',
    '0 Authored against original 198-part native model; old center four caps unchanged.',
    '0 Rigid collision sample witnesses: -0.75 and +0.75 degrees, not operating setpoints.'];
 const rootNames=new Set();
 const fvec=[1,-1,-1];const rnd=x=>Math.round(x*1e7)/1e7;
 const Mx=[[0,0,1],[1,0,0],[0,1,0]],Mz=[[0,0,-1],[0,1,0],[1,0,0]];
 const l=(color,part,tr,mt)=>{
  rootNames.add(part.toLowerCase());
  return '1 '+color+' '+tr.map((v,i)=>rnd(v*2.5*fvec[i])).join(' ')+' '+
   mt.flatMap((row,i)=>row.map((val,j)=>rnd(val*fvec[i]*fvec[j]))).join(' ')+' '+part;
 };
 const matOf=qv=>[0,1,2].map(i=>[0,1,2].map(j=>rot([0,1,2].map(a=>Number(a===j)),qv)[i]));
 for(const [key,deg,offset] of frameCases)out.push('1 16 '+offset+' 0 0 1 0 0 0 1 0 0 0 1 '+key);
 for(const [key,deg] of frameCases){
  out.push('0 FILE '+key,'0 Individual static frame; signed lower cage yaw '+deg+' degrees.','0 BFC CERTIFY CCW');
  for(const n of T){
   let {t,q:qn}=transform(n,pose);
   if(scope(n)==='lower_candidate_slider_not_reaction_mount'){const qq=q(1,deg);t=rot(t,qq);qn=qm(qq,qn);}
   out.push('0 QC '+n.id,l(n.color??71,n.partId,t,matOf(qn)));
  }
  for(const sg of [-1,1]){
   out.push(l(4,'32523.dat',[40,-20,40*sg],Mx));
   for(const x of [40,48])out.push(l(0,'2780.dat',[x,-20,44*sg],Mz));
  }
 }
 const lib=new Map();
 function ingest(f0){
  for(const k of fs.readFileSync(f0,'utf8').replace(/\r/g,'').split(/^0 FILE /m).slice(2)){
   const i=k.indexOf('\n'),name=k.slice(0,i).trim().toLowerCase().replaceAll('\\','/');
   if(!lib.has(name))lib.set(name,k.slice(i+1).replace(/^0 NOFILE.*$/gm,''));
  }
 }
 const models=f('generated/mechanical/models');
 for(const n of fs.readdirSync(models).filter(q=>q.endsWith('.mpd')).sort())ingest(path.join(models,n));
 for(const d of ['four-arm','in-hand','turntable']){
  const t=f(dir+'/'+d);
  if(fs.existsSync(t))for(const n of fs.readdirSync(t).filter(q=>q.endsWith('.mpd')).sort())ingest(path.join(t,n));
 }
 const rootMpds=['turntable/correction/turntable-stock-integrated-study.mpd','in-hand/five-x-direct-v4.mpd','in-hand/five-x-heel-short-inspection.mpd','in-hand/five-x-level-shoe-stock-band-x96-inspection.mpd'];
 for(const z of rootMpds)ingest(f(dir+'/stock-technic/'+z));
 const seen=new Set();
 function visit(n){
  if(seen.has(n))return;seen.add(n);a.ok(lib.has(n),'missing offline stock source '+n);
  for(const s of lib.get(n).split('\n')){
   const m=s.match(/^1\s+(?:\S+\s+){13}(.+?)\s*$/);
   if(m)visit(m[1].toLowerCase().replaceAll('\\','/'));
  }
 }
 for(const n of [...rootNames].sort())visit(n);
 for(const n of [...seen].sort())out.push('0 FILE '+n,lib.get(n).trimEnd());
 out.push('0 NOFILE');return out.join('\n')+'\n';
}
process.stdout.write(mpd());
