'use strict';
// Portable behavioral port of 17 + 30 previous local v0 injections; no actual machines or local CAD dependencies.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {readBaseline}=require('./baseline.cjs');
const baseline=readBaseline({repoRoot:process.argv[2],includeTests:true});
const Q=require(baseline.corePath),audit=require(baseline.legacyPath).audit;
const E=baseline.fixtureDir;
const h=x=>createHash('sha256').update(x).digest('hex');
const read=x=>fs.readFileSync(x);
const models=Object.fromEntries(['four-arm','turntable','in-hand'].map(k=>[k,[null,h('SYNTHETIC-PORTABLE-NAMESPACE:'+k)]]));
const ids = ['legal-a','legal-b'];
const hashes=['d437beb6d344370f1bb5a4ec84f8c239f50483db7c3cd7c9b63a7437fbad533b',
'4afc221add18778b8cfb968332f537f0070cdae321742f1a79526633f7ab1a9a'];
const states = ids.map((id,i)=>{
  const s = read(path.join(E,id+'.facelets')).toString('ascii').trim();
  assert.equal(s.length,54); assert.equal(h(s),hashes[i]); assert(Q.validateState(s).valid); return s;
});
assert.notEqual(states[0],states[1]);
const I = Q.IDENTITY_ORIENTATION;
const Y = Q.orientationFromQuaternion([0,Math.SQRT1_2,0,Math.SQRT1_2]);
const sign = m => m.endsWith('2')?2:m.endsWith("'")?-1:1;
function composeVariant(variant, plans) {
  const buildSha256 = models[variant][1];  // namespace fixture only, not a verified hardware build
  const C = {variant, buildSha256, machineId:'EMPTY-TEST-'+variant,cubeId:'SYNTHETIC',
    firmwareSha256:h('synthetic firmware'),calibrationSha256:h('synthetic calibration'),
    clock:'simulated-clock',scanner:'virtual-optics',commandSource:'virtual-commands',
    motionSource:'virtual-motion',centerColors:{U:'white',R:'red',F:'green',D:'yellow',L:'orange',B:'blue'},
    initialWorldFaces:I};
  const runs=ids.map((id,j)=>{
    let ms=(j+1)*1000,s=states[j],world=I;
    const epoch=variant+'-fixture-'+j, clock=C.clock;
    const stamp=tag=>({id:epoch+'-'+tag,rawSha256:h(epoch+'-'+tag)});
    const scan=key=>({...stamp(key),source:'synthetic',channel:C.scanner,epoch,clock,ms:ms++,
      worldFaces:world,facelets:s,obscured:false});
    const startMs=ms, initial=scan('start');
    const steps=[];
    function step(kind,cmd,p){
      const seq=steps.length,st=ms++,en=ms++;
      const u=stamp('cmd-'+seq);
      steps.push({...u,kind,...cmd,seq,source:C.commandSource,epoch,clock,startMs:st,endMs:en,
        proof:{...stamp('proof-'+seq),...p,seq,source:'synthetic',channel:C.motionSource,commandId:u.id,
          epoch,clock,startMs:st,endMs:en},after:scan('state-'+seq)});
    }
    world=Y; step('rigid',{axis:'Y',q:1},{worldAxis:'Y',signedQuarter:1});
    for(const m of plans[j]) {
      s=Q.applyMove(s,m);
      step('layer',{move:m},{worldFace:world[m[0]],signedQuarter:sign(m)});
    }
    const final=scan('final');
    assert.equal(final.facelets,Q.SOLVED);
    return {id:epoch,epoch,case:id,initial,solverInput:{facelets:initial.facelets,inputScanId:initial.id},
      steps,final,machineId:C.machineId,cubeId:C.cubeId,buildSha256:C.buildSha256,firmwareSha256:C.firmwareSha256,
      calibrationSha256:C.calibrationSha256,
      coverage:{...stamp('coverage'),source:'synthetic',channel:C.motionSource,epoch,clock,startMs,endMs:ms,
        gap:false,manualContact:false,retry:false,fault:false,observedTransitions:steps.length,dispatchedTransitions:steps.length}};
  });
  return {schema:'quadcuber-e2e-observation/v0',recordClass:'synthetic',context:C,runs};
}
function noPhysical(r,reason,mustBeStructurallyComplete=false) {
  assert.equal(r.status,'HOLD');assert.equal(r.structurallyComplete,mustBeStructurallyComplete);
  assert.equal(r.physicalAccept,false);assert.equal(r.commandsIssued,0);assert.equal(r.committedPhysicalFacelets,0);
  assert.equal(r.reason,reason);
}
function asBench(record) {
  record.recordClass='bench_evidence';
  for(const r of record.runs){
    r.coverage.source='independent_motion';r.initial.source=r.final.source='independent_scan';
    for(const e of r.steps){e.proof.source='independent_motion';e.after.source='independent_scan';}
  }
  return record;
}

function old17(plans){
  const auditRows=[];
  for (const variant of Object.keys(models)){
    const x=composeVariant(variant,plans);
    const baseline=audit(x);
    noPhysical(baseline,'SYNTHETIC_RECORD_ONLY',true);
    const makeBench=()=>asBench(structuredClone(x));
    const falseSuccess=makeBench();
    delete falseSuccess.runs[0].steps[1].proof; // retain legal final solved 54, no independent motion receipt
    assert.equal(falseSuccess.runs[0].final.facelets,Q.SOLVED);
    const missing=audit(falseSuccess);
    noPhysical(missing,'NO_MATCHED_INDEPENDENT_MOTION_WITNESS');
    assert.match(missing.at,/:1$/);
    const repeat=makeBench();
    repeat.runs[1].steps[2].seq=1; // label a consecutive old yaw/layer event as already reviewed
    const dup=audit(repeat);
    noPhysical(dup,'SKIPPED_REPLAYED_OR_UNORDERED_COMMAND');
    assert.match(dup.at,/:2$/);
    const substituted=makeBench();
    substituted.runs[1].case='legal-a';
    const same=audit(substituted);
    noPhysical(same,'MISSING_OR_REPEATED_CASE');
    const relabeled=audit(makeBench());
    noPhysical(relabeled,'AUTHENTICITY_AND_MECHANICAL_EVIDENCE_REQUIRE_INDEPENDENT_REVIEW',true);
    auditRows.push({variant,
      baseline,missingWitnessDespiteSolved54:missing,repeatedTransition:dup,duplicatedCase:same,fullyFabricatedEvidenceLabels:relabeled});
  }
  const priorDigital=ids.map(i=>{
    const n=JSON.parse(read(path.join(E,i+'.replay.json')));
    assert.equal(n.verified,true); assert.equal(n.physicalStickerUpdates,0);
    const r=audit(n);noPhysical(r,'UNSUPPORTED_OR_SIMULATION_RECORD');return{id:i,offline:n,actualAudit:r};
  });
  return {executions:auditRows.length*5+priorDigital.length,variants:auditRows,digital:priorDigital};
}
function old30(plans){
  const rows=[];
  for(const variant of Object.keys(models)){
    const fixture=composeVariant(variant,plans);
    const bench=()=>asBench(structuredClone(fixture));
    const positiveFormat=audit(bench());
    const review='AUTHENTICITY_AND_MECHANICAL_EVIDENCE_REQUIRE_INDEPENDENT_REVIEW';
    noPhysical(positiveFormat,review,true);

    const copiedScanner=bench();
    const a=copiedScanner.runs[0].initial,b=copiedScanner.runs[1].initial;
    assert.notEqual(a.id,b.id); assert.notEqual(a.epoch,b.epoch);
    assert.notEqual(a.facelets,b.facelets);
    b.rawSha256=a.rawSha256; // same captured frame hash, entirely different case and frame ID
    const duplicateCameraHash=audit(copiedScanner);
    noPhysical(duplicateCameraHash,'REPLAYED_RAW_EVIDENCE');

    const equalTime=bench();
    const e=equalTime.runs[0].steps[1];
    e.after.ms=e.proof.endMs;
    const staleAfterAtMotionFinish=audit(equalTime);
    noPhysical(staleAfterAtMotionFinish,'FRESH_LEGAL_UNOCCLUDED_SCAN_REQUIRED');

    const unupdatedFinal=bench();
    const r=unupdatedFinal.runs[1];
    r.final.ms=r.steps.at(-1).after.ms;
    const staleFinalAtLastScan=audit(unupdatedFinal);
    noPhysical(staleFinalAtLastScan,'FRESH_LEGAL_UNOCCLUDED_SCAN_REQUIRED');

    const staleProof=bench();
    const q=staleProof.runs[1].steps[1];
    q.proof.startMs=q.startMs-1;
    q.proof.endMs=q.startMs-1;
    const oldMotionTime=audit(staleProof);
    noPhysical(oldMotionTime,'NO_MATCHED_INDEPENDENT_MOTION_WITNESS');

    const limitsAbsent=bench(); // nothing in the original v0 record carries such a proof
    const limitsDeclaredMissing=bench();
    for(const run of limitsDeclaredMissing.runs){
      run.coverage.hardwareLimitWitness={valid:false,id:null};
      for(const step of run.steps) step.proof.hardLimitWitness=null;
    }
    const noLimit=audit(limitsAbsent), declaredNoLimit=audit(limitsDeclaredMissing);
    noPhysical(noLimit,review,true); noPhysical(declaredNoLimit,review,true);
    assert.deepEqual(noLimit,declaredNoLimit); // no per-limit structural predicate in this audit

    const sideOnly=bench(), sideReuse=bench(), sameGlobal=bench();
    let stamp={absMs:sideOnly.runs[0].steps[1].proof.startMs,
      rawSha256:h(variant+'-one-hand-contact-packet'),id:variant+'-one-hand-contact-packet'};
    sideOnly.runs[0].steps[1].proof.contactBySide={left:{...stamp},right:null};
    sideReuse.runs[0].steps[1].proof.contactBySide={left:{...stamp},right:{...stamp}};
    const oneSideMissing=audit(sideOnly), copiedSideSignature=audit(sideReuse);
    noPhysical(oneSideMissing,review,true); noPhysical(copiedSideSignature,review,true);
    assert.deepEqual(oneSideMissing,copiedSideSignature); // ignored side extra fields, not acceptance
    sameGlobal.runs[0].steps[2].proof.rawSha256=sameGlobal.runs[0].steps[1].proof.rawSha256;
    const copiedActualProofDigest=audit(sameGlobal);
    noPhysical(copiedActualProofDigest,'REPLAYED_RAW_EVIDENCE');

    rows.push({variant,
      duplicateCameraHashAcrossDifferentCaseEpochId:duplicateCameraHash,
      staleAfterAtMotionFinish,staleFinalAtLastScan,oldMotionTime,
      absentPerHardwareLimitProof:noLimit,explicitlyFailedLimitEvidenceShape:declaredNoLimit,
      oneSideMissing,copiedSideSignature,copiedActualProofDigest});
  }
  return {executions:rows.length*10,variants:rows};
}

(async function(){
  const plans=await Promise.all(states.map(s=>Q.solve(s)));
  const original=old17(plans), followup=old30(plans);
  assert.equal(original.executions,17);assert.equal(followup.executions,30);
  process.stdout.write(JSON.stringify({status:'HOLD',sourceCommit:baseline.sourceCommit,
    scope:'Portable pure-record regression port; no mechanical report or real custody claimed.',
    solverDigitalLayerCounts:plans.map(x=>x.length),original,followup},null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1;});
