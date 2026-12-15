'use strict';
// Static tests of stock meshes, not a swept, toleranced, or as-built assessment.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const here=__dirname;
const ctx={window:{},QUADCUBER_3D:{register:m=>ctx.scene=m}};
for(const file of ['../viewer/meshes.js','model.js'])vm.runInNewContext(fs.readFileSync(path.join(here,file),'utf8'),ctx);
const scene=ctx.scene, nodes=new Map(scene.nodes.map(n=>[n.id,n])), meshes=ctx.window.QUADCUBER_MESHES;
const joint=new Map(scene.joints.map(j=>[j.nodeId,j]));
const id=[0,0,0,1],p0=[0,0,0];
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const plus=(a,b)=>a.map((v,i)=>v+b[i]), minus=(a,b)=>a.map((v,i)=>v-b[i]), scale=(a,s)=>a.map(v=>v*s);
const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const rot=(p,[x,y,z,w])=>{const t=scale(cross([x,y,z],p),2);return plus(p,plus(scale(t,w),cross([x,y,z],t)));};
const range=ps=>[p0.map((_,i)=>Math.min(...ps.map(p=>p[i]))),p0.map((_,i)=>Math.max(...ps.map(p=>p[i])))];
const overlap=(a,b,eps=0)=>p0.every((_,i)=>a[0][i]<=b[1][i]+eps&&b[0][i]<=a[1][i]+eps);
function shapeReader(pose){
 const cache=new Map();
 function world(n){
  if(cache.has(n.id))return cache.get(n.id);
  const parent=n.parent?world(nodes.get(n.parent)):{q:id,p:p0};
  const j=joint.get(n.id),v=j?pose[j.id]??0:0;
  let pos=n.position,q=n.quaternion;
  if(j?.type==='revolute')q=qm(q,[...scale(j.axis,Math.sin(v*Math.PI/360)),Math.cos(v*Math.PI/360)]);
  if(j?.type==='prismatic')pos=plus(pos,rot(scale(j.axis,v),q));
  const t={q:qm(parent.q,q),p:plus(parent.p,rot(pos,parent.q))};cache.set(n.id,t);return t;
 }
 return n=>{
  const k=n.partId.replace(/\.dat$/,''),mesh=meshes[k];
  assert.ok(mesh,'No embedded stock mesh '+k);
  const {p,q}=world(n),pts=[];
  for(let i=0;i<mesh.positions.length;i+=3)pts.push(plus(p,rot(mesh.positions.slice(i,i+3),q)));
  const tris=[];for(let i=0;i<pts.length;i+=3){const g=pts.slice(i,i+3);tris.push({g,b:range(g)});}
  return {id:n.id,b:range(pts),tris,pts};
 };
}
function strictHit(p0,p1,t){
 const u=minus(t[1],t[0]),v=minus(t[2],t[0]),d=minus(p1,p0);
 const K=cross(d,v), determinant=dot(u,K),eps=1e-6;
 if(Math.abs(determinant)<eps)return null;
 const s=minus(p0,t[0]),a=dot(s,K)/determinant;
 if(a<=eps||a>=1-eps)return null;
 const M=cross(s,u),b=dot(d,M)/determinant;
 if(b<=eps||a+b>=1-eps)return null;
 const dist=dot(v,M)/determinant;
 return dist>eps&&dist<1-eps?plus(p0,scale(d,dist)):null;
}
function hit(a,b){
 if(!overlap(a.b,b.b))return null;
 for(const u of a.tris){
  if(!overlap(u.b,b.b))continue;
  for(const v of b.tris){
   if(!overlap(u.b,v.b))continue;
   for(let i=0;i<3;i++){
    const h=strictHit(u.g[i],u.g[(i+1)%3],v.g)??strictHit(v.g[i],v.g[(i+1)%3],u.g);
    if(h)return {pair:[a.id,b.id],point:h.map(v=>+v.toFixed(3))};
   }
  }
 }
 return null;
}
const base={'lower-slide':0,'upper-slide':64,'x-p-slide':48,'x-n-slide':48,'z-p-slide':48,'z-n-slide':48};
function audit(axis,lower,steps){
 const candidates=scene.nodes.filter(n=>n.partId&&new RegExp('^'+axis+'-[pn]-shell-rim').test(n.id));
 const keep=scene.nodes.filter(n=>n.partId&&/^(bottom-shell-rim|floor-|center-cap)/.test(n.id));
 const out=[];
 for(const approach of steps){
  const shape=shapeReader({...base,'lower-slide':lower,[axis+'-p-slide']:approach,[axis+'-n-slide']:approach});
  const A=candidates.map(shape),B=keep.map(shape);
  let witness=null;
  check:for(const a of A)for(const b of B){const h=hit(a,b);if(h){witness=h;break check;}}
  out.push({axis,lower,approach,witness});
 }
 return out;
}
const allParts=scene.nodes.filter(n=>n.partId);const bom={};
for(const n of allParts){
 const name=n.partId.replace(/\.dat$/,'');assert.ok(meshes[name],'Missing '+name);
 bom[name]=(bom[name]||0)+1;
}
const nominal=ctx.QC_IN_HAND.nominalChecks;
const sample=[48,40,32,24,16,8,0];
function continuous() {
 const pose={...base,'lower-slide':-64,'center-palm-slide':0};
 const lower=scene.nodes.filter(n=>n.partId&&n.parent==='lower');
 const upper=scene.nodes.filter(n=>n.partId&&['upper','upper-dial'].includes(n.parent));
 const center=scene.nodes.filter(n=>n.partId&&/^center-(cap|axle|retainer)/.test(n.id));
 const results={};
 for(const axis of ['x','z']){
  const shape=shapeReader({...pose,[axis+'-p-slide']:0,[axis+'-n-slide']:0}), i=axis==='x'?0:2, j=2-i;
  const includes=n=>n.partId&&new RegExp('^'+axis+'-[pn]-dial$').test(n.parent);
  const rotor=scene.nodes.filter(includes).map(shape);
  const centerShapes=center.map(shape), lowerShapes=lower.map(shape),upperShapes=upper.map(shape);
  const other=axis==='x'?'z':'x';
  const otherShapes=scene.nodes.filter(n=>n.partId&&new RegExp('^'+other+'-[pn]-(dial|slide)$').test(n.parent)).map(shape);
  const closest=(a,k)=>a.b[0][k]<=0&&a.b[1][k]>=0?0:Math.min(Math.abs(a.b[0][k]),Math.abs(a.b[1][k]));
  const exterior=(a,k)=>Math.max(Math.abs(a.b[0][k]),Math.abs(a.b[1][k]));
  let r=0,worst='';
  for(const a of rotor)for(const p of a.pts){const s=Math.hypot(p[1],p[j]);if(s>r){r=s;worst=a.id;}}
  const gap=(a,b,k)=>Math.max(a.b[0][k]-b.b[1][k], b.b[0][k]-a.b[1][k]);
  // All candidate moving collars translate in an outwards direction from this
  // endpoint; its best separating axis cannot close during rack withdrawal.
  let approach=Infinity,approachPair;
  for(const a of rotor)for(const b of [...centerShapes,...lowerShapes]){
   const g=Math.max(gap(a,b,i),gap(a,b,1),gap(a,b,j));
   if(g<approach){approach=g;approachPair=[a.id,b.id];}
  }
  results[axis]={rotorRadius:r,farthestPart:worst,nominalApproachSeparatingGap:approach,approachPair,
   lowerGap:-Math.max(...lowerShapes.map(a=>a.b[1][1]))-r,
   upperGap:Math.min(...upperShapes.map(a=>a.b[0][1]))-r,
   oppositeGap:Math.min(...otherShapes.map(a=>closest(a,j)))-r,
   loweredCenterGap:24-Math.max(...centerShapes.map(a=>a.b[1][1]))-r,
   centerXorZ:Object.fromEntries([0,2].map(k=>[k,Math.max(...centerShapes.map(a=>exterior(a,k)))]))
  };
 }
 return results;
}
const out={continuousSubset:continuous(),partInstances:allParts.length,bom:Object.fromEntries(Object.keys(bom).sort().map(k=>[k,bom[k]])),
 nominal,audits:[...audit('x',0,sample),...audit('z',0,sample),...audit('x',-64,sample),...audit('z',-64,sample)],
 limitations:'Resident stock triangle intersection, static poses, nominated collar-vs-palm pairs only. Coplanar/tangent contacts and all remaining assemblies are not certified.'};
console.log(JSON.stringify(out,null,2));
