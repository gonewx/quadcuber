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
 return {id:n,part:pid,center:tr,positions};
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

const guides=[
 custom('lower-bearing', '32316.dat',[0,32,-56],e),
 custom('upper-bearing', '32316.dat',[0,64,-56],e),
 custom('drive-axle','3707.dat',[0,48,-40],q(2,90)),
 ...[26,40,56,70].map(y=>custom('shaft-stop-'+y,'32123a.dat',[0,y,-40],q(0,90)))
];
const station=ctx.scene.nodes.filter(n=>n.partId&&n.id.startsWith('layer-')&&
 !['layer-turntable-ring','layer-ring-base','layer-pinion'].includes(n.id)).map(n=>part(n,T));
console.log(JSON.stringify({mesh_sha256:crypto.createHash('sha256').update(source).digest('hex'),
 gear:fits, guides, station}));
