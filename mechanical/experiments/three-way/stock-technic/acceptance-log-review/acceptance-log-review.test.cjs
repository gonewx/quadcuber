'use strict';
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {readFileSync}=require('node:fs');
const path=require('node:path');
const test=require('node:test');
const Q=require('../../core/cube3.js');
const {audit}=require('./acceptance-log-review.cjs');
const evidence=path.join(__dirname,'../turntable/offline-trace/evidence');
const read=name=>readFileSync(path.join(evidence,name),'utf8').trim();
const H=s=>createHash('sha256').update(s).digest('hex');
const I=Q.IDENTITY_ORIENTATION;
const Y=Q.orientationFromQuaternion([0,Math.SQRT1_2,0,Math.SQRT1_2]);

let working;
test.before(async()=>{
  const context={variant:'turntable',machineId:'synthetic-machine',cubeId:'synthetic-cube',
    clock:'test-clock',scanner:'simulated-image-source',commandSource:'simulated-ledger',
    motionSource:'simulated-witness',buildSha256:H('build'),firmwareSha256:H('firmware'),
    calibrationSha256:H('calibration'),centerColors:{U:'white',R:'red',F:'green',D:'yellow',L:'orange',B:'blue'},
    initialWorldFaces:I};
  const runs=[];
  for(const [j,id] of ['legal-a','legal-b'].entries()){
    const clock=context.clock,epoch='epoch-'+j;
    const identity=s=>({id:epoch+'-'+s,rawSha256:H(epoch+'-'+s)});
    let ms=(j+1)*1000, facelets=read(id+'.facelets'),worldFaces=I;
    const scan=label=>({...identity(label),source:'synthetic',channel:context.scanner,
      clock,epoch,ms:ms++,facelets,worldFaces,obscured:false});
    const startMs=ms,initial=scan('initial');
    const solverInput={facelets:initial.facelets,inputScanId:initial.id};
    const steps=[];
    function step(kind,command,proof){
      const seq=steps.length,id=identity('command-'+seq),startMs=ms++,endMs=ms++;
      steps.push({...id,kind,...command,seq,clock,epoch,startMs,endMs,source:context.commandSource,
        proof:{...identity('observed-'+seq),...proof,seq,clock,epoch,startMs,endMs,
          source:'synthetic',channel:context.motionSource,commandId:id.id},
        after:scan('after-'+seq)});
    }
    worldFaces=Y; step('rigid',{axis:'Y',q:1},{worldAxis:'Y',signedQuarter:1});
    // Only independently sampled facelets are passed to the existing offline solver in this synthetic fixture.
    for(const move of await Q.solve(solverInput.facelets)){
      facelets=Q.applyMove(facelets,move);
      step('layer',{move},{worldFace:worldFaces[move[0]],signedQuarter:move.endsWith('2')?2:move.endsWith("'")?-1:1});
    }
    const final=scan('final');
    runs.push({id:'synthetic-'+j,epoch,case:id,initial,solverInput,steps,final,
      machineId:context.machineId,firmwareSha256:context.firmwareSha256,buildSha256:context.buildSha256,
      calibrationSha256:context.calibrationSha256,cubeId:context.cubeId,coverage:{
        ...identity('coverage'),epoch,clock,startMs,endMs:ms,source:'synthetic',channel:context.motionSource,
        gap:false,manualContact:false,retry:false,fault:false,
        observedTransitions:steps.length,dispatchedTransitions:steps.length}});
  }
  working={schema:'quadcuber-e2e-observation/v0',recordClass:'synthetic',context,runs};
});
function assertDenied(r,code){
  assert.equal(r.structurallyComplete,false);
  assert.match(r.reason,code);
  assert.equal(r.status,'HOLD');
  assert.equal(r.physicalAccept,false);
  assert.equal(r.committedPhysicalFacelets,0);
  assert.equal(r.commandsIssued,0);
  assert.deepEqual(r.runs,[]);
}
test('correct shapes exercise all three variant labels but remain synthetic HOLD',()=>{
  for(const name of ['four-arm','turntable','in-hand']){
    const record=structuredClone(working); record.context.variant=name;
    const r=audit(record);
    assert.equal(r.structurallyComplete,true,r.reason);
    assert.equal(r.status,'HOLD'); assert.equal(r.physicalAccept,false); assert.equal(r.commandsIssued,0);
    assert.equal(r.committedPhysicalFacelets,0);
    assert.equal(r.reason,'SYNTHETIC_RECORD_ONLY');
    assert.equal(r.runs.length,2);
    assert.ok(r.runs.every(x=>x.layers>0 && x.finalSha256===H(Q.SOLVED)));
  }
});
for(const [name,mutate,code] of [
  ['a skipped action with old ordinal',x=>{x.runs[0].steps.splice(4,1);},/MISSING_OR_EXTRA/],
  ['elided turn with all ordinals and totals rewritten',x=>{
    const r=x.runs[0];r.steps.splice(4,1);
    r.steps.forEach((e,i)=>{e.seq=i;e.proof.seq=i;});
    r.coverage.observedTransitions--;r.coverage.dispatchedTransitions--;
  },/SINGLE_INTENDED_LAYER/],
  ['accidentally transmitting setup history',x=>{x.runs[0].solverInput.setup='R U';},/SOLVER_INPUT/],
  ['repeat case A instead of independent B',x=>{x.runs[1].case='legal-a';},/REPEATED_CASE/],
  ['same case archive relabeled under different epoch',x=>{
    const r=x.runs[1], old=x.runs[0];r.initial.rawSha256=old.initial.rawSha256;
  },/REPLAYED_RAW_EVIDENCE/],
  ['reuse last action scan with new timestamp and ID as independent final',x=>{
    const r=x.runs[0];r.final.rawSha256=r.steps.at(-1).after.rawSha256;
  },/REPLAYED_RAW_EVIDENCE/],
  ['use commanded world face though actual orientation changed',x=>{
    const e=x.runs[0].steps[1];e.proof.worldFace='wrong';
  },/SINGLE_INTENDED_LAYER/],
  ['whole flip changes intrinsic stickers',x=>{x.runs[0].steps[0].after.facelets=x.runs[0].steps[1].after.facelets;},/RIGID_TRANSFER/],
  ['late or duplicate command evidence from the future',x=>{x.runs[0].steps[1].proof.startMs=x.runs[0].steps[1].endMs;},/NO_MATCHED_INDEPENDENT/],
  ['occluded final camera',x=>{x.runs[1].final.obscured=true;},/UNOCCLUDED_SCAN/],
  ['gap in observation stream',x=>{x.runs[0].coverage.gap=true;},/CONTINUOUS_NO_ASSISTANCE/],
  ['manual touch or retry',x=>{x.runs[1].coverage.retry=true;},/CONTINUOUS_NO_ASSISTANCE/],
  ['other firmware in second run',x=>{x.runs[1].firmwareSha256=H('other-fw');},/MACHINE_OR_CUBE_CHANGED/],
  ['the command source relabeled as independent',x=>{x.context.motionSource=x.context.commandSource;},/COMMAND_ECHO/],
  ['simulation merely relabeled at the record root',x=>{x.recordClass='bench_evidence';},/CONTINUOUS_NO_ASSISTANCE/],
]){
  test(name,()=>{const x=structuredClone(working);mutate(x);assertDenied(audit(x),code);});
}
test('one pre-canned layer sequence cannot solve both distinct pinned inputs',()=>{
  const x=structuredClone(working), [a,b]=x.runs;
  let last=b.steps[0].after.facelets;
  assert.equal(a.steps.length,b.steps.length,'frozen synthetic replay lengths');

  for(let i=1;i<a.steps.length;i++){
    const m=a.steps[i].move, step=b.steps[i];
    step.move=m;
    step.proof.worldFace=step.after.worldFaces[m[0]];
    step.proof.signedQuarter=m.endsWith('2')?2:m.endsWith("'")?-1:1;
    last=step.after.facelets=Q.applyMove(last,m);
  }
  b.final.facelets=last;
  assert.notEqual(last,Q.SOLVED);
  assertDenied(audit(x),/FINAL_SCAN_NOT_SOLVED/);
});
test('even a full synthetic relabel cannot obtain physical qualification',()=>{
  const x=structuredClone(working); x.recordClass='bench_evidence';
  for(const r of x.runs) {
    r.coverage.source='independent_motion';r.initial.source=r.final.source='independent_scan';
    for(const e of r.steps){e.proof.source='independent_motion';e.after.source='independent_scan';}
  }
  const out=audit(x);
  assert.equal(out.structurallyComplete,true,out.reason);
  assert.equal(out.status,'HOLD');assert.equal(out.physicalAccept,false);
  assert.equal(out.reason,'AUTHENTICITY_AND_MECHANICAL_EVIDENCE_REQUIRE_INDEPENDENT_REVIEW');
});
test('already-published digitized replay checks cannot stand in for either run',()=>{
  for(const id of ['legal-a','legal-b']){
    const replay=JSON.parse(read(id+'.replay.json'));
    assert.equal(replay.verified,true);
    assert.equal(replay.physicalStickerUpdates,0);
    assertDenied(audit(replay),/SIMULATION_RECORD/);
  }
});
