'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
let model;
vm.runInNewContext(fs.readFileSync(path.join(__dirname, 'model.js'), 'utf8'), {
  QUADCUBER_3D: {register(spec) { model = JSON.parse(JSON.stringify(spec)); }}
});
const unique = v => new Set(v).size === v.length;
assert.equal(model.id, 'in-hand');
assert.equal(model.cube, 56);
assert.equal(model.units, 'mm');
assert.equal(model.axes, 'RH_Y_UP');
assert.ok(unique(model.nodes.map(n => n.id)));
const nodes = new Map(model.nodes.map(n => [n.id, n]));
assert.ok(model.nodes.every(n => n.parent == null || nodes.has(n.parent)));
for (const n of model.nodes) {
  const norm = Math.hypot(...n.quaternion);
  assert.ok(Math.abs(norm - 1) < 1e-6, n.id);
  if (n.partId) assert.notEqual(n.includeInBom, false);
}
const joints = new Map(model.joints.map(j => [j.id, j]));
assert.ok(unique(model.joints.map(j => j.id)));
for (const k of ['holdF','holdB','mount','dial','liftOff']) assert.ok(joints.has(k), k);
for (const j of joints.values()) assert.ok(nodes.has(j.nodeId));
const screening = model.actions.filter(a => a.id.startsWith('screen-'));
assert.deepEqual(screening.map(a => a.move), ['R','U',"R'","U'"]);
for (const trace of model.actions) {
  assert.ok(trace.frames.length > 1);
  assert.equal(trace.frames[0].tMs, 0);
  trace.frames.forEach((frame,i) => {
    if (i) assert.ok(frame.tMs > trace.frames[i-1].tMs);
    for (const [id,v] of Object.entries(frame.pose)) {
      const j = joints.get(id);
      assert.ok(j && v >= j.min && v <= j.max, `${trace.id} ${id}=${v}`);
    }
  });
}
for (const trace of screening) {
  assert.equal(trace.evidence, 'reference-not-executed');
  assert.ok(trace.frames.every(frame => Boolean(frame.warning && frame.contact)));
  const last=trace.frames.at(-1);
  assert.equal(last.cube.moves.at(-1), trace.move);
  assert.ok(trace.frames.some(frame => frame.cube?.turn));
}
assert.ok(model.screening.every(s => s.physicalStatus === 'not-tested'));
assert.ok(model.evidence.unresolved.length > 6);
console.log('PASS in-hand schema, independent joints, reference moves, and no physical-pass claims');

// Inspect named stock parts at the reference hold pose, using the actual embedded
// vertices seen in the viewer. This is a static zone proof, not a collision sim.
const ctx = {window:{}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../viewer/meshes.js'), 'utf8'), ctx);
const meshes=ctx.window.QUADCUBER_MESHES;
const glue=([x,y,z,w],[a,b,c,d])=>[
  w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c
];
const rotates=(p,[x,y,z,w])=>{
  const [a,b,c]=p, tx=2*(y*c-z*b),ty=2*(z*a-x*c),tz=2*(x*b-y*a);
  return [a+w*tx+y*tz-z*ty,b+w*ty+z*tx-x*tz,c+w*tz+x*ty-y*tx];
};
const byNode=new Map([...joints.values()].map(j=>[j.nodeId,j]));
const holdPose=screening[0].frames[1].pose;
const plus=(a,b)=>a.map((v,i)=>v+b[i]);
const cache=new Map();
function world(id){
  if(cache.has(id))return cache.get(id);
  const n=nodes.get(id);
  let q=n.quaternion,p=n.position;
  const j=byNode.get(id), v=j?holdPose[j.id]??0:0;
  if(j?.type==='revolute'){
    q=glue(q,[...j.axis.map(c=>c*Math.sin(v*Math.PI/360)),Math.cos(v*Math.PI/360)]);
  }
  if(j?.type==='prismatic')p=plus(p,rotates(j.axis.map(c=>c*v),q));
  if(n.parent!=null){
    const outer=world(n.parent);
    p=plus(outer.p,rotates(p,outer.q));q=glue(outer.q,q);
  }
  const t={p,q};cache.set(id,t);return t;
}
function bounds(id){
  const node=nodes.get(id), mesh=meshes[node.partId.replace(/\.dat$/,'')];
  assert.ok(mesh, id+' missing stock mesh');
  const {p,q}=world(id), lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v);
  for(let j=0,v;j<mesh.positions.length;j+=3){
    v=plus(p,rotates(mesh.positions.slice(j,j+3),q));
    for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],v[k]);hi[k]=Math.max(hi[k],v[k]);}
  }
  return [lo,hi];
}
for(const n of model.nodes.filter(n=>n.partId)) assert.ok(meshes[n.partId.replace(/\.dat$/,'')],n.id);
const deckMax=Math.max(...['palm-deck-0','palm-deck-1'].map(i=>bounds(i)[1][0]));
assert.ok(deckMax < 56/6);
console.log('Stock palm deck max X:',deckMax.toFixed(3),'mm; R-layer boundary:',(56/6).toFixed(3),'mm');
for(const side of ['F','B']){
  const [lo,hi]=bounds('hold-tip-tyre-'+side);
  assert.ok(lo[1]>-56/6 && hi[1]<56/6);
  assert.ok(hi[0]<56/6);
  const nearZ=side==='F'?lo[2]:-hi[2];
  assert.ok(Math.abs(nearZ-28)<0.05);
  console.log(side+' stock tire static Y:',lo[1].toFixed(3),hi[1].toFixed(3),
              'mm; nearest |Z|:',nearZ.toFixed(3),'mm');
}
