'use strict';
// Exports stock source triangle vertices in millimeters, right-handed Y up.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto'),a=require('node:assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const f=rel=>path.join(root,rel);
const dir='mechanical/experiments/three-way';
const M=f(dir+'/viewer/meshes.js'),source=fs.readFileSync(M);
const ctx={window:{},QUADCUBER_3D:{register:m=>ctx.scene=m}};
vm.runInNewContext(source.toString(),ctx);
vm.runInNewContext(fs.readFileSync(f(dir+'/in-hand/model.js'),'utf8'),ctx);
const nodes=new Map(ctx.scene.nodes.map(n=>[n.id,n])),mesh=ctx.window.QUADCUBER_MESHES;
const e=[0,0,0,1],zero=[0,0,0];
const plus=(a,b)=>a.map((v,i)=>v+b[i]),scale=(a,s)=>a.map(v=>v*s),cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const rot=(p,[x,y,z,w])=>{const t=scale(cross([x,y,z],p),2);return plus(p,plus(scale(t,w),cross([x,y,z],t)));};
const q=(i,d)=>[0,1,2].map(j=>j===i?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const joints=new Map(ctx.scene.joints.map(j=>[j.nodeId,j]));
const pose={'center-palm-slide':0,'lower-slide':-64,'upper-slide':64,'x-p-slide':0,'x-n-slide':0,
            'z-p-slide':48,'z-n-slide':48};
function transform(n,P){
 const b=n.parent?transform(nodes.get(n.parent),P):{t:zero,q:e},joint=joints.get(n.id);
 let p=n.position,r=n.quaternion,v=joint?(P[joint.id]??0):0;
 if(joint?.type==='prismatic')p=plus(p,rot(scale(joint.axis,v),r));
 if(joint?.type==='revolute')r=qm(r,[...scale(joint.axis,Math.sin(v*Math.PI/360)),Math.cos(v*Math.PI/360)]);
 return {t:plus(b.t,rot(p,b.q)),q:qm(b.q,r)};
}
function custom(n,pid,tr,qv){
 const id=pid.replace(/\.dat$/,''),g=mesh[id]?.positions;
 a.ok(g,'missing ground-truth mesh '+id);
 const positions=[];
 for(let i=0;i<g.length;i+=3)positions.push(...plus(tr,rot(g.slice(i,i+3),qv)));
 return {id:n,part:pid,center:tr,quat:qv,positions};
}
function part(n,P,pid){
 const tf=transform(n,P);
 return custom(n.id,pid??n.partId,tf.t,tf.q);
}
const T={'upper-slide':0};
const fits=[
 ...['layer-turntable-ring','layer-ring-base','layer-pinion'].map(id=>part(nodes.get(id),T)),
 {...part(nodes.get('layer-pinion'),T,'32269.dat'),id:'replacement-pinion'}
];
const base=ctx.scene.nodes.filter(n=>n.partId).map(n=>{
 if(/^x-[pn]-turntable-(?:ring|base)$/.test(n.id)){
  const tf=transform(n,pose);
  return custom(n.id,n.partId,plus(tf.t,[tf.t[0]>0?8:-8,0,0]),qm(q(2,180),tf.q));
 }
 if(n.id==='x-p-pinion'){
  const tf=transform(n,pose);
  return custom(n.id,'32269.dat',plus(tf.t,[8,0,0]),qm(q(0,9),tf.q));
 }
 return part(n,pose);
});
const shoes=[-1,1].map(sign=>custom('ground-shoe-'+sign,'32524.dat',[20*sign,-32,0],e));
const ears=[];
for(const sign of [-1,1]){
 const x=56*sign;
 for(const [id,z] of [['fixed-front',48],['carriage',56],['fixed-rear',64]])ears.push(custom('lock-'+sign+'-'+id,'32316.dat',[x,80,z],q(0,90)));
 ears.push(custom('lock-'+sign+'-pin','32073.dat',[x,80,56],q(1,-90)));
 for(const z of [42,70]) ears.push(custom('lock-'+sign+'-cap-'+z,'32123a.dat',[x,80,z],e));
}
const shelves=[],removed=[];
for(const sign of [-1,1]){
 const pre=sign>0?'x-p':'x-n';
 removed.push(pre+'-shell-rim1-h-1');
 for(const zz of [-1,1]){
  shelves.push(custom(pre+'-shelf-ax'+zz,'3706.dat',[28*sign,-24,32*zz],e));
  shelves.push(custom(pre+'-shelf-inner-bush'+zz,'32123a.dat',[10*sign,-24,32*zz],q(1,90)));
  shelves.push(custom(pre+'-shelf-outer-bush'+zz,'32123a.dat',[50*sign,-24,32*zz],q(1,90)));
  shelves.push(custom(pre+'-shelf-angle'+zz,'6536.dat',[44*sign,-24,32*zz],q(0,90*zz)));
  shelves.push(custom(pre+'-shelf-outer-brace'+zz,'43857.dat',[44*sign,-32,20*zz],e));
  shelves.push(custom(pre+'-shelf-under-brace'+zz,'43857.dat',[44*sign,-40,12*zz],e));
  shelves.push(custom(pre+'-shelf-angle-pin'+zz,'2780.dat',[44*sign,-28,24*zz],q(2,90)));
  shelves.push(custom(pre+'-shelf-bridge-pin'+zz,'2780.dat',[44*sign,-36,16*zz],q(2,90)));
  shelves.push(custom(pre+'-shelf-shoe'+zz,'32523.dat',[36*sign,-32,8*zz],q(1,90)));
  shelves.push(custom(pre+'-shelf-shoe-pin'+zz,'2780.dat',[44*sign,-36,8*zz],q(2,90)));
 }
}
const carry=[];
for(const sign of [-1,1]){
 const pre=sign>0?'x-p':'x-n';
 const mir=sign>0?e:q(1,180);
 const add=(name,p,xyz,h,g)=>carry.push({...custom(pre+'-'+name,p,rot(xyz,mir),qm(mir,h)),group:g});
 const br=qm(q(2,90),[.5,.5,.5,.5]);
 for(const zz of [-1,1])add('bearing-bearer'+zz,'32525.dat',[72,0,8*zz],br,'moving');
 for(const y of [-16,16])add('bearing-one-through-'+y,'6558.dat',[72,y,0],q(1,90),'moving');
 for(const yy of [-1,1]){
  add('couple-torque-link'+yy,'43857.dat',[52,24*yy,0],q(1,90),'rotating-coupler');
  for(const x of [48,56])add('couple-torque-pin'+yy+'-'+x,'2780.dat',[x,20*yy,0],q(2,90),'rotating-coupler');
 }
 for(const z of [0,16])add('fixed-lock-cheek'+z,'32316.dat',[72,-56,z],q(0,90),'fixed');
 add('capture-lock-pin','32073.dat',[72,-40,8],q(1,-90),'removable');
 for(const z of [-6,22])add('capture-lock-retainer'+z,'32123a.dat',[72,-40,z],e,'removable');
}
console.log(JSON.stringify({mesh_sha256:crypto.createHash('sha256').update(source).digest('hex'),axis:'RH_Y_UP mm',
 gear:fits, inherited_capture:base, proposed_shoes:shoes, proposed_ears:ears,shelves,removed,carry}));

