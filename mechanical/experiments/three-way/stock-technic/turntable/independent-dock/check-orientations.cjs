// Run: node check-orientations.cjs
// Pure signed-permutation enumeration; no hardware outputs or solve claim.
// Lab vector basis [east, north, up]. Cube face labels are their home normals.
const assert = require("node:assert/strict");
const FACES = { R:[1,0,0], L:[-1,0,0], B:[0,1,0], F:[0,-1,0], U:[0,0,1], D:[0,0,-1] };
const names=Object.keys(FACES), HOME=names.map(k=>FACES[k]);
const clean=(v)=>v.map(x=>x===0?0:x);
const neg=([a,b,c])=>[-a,-b,-c], cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
const key=(o)=>o.flat().join(","), bottom=(o)=>names[o.findIndex(v=>v[2]===-1)];
const moves = {
  Y:([x,y,z])=>[-y,x,z],      // whole cube yaw +90
  Yi:([x,y,z])=>[y,-x,z],     // whole cube yaw -90
  Y2:([x,y,z])=>[-x,-y,z],    // one commanded 180 yaw; not two flips
  P:([x,y,z])=>[x,-z,y],     // same forward whole-cube flip throughout
};
const step=(o,op)=>o.map(moves[op]);
const reach=(start)=>{
  const queue=[{o:start,path:[]}], seen=new Set([key(start)]);
  for (const item of queue) for(const op of Object.keys(moves)){
    const o=step(item.o,op), k=key(o);
    if(!seen.has(k)){ seen.add(k); queue.push({o,path:[...item.path,op]});}
  }
  return queue;
};
const all=reach(HOME);
assert.equal(all.length,24);
const count={0:0,1:0,2:0}, examples={};
for (const {o} of all) {
  const [r,l,b,f,u,d]=o;
  assert.deepEqual(clean(l),clean(neg(r))); assert.deepEqual(clean(f),clean(neg(b))); assert.deepEqual(clean(d),clean(neg(u)));
  assert.deepEqual(clean(cross(r,b)),clean(u));
  assert(moves.P(o[0]).every(Number.isInteger));
  assert.equal(key(step(step(o,"Y"),"Yi")),key(o));
  assert.equal(key(step(step(o,"Y"),"Y")),key(step(o,"Y2")));
  assert.equal(key(["P","P","P","P"].reduce(step,o)),key(o));
  const goals=reach(o);
  for (const target of names) {
    const p=goals.find(g=>bottom(g.o)===target).path;
    assert(p.length<=2);
    count[p.length]++;
    if(key(o)===key(HOME)) examples[target]=p;
  }
}
assert.deepEqual(count,{0:24,1:24,2:96});
console.log(JSON.stringify({orientations:all.length,checks:144,largest_reorientation_count:2,counts:count,from_home:examples,physical_states:0},null,2));
