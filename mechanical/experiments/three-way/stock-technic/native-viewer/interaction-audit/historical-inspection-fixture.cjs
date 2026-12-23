'use strict';
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const {createInspection}=require('./evidence-inspection-gate.js');
const input=process.argv[2];
if(!input)throw Error('Usage: node historical-inspection-fixture.cjs <authorized existing local HTML>');
const h=fs.readFileSync(input,'utf8');
const match=h.match(/<script id="payload" type="application\/json">([\s\S]*?)<\/script>/);
if(!match)throw Error('No embedded evidence payload');
const b=JSON.parse(match[1]),rows=b.reviewEntries,samples=b.families[0].variants[0].samples;
assert.equal(b.families[0].id,'table');assert.equal(rows.length,4);
const revision=rows[0].revision,sha=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex');
const poses=rows.map(e=>{
 const s=samples.find(x=>x.id===e.pose);
 assert.ok(s&&s.root===e.root&&s.poseSha256===e.poseSHA256&&s.revision===revision);
 assert.equal(sha(s.placementBlock),e.poseSHA256);
 const all=s.placementBlock.split('\n').filter(l=>l.startsWith('1 ')).map(l=>l.trim().split(/\s+/).at(-1));
 assert.equal(all.length,s.leaves);
 assert.ok(all.every(p=>/^[a-z0-9_.-]+\.dat$/i.test(p)));
 return {id:e.pose,root:e.root,sha256:e.poseSHA256,role:e.role,parts:all};
});
const g=createInspection({family:'table',revision,poses,transitions:[]});
for(const p of poses.filter(p=>p.role!=='fault')){
 assert.ok(['INSPECTION_SELECTED','STATIC_HARD_STOP'].includes(g.select(p.id).code));
 assert.ok(g.parts().length>0);
 assert.equal(g.next(poses[0].id).code,'RENDER_EVIDENCE_MISSING');
 const before=g.snapshot();
 assert.equal(g.camera({yaw:30,pitch:15,zoom:1.2}).code,'CAMERA_UPDATED');
 assert.equal(g.resetCamera().code,'CAMERA_RESET');
 assert.equal(g.snapshot().selected,before.selected);
 assert.equal(g.snapshot().rendered,false);
}
const red=poses.find(p=>p.role==='fault'),normal=poses.find(p=>p.id===g.snapshot().lastNormal);
assert.equal(g.select(red.id,true).code,'FAULT_SHOWN');
assert.equal(g.select(normal.id).code,'FAULT_LATCHED');
assert.equal(g.reset(normal.id).code,'RETURNED_TO_PRIOR_INSPECTION');
assert.equal(g.snapshot().mayMove,false);assert.equal(g.snapshot().maySolve,false);
console.log(JSON.stringify({status:'HOLD historical inspection only',sourceSha256:sha(h),poses:poses.map(x=>({id:x.id,role:x.role,parts:x.parts.length})),transitions:0,renderEvidence:0,physicalAccepted:false},null,2));
