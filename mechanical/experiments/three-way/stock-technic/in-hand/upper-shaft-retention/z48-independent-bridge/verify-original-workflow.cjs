'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path'),hash=require('node:crypto');
const root=process.argv[2], f=path.join(root,'mechanical/experiments/three-way/in-hand/model.js');
const s=fs.readFileSync(f,'utf8');
assert.equal(hash.createHash('sha256').update(s).digest('hex'),'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86');
const v={QUADCUBER_3D:{register(m){v.model=m}}};vm.runInNewContext(s,v);
const summary={};
for(const [move,flips,blocker] of [
 ['U',[],'STATION-EVIDENCE-MISSING'],
 ['R',['Z+'],'HANDOFF-ENDSTOP-DRIVE-MISSING'],
 ['B',['X+'],'HANDOFF-ENDSTOP-DRIVE-MISSING']]) {
  const p=v.QC_IN_HAND.planMove({move});
  const r=v.QC_IN_HAND.engine.compileMove(v.QC_IN_HAND.engine.initial(),{move,seq:0,actionId:'evidence-only'});
  summary[move]={flips:Array.from(p.flips),steps:Array.from(p.steps,t=>t.kind),blocker:p.blocker.id,events:Array.from(r.events,t=>t.type),completed:r.context.completed};
  assert.deepEqual(summary[move].flips,flips);assert.equal(summary[move].blocker,blocker);
  assert.deepEqual(summary[move].events,['approach','blocked']);assert.equal(summary[move].completed,0);
}
console.log(JSON.stringify(summary,null,2));
