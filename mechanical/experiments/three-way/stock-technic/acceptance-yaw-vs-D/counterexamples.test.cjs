'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {run}=require('./counterexamples.cjs');
let report;
test.before(async()=>{report=await run(process.env.QC_YAW_REPO);});
test('replays both published 600 first-gate positives on original legal inputs',()=>{
 assert.equal(report.sourceCommit,'ffead0a764484d449eed4b536eb91ca47b781a4f');
 assert.deepEqual(report.cases.map(x=>[x.caseId,x.logicalMove,x.structureFirstGate,x.expected.deckDeltaDeg]),[
  ['legal-a',"U'",'STRUCTURE_ONLY_SYNTHETIC',-90],['legal-b','R2','STRUCTURE_ONLY_SYNTHETIC',180]]);
});
test('same cup angle and downwards target cannot distinguish rigid yaw from D',()=>{
 for(const c of report.cases){
  assert.equal(c.witness.sameCupDelta,true);
  assert.equal(c.witness.targetStillFacesWorldD,true);
  assert.equal(c.witness.yawIntrinsicChanges,0);
  assert(c.witness.intendedLayerIntrinsicChanges>0);
  assert.equal(c.witness.yawOrientationFixed,false);
  assert.deepEqual(c.rejections.yawAsLayer,[
   'RIGID_WORLD_ORIENTATION_CHANGED_IN_LAYER','WRONG_INTRINSIC_LAYER_DELTA']);
 }
});
test('even a correct 600 mathematical layer result does not qualify the 239 build',()=>{
 for(const c of report.cases){
  assert.deepEqual(c.rejections.scopeSwap,['MECHANICAL_EVIDENCE_BUILD_MISMATCH']);
  assert.equal(c.sameScopeMathControl,'MATHEMATICALLY_CONSISTENT_ONLY');
  assert.equal(c.committedFacelets,0);
 }
 assert.deepEqual(report.physical,{status:'HOLD',physicalAcceptance:false,commandsIssued:0,physicalFaceletsCommitted:0});
});
test('declared requested bottom move in correct rotated frame is independently checked',()=>{
 for(const c of report.cases)assert.equal(c.witness.independentOracleAgrees,true);
 assert.notEqual(report.cases[0].inputFaceletSha256,report.cases[1].inputFaceletSha256);
});
