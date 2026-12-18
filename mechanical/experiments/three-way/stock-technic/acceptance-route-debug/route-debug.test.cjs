'use strict';
const assert = require('node:assert/strict');
const {test,before} = require('node:test');
const {spawnSync} = require('node:child_process');
const path = require('node:path');
const root = process.env.QC_ROUTE_REPO || path.resolve(__dirname,'../../../../..');
const cli=path.join(__dirname,'route-debug.cjs');
const run=(args, repo=root)=>spawnSync(process.execPath,[cli,'--repo',repo,...args],{encoding:'utf8',timeout:40000});
let report;
before(()=>{const x=run([]);assert.equal(x.status,0,x.stderr);report=JSON.parse(x.stdout);});
test('solves two separate pinned mathematical inputs from facelets only',()=>{
 assert.deepEqual(report.cases.map(c=>[c.id,c.moves.length,c.moves[0],c.solverReplay,c.oracleReplay]),[
  ['legal-a',22,"U'",true,true], ['legal-b',22,'R2',true,true]]);
 assert.notDeepEqual(report.cases[0].moves,report.cases[1].moves);
 assert.equal(report.inputNegative.flippedEdgeRejected,true);
});
test('all six stop at the assembly/evidence boundary with no motion or facelet writes',()=>{
 assert.deepEqual(report.physical,{status:'HOLD',commandsIssued:0,physicalFaceletsCommitted:0,installedLiveScanPresent:false});
 for (const c of report.cases) {
  assert.equal(c.firstUnpermittedLogicalIndex,0);
  for (const d of Object.values(c.variants)){
   assert.equal(d.integrationBlocker.at,'before-first-step');
   assert.equal(d.plannedOnly,true);
   assert.equal(d.viewerCanExecuteRequestedMove,false);
  }
 }
});
test('four-arm target remaps A to physical arm B; B does not inherit a flip',()=>{
 const [a,b]=report.cases.map(c=>c.variants.fourArm);
 assert.deepEqual(a.nominal.flips,[{axis:'x',signedQuarter:1}]);
 assert.deepEqual(a.nominal.layer,{worldFace:'F',arm:'B',signedQuarter:-1});
 assert.deepEqual(b.nominal.flips,[]);
 assert.deepEqual(b.nominal.layer,{worldFace:'R',arm:'R',signedQuarter:2});
 assert.equal(a.nominal.firstMissingLoadedStage.name,'F/B 接管，早于退托');
});
test('600 first motion is case-specific, D remains downstream and not 239',()=>{
 const [a,b]=report.cases.map(c=>c.variants.turntable);
 assert.deepEqual([a.nominal.firstMissingLoadedStage.name,b.nominal.firstMissingLoadedStage.name],['close_on_cup','whole_yaw_y']);
 assert.deepEqual([a.nominal.firstCandidateLayer.stageIndex,b.nominal.firstCandidateLayer.stageIndex],[15,14]);
 assert.deepEqual([a.nominal.firstCandidateLayer.deckDeltaDeg,b.nominal.firstCandidateLayer.deckDeltaDeg],[-90,180]);
 assert.equal(report.previews.turntable.sourceVariant,'239');assert.equal(a.nominal.sourceVariant,'600');
});
test('palm distinguishes direct U layer from Z+ rigid custody before center release',()=>{
 const [a,b]=report.cases.map(c=>c.variants.inHand);
 assert.deepEqual([a.nominal.flips,b.nominal.flips],[[],['Z+']]);
 assert.deepEqual([a.nominal.firstMissingLoadedStage.code,b.nominal.firstMissingLoadedStage.code],['STATION-EVIDENCE-MISSING','HANDOFF-ENDSTOP-DRIVE-MISSING']);
 assert.deepEqual([a.nominal.layer.degrees,b.nominal.layer.degrees],[90,-180]);
});
test('reports the current exact three CPU scopes and excludes any usable integrated viewer',()=>{
 assert.deepEqual(Object.values(report.previews).map(p=>p.nativePositions),[5,73,193]);
 for(const p of Object.values(report.previews)) {assert.equal(p.liveRun,false);assert.equal(p.mouseWebGLFreshlyVerified,false);}
 assert.equal(report.previews.fourArm.rejectedPose,'oem-11478-open8-roll45-reject.ldr');
});
test('missing checkout and undocumented physical mode fail closed',()=>{
 const p=run([],path.join(root,'not-a-qc-checkout'));
 assert.equal(p.status,2);assert.match(p.stderr,/BASELINE_ROOT_UNAVAILABLE|BASELINE_FILE_MISSING/);
 assert.deepEqual(JSON.parse(p.stdout).physical,{status:'HOLD',commandsIssued:0,physicalFaceletsCommitted:0,installedLiveScanPresent:false});
 assert.equal(run(['--physical']).status,2);
});
test('Markdown has the six independent case/variant rows, never a false green',()=>{
 const x=run(['--format','md']);assert.equal(x.status,0,x.stderr);
 assert.equal(x.stdout.split('\n').filter(s=>/^\| legal-[ab] \|/.test(s)).length,6);
 assert.match(x.stdout,/不发命令/);
});
