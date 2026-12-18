'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {run,review,fixture}=require('./contracts.cjs');
let outcome;
test.before(async()=>{outcome=await run(process.env.QC_CONTRACT_REPO);});
test('exact 6355660 trace maps both inputs to six nominal guards, not six permissions',()=>{
 assert.equal(outcome.routeSource,'6355660c9ac522601f246b16bd1cc6e07ef62844');
 assert.deepEqual(outcome.contracts.map(x=>[x.caseId,x.firstMove,x.action]),[
  ['legal-a',"U'",'fourFB-before-tray'],['legal-a',"U'",'cup-close-on-seat'],['legal-a',"U'",'palm-engage-U'],
  ['legal-b','R2','fourFB-before-tray'],['legal-b','R2','cup-yaw-jaws-open'],['legal-b','R2','palm-z-plus-handoff']]);
 for(const x of outcome.contracts)assert(x.viewerBlocker&&x.nominalModel&&x.sourceScope);
});
test('all six positive fixture summaries stay synthetic, physical HOLD and zero writes',()=>{
 assert.equal(outcome.syntheticPositive.length,6);
 for(const x of outcome.syntheticPositive)assert.equal(x.reason,'STRUCTURE_ONLY_SYNTHETIC');
 const a=outcome.contracts[0];
 const x=review(a,fixture(a));
 assert.equal(x.structurallyComplete,true);
 assert.deepEqual(x.physical,{status:'HOLD',commands:0,stickersCommitted:0});
});
test('six case-specific negative fixtures and two provenance negatives reject',()=>{
 assert.deepEqual(outcome.syntheticNegative.map(x=>x.reason),[
  'OUTSIDE_SYNTHETIC_BOUND','OUTSIDE_SYNTHETIC_BOUND','OBSERVATION_UNAVAILABLE',
  'WITNESS_WINDOW_NOT_GUARANTEED','OUTSIDE_SYNTHETIC_BOUND','RELEASE_BEFORE_CONFIRMED_OVERLAP',
  'SOURCE_ID_NOT_INDEPENDENT','RAW_REUSED']);
 assert(outcome.syntheticNegative.every(x=>!x.structurallyComplete&&x.physical.status==='HOLD'));
});
test('missing true datum is unknown, not zero, and a build-relabel cannot cross 600/239',()=>{
 const a=outcome.contracts.find(a=>a.action==='cup-close-on-seat');
 const input=fixture(a);
 delete input.observations.cupLoad;
 assert.equal(review(a,input).reason,'OBSERVATION_SET_INCOMPLETE');
 const other=fixture(a);other.nominalModel='239';
 assert.equal(review(a,other).reason,'WRONG_SYNTHETIC_CONTEXT');
});
test('cup bearing during clamp is distinct from later unloading and B yaw must not release the cup',()=>{
 for (const key of ['cup-close-on-seat','cup-yaw-jaws-open','palm-engage-U']) {
  const spec=outcome.contracts.find(a=>a.action===key);
  const a=fixture(spec);a.releaseAtMs=112;
  assert.equal(review(spec,a).reason,'RELEASE_NOT_IN_SCOPE');
 }
});
