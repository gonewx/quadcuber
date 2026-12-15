'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
let m; const c={QUADCUBER_3D:{register:value=>m=value}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'model.js'),'utf8'),c);
const api=c.QC_IN_HAND;
assert.ok(api,'externally usable adapter');
assert.equal(m.id,'in-hand');
assert.equal(m.cube,56);
assert.equal(m.nodes.filter(n=>n.proxySize).length,0);
assert.ok(m.nodes.filter(n=>n.partId).length>100);
assert.ok(m.joints.some(j=>j.id==='x-roll')&&m.joints.some(j=>j.id==='z-roll'));
const checks=api.nominalChecks;
assert.ok(checks.lowerRelease>39.59&&checks.upperRelease>39.59);
assert.ok(checks.xMidLip>0&&checks.zMidLip>0);
assert.ok(checks.topInner>56/6);
const all=new Set();
for(const face of 'URFDLB'){
 const p=api.planMove({move:face});
 assert.ok(p.mapFound);
 assert.deepEqual(Array.from(p.worldTarget),[0,1,0]);
 assert.ok(p.orientation.length===9);
 assert.ok(p.steps.length>=2);
 assert.equal(p.completed,0);
 assert.ok(p.blocker);
 all.add(p.orientation.join(','));
}
assert.equal(all.size,6);
const test=api.planSequence({moves:['R','U',"R'","U'"]});
assert.equal(test.completed,0);
assert.equal(test.status,'blocked');
assert.ok(test.blocker);
assert.ok(test.steps.every(s=>s.kind!=='layer_turn_complete'));
assert.throws(()=>api.planMove({move:"X"}));
for(const a of m.actions) for(const f of a.frames) assert.ok(!f.cube?.turn && f.cube?.moves===undefined,'must not animate ideal layer');
console.log('PASS stock-only scene; all 6 theoretical mappings; truthful stop/no sticker commits.');
const corePath=path.join(__dirname,'../core/cube3.js');
if(fs.existsSync(corePath)) {
  vm.runInNewContext(fs.readFileSync(corePath,'utf8'),c);
  const core=c.QuadCube3;
  const starting=core.applyMove(core.SOLVED,'L');
  const run=core.createRun({state:starting,solution:["L'"],
    compileMove:req=>m.engine.compileMove(m.engine.initial(),req)});
  const go=run.step();
  assert.equal(go.event.type,'approach');
  assert.ok(go.event.frames.every(f=>f.pose['center-palm-slide']===0));
  for(const frame of go.event.frames)assert.equal(-frame.pose['lower-slide'],frame.pose['upper-slide']);
  const stop=run.step();
  assert.equal(stop.event.type,'blocked');
  assert.equal(stop.snapshot.completed,0);
  assert.equal(stop.snapshot.state,starting);
  assert.equal(stop.snapshot.solved,false);
  console.log('PASS actual common solver leaves the 54-sticker state untouched at physical handoff gate.');
}
const orientations=[];
for(const p of [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]]) for(const x of [-1,1]) for(const y of [-1,1]) for(const z of [-1,1]){
  const sign=([p[0]>p[1],p[0]>p[2],p[1]>p[2]].filter(Boolean).length%2===0)?1:-1;
  if(x*y*z!==sign)continue;
  const a=Array(9).fill(0);[x,y,z].forEach((d,i)=>a[3*i+p[i]]=d);
  orientations.push(a);
}
assert.equal(orientations.length,24);
for(const orientation of orientations)for(const f of 'URFDLB')for(const suffix of ['',"'","2"]){
  const p=api.planMove({move:f+suffix,orientation});
  assert.ok(p.flips.length<=2);
  assert.deepEqual(Array.from(p.worldTarget),[0,1,0]);
  assert.equal(p.steps.at(-1).degrees,suffix==='2'?-180:suffix==="'"?90:-90);
  assert.equal(p.completed,0);
}
console.log('PASS 24 poses × 18 legal turns mapped to one world-U station, without pretending motion completion.');
