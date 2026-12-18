'use strict';
const {test,before}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const base=process.env.QC_ROUTE_REPO, evidence=process.env.QC_STATIC_REPO;
const tool=process.env.QC_COMPANION_TOOL || __dirname;
const stock='mechanical/experiments/three-way/stock-technic';
assert(base&&evidence,'set QC_ROUTE_REPO and QC_STATIC_REPO to the pinned read-only sources');
const run=(file,args,cwd=tool)=>spawnSync(process.execPath,[path.join(cwd,file),...args],{encoding:'utf8',timeout:40000});
const old=()=>run('route-debug.cjs',['--repo',base]);
const supplement=(root=evidence,cwd=tool)=>run('route-static-appendix.cjs',['--route-repo',base,'--static-repo',root],cwd);
let frozen,signed;
before(()=>{
 const appeared=old();
 assert.equal(appeared.status,0,appeared.stderr);
 frozen=JSON.parse(appeared.stdout);
 const current=supplement();
 assert.equal(current.status,0,current.stderr);
 signed=JSON.parse(current.stdout);
});
test('adds the static appendix without touching original math, CPU, or first blockers',()=>{
 assert.deepEqual(signed.routeUnchanged,frozen);
 assert.deepEqual(signed.routeUnchanged.cases.map(c=>[c.id,c.moves.length,c.moves[0],c.firstUnpermittedLogicalIndex]),[
  ['legal-a',22,"U'",0], ['legal-b',22,'R2',0]]);
 assert.equal(signed.routeUnchanged.physical.commandsIssued,0);
 assert.equal(signed.routeUnchanged.physical.physicalFaceletsCommitted,0);
 assert.equal(signed.gapAtFirstLogicalIndex.pairs.length,6);
 assert.equal(signed.gapAtFirstLogicalIndex.sameRevisionDynamicBindingsPresent,0);
});
test('does not credit the independent four-arm/turntable trials or the virtual palm cage',()=>{
 const s=signed.staticCAD;
 assert.equal(s.length,5);
 for(const p of s){assert.equal(p.bindsAnyRouteIndex,false);assert.equal(p.nextKey,null);assert.equal(p.physicalAcceptance,false);}
 const bed=s.find(p=>p.id==='four-open-bed');
 assert.deepEqual(bed.checkedDockPlanesV,[64,76]);
 assert.equal(bed.emptyTrayStillCanCloseBothKeepers,true);
 assert.equal(bed.lowerBoundAtIntendedContactMm,0);
 assert.deepEqual(s.find(p=>p.id==='four-compact-rail').checkedRailPlanesV,[68,80]);
 assert.equal(s.find(p=>p.id==='table-74-a-slot').same74HasRealAInput,false);
 assert.equal(s.find(p=>p.id==='palm-moving-cage').virtualStations,193);
 assert.equal(s.find(p=>p.id==='palm-moving-cage').lateralCaptureProved,false);
});
test('reports case-specific regimes and a per-side refusal instead of transferring an old steering action',()=>{
 const g=signed.gapAtFirstLogicalIndex.pairs;
 const pair=(c,v)=>g.find(x=>x.case===c&&x.variant===v);
 assert.deepEqual(pair('legal-a','fourArm').laterLegacyOnly.physicalRequestedHead,{arm:'B',worldFace:'F',signedDeg:-90});
 assert.deepEqual(pair('legal-b','fourArm').laterLegacyOnly.physicalRequestedHead,{arm:'R',worldFace:'R',signedDeg:180});
 assert.equal(pair('legal-a','turntable').earliestNamedGate.id,'cup_supported_before_dual_clamp');
 assert.equal(pair('legal-b','turntable').earliestNamedGate.id,'open_locked_before_loaded_yaw');
 assert.equal(pair('legal-b','turntable').laterLegacyOnly.loadedWholeYawYDeg,90);
 for(const v of g){
  assert.equal(v.firstMotorOrStickerAllowed,false);
  assert.equal(v.earliestNamedGate.missingNormalStateRecords,v.earliestNamedGate.normalStates.length);
  assert.equal(v.earliestNamedGate.minSameSourceDirectedIntervals,v.earliestNamedGate.normalStates.length-1);
  assert.ok(v.earliestNamedGate.faultRecords.length>=2);
 }
});
test('rejects an edited/static report, holds, and returns no false appended result',()=>{
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'qc-static-route-'));
 try{
  for(const p of signed.staticCAD){
   const t=path.join(temp,p.repoPath);
   fs.mkdirSync(path.dirname(t),{recursive:true});fs.copyFileSync(path.join(evidence,p.repoPath),t);
  }
  const f=path.join(temp,stock,'four-arm/11478-open-seat-keeper/report.json');
  fs.appendFileSync(f,'\n');
  const r=supplement(temp);
  assert.equal(r.status,3,r.stderr);
  assert.match(r.stderr,/STATIC_SOURCE_IDENTITY_FAILED.*four-arm\/11478-open-seat-keeper/);
  const j=JSON.parse(r.stdout);
  assert.equal(j.physical.commandsIssued,0);
  assert.ok(!('routeUnchanged' in j) && !('staticCAD' in j));
 }finally{fs.rmSync(temp,{recursive:true,force:true});}
});
