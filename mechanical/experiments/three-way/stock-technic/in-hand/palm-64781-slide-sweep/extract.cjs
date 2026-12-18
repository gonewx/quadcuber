'use strict';
// Transform only the committed palm scene and its exact locally rebuilt native-stock cache.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto'),a=require('node:assert/strict');
const root=process.argv[2],dir='mechanical/experiments/three-way';
const f=n=>path.join(root,dir,n);
const source=fs.readFileSync(f('viewer/meshes.js'),'utf8'),model=fs.readFileSync(f('in-hand/model.js'),'utf8');
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
a.equal(hash(source),'26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063');
a.equal(hash(model),'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86');
const ctx={window:{},QUADCUBER_3D:{register:m=>ctx.scene=m}};
vm.runInNewContext(source,ctx);vm.runInNewContext(model,ctx);
const nodes=new Map(ctx.scene.nodes.map(n=>[n.id,n])),mesh=ctx.window.QUADCUBER_MESHES;
a.equal(Object.keys(mesh).length,54);
const e=[0,0,0,1],zero=[0,0,0];
const plus=(a,b)=>a.map((v,i)=>v+b[i]),scale=(a,s)=>a.map(v=>v*s),cross=([x,y,z],[d,e,f])=>[y*f-z*e,z*d-x*f,x*e-y*d];
const mul=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const rot=(p,[x,y,z,w])=>{const t=scale(cross([x,y,z],p),2);return plus(p,plus(scale(t,w),cross([x,y,z],t)));};
const jointsById=new Map(ctx.scene.joints.map(j=>[j.nodeId,j]));
const sample=Number(process.argv[3]);
a.ok([0,12,24,36,48].includes(sample));
const pose={'center-palm-slide':0,'lower-slide':0,'upper-slide':0,'layer-roll':0,'x-p-slide':sample,'x-n-slide':sample,'z-p-slide':sample,'z-n-slide':sample};
const T=new Map();
function transform(n){
 if(T.has(n.id))return T.get(n.id);
 const b=n.parent?transform(nodes.get(n.parent)):{t:zero,q:e},joint=jointsById.get(n.id);
 let p=n.position,r=n.quaternion,v=joint?(pose[joint.id]??0):0;
 if(joint?.type==='prismatic')p=plus(p,rot(scale(joint.axis,v),r));
 if(joint?.type==='revolute')r=mul(r,[...scale(joint.axis,Math.sin(v*Math.PI/360)),Math.cos(v*Math.PI/360)]);
 const z={t:plus(b.t,rot(p,b.q)),q:mul(b.q,r)};T.set(n.id,z);return z;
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
const inherited=ctx.scene.nodes.filter(n=>n.partId).map(n=>{
 const {t,q}=transform(n),g=mesh[n.partId.replace(/\.dat$/,'')]?.positions;
 a.ok(g,'missing committed mesh '+n.partId);a.equal(g.length%9,0);
 const positions=[];
 for(let i=0;i<g.length;i+=3)positions.push(...plus(t,rot(g.slice(i,i+3),q)));
 return {id:n.id,part:n.partId,center:t,quaternion:q,positions,group:scope(n)};
});
a.equal(inherited.length,198);
console.log(JSON.stringify({axis:'RH_Y_UP millimetres',count:54,original_mesh_sha256:hash(source),original_model_sha256:hash(model),
 pose,joints:ctx.scene.joints,inherited}));
