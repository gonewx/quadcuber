'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),vm=require('node:vm'),assert=require('node:assert/strict');
const rel='mechanical/experiments/three-way/in-hand/model.js';
const s=fs.readFileSync(path.join(process.argv[2],rel),'utf8');
const hash=crypto.createHash('sha256').update(s).digest('hex');
assert.equal(hash,'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86');
const E={QUADCUBER_3D:{register:j=>E.scene=j}};vm.runInNewContext(s,E);
const N=new Map(E.scene.nodes.map(n=>[n.id,n]));const P=new Map();
const mul=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const add=(u,v)=>u.map((x,i)=>+x+v[i]);
const rc=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
const rot=(v,q)=>{const a=q.slice(0,3),t=rc(a,v).map(r=>2*r),b=rc(a,t);return v.map((x,i)=>x+q[3]*t[i]+b[i]);};
const round=v=>v.map(x=>Math.round(x*1e8)/1e8);
function pose(id){
 if(P.has(id))return P.get(id);
 const n=N.get(id), local={p:n.position,q:n.quaternion};
 if(!n.parent){P.set(id,local);return local;}
 const p=pose(n.parent),w={p:add(p.p,rot(local.p,p.q)),q:mul(p.q,local.q)};
 P.set(id,w);return w;
}
const ids=new Map(E.scene.joints.map(j=>[j.nodeId,j]));
const members=E.scene.nodes.filter(n=>n.partId).map(n=>{
  const k=[];let x=n;
  while(x){if(ids.has(x.id))k.push(ids.get(x.id).id);x=N.get(x.parent);}
  return {id:n.id,part:n.partId,jointsInnerFirst:k,worldRestOriginMm:round(pose(n.id).p)};
});
assert.equal(members.length,198);
const joints=E.scene.joints.map(j=>({...j,worldZeroAxis:round(rot(j.axis,pose(j.nodeId).q)),worldZeroOriginMm:round(pose(j.nodeId).p)}));
process.stdout.write(JSON.stringify({source:rel,sha256:hash,members,joints})+'\n');
