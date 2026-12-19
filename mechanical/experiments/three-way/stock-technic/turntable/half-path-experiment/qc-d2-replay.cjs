'use strict';
// Read-only replay of a pinned Quadcuber witness. Node 20+ and a local Git object store.
// Usage: node qc-d2-replay.cjs <local-repo> test|red|replay
// In replay mode supply witness JSON on stdin. Output is STRUCTURAL ONLY.
const {execFileSync}=require('node:child_process');
const {readFileSync}=require('node:fs');
const path=require('node:path').posix;
const {Module}=require('node:module');
const [repo,mode]=process.argv.slice(2);
if (!repo || !['test','red','replay'].includes(mode)) {
  console.error('Usage: node qc-d2-replay.cjs <local-repo> test|red|replay');
  process.exit(2);
}
const revision='5a8ff1d9105ad455d52b531b47dac928615194ac';
const root='mechanical/experiments/three-way';
const core=root+'/core/cube3.js';
const witness=root+'/stock-technic/turntable/physical-witness/';
const cache=new Map();
function load(file, exposeFixture=false) {
  if (cache.has(file)) return cache.get(file).exports;
  if (!file.startsWith(root+'/')) throw Error('Unexpected pinned source path');
  const code=execFileSync('git',['-C',repo,'show',revision+':'+file],{encoding:'utf8'});
  const m=new Module('/frozen/'+file);
  cache.set(file,m);
  m.require=id=>{
    if (id.startsWith('node:')) return require(id);
    if (id.endsWith('/'+core)) return load(core);
    if (id.startsWith('./')) return load(path.normalize(path.join(path.dirname(file),id+(path.extname(id)?'':'.js'))));
    throw Error('Unexpected pinned dependency: '+id);
  };
  m._compile(code+(exposeFixture?'\nmodule.exports.fixture=fixture;\n':''),m.id);
  return m.exports;
}
const {testRecord}=load(witness+'turntable-physical-witness.cjs');

// Structural witness only. Labels, synchronized clocks and force values do not authenticate
// a real bench, prove the physical axis, or show what occurred between sampled frames.
const transport={physicalAccept:false,commandsIssued:0};
function fail(reason, blockedAt=0) {
  return {verified:false,reason,blockedAt,finalFacelets:null,...transport};
}
function audit(input) {
  let base;
  try {base=testRecord(input);}
  catch {return fail('MALFORMED_WITNESS_RECORD');}
  if (!base.verified) return {...base,...transport};
  const tolerance=input.approvedCalibration.angularToleranceDeg;
  const channels=['left','right','cup','angle'];
  const samples=f=>channels.map(k=>f[k].sampleMs);
  const flagged=f=>f.synthetic===true||f.injected===true;
  const d2InteriorCycles=[];
  for (const [index,rec] of input.transition.entries()) {
    if (rec.move!=='D2') continue;
    const frames=rec.frames;
    const landing=frames.findIndex(f=>f.phase==='seat_verified');
    const ready=frames.findLastIndex((f,i)=>i<landing&&f.phase==='held_ready');
    const start=frames[ready], end=frames[landing];
    if (!start||!end||flagged(start)||flagged(end))
      return fail('D2_FRESH_INTERIOR_READBACK_REQUIRED',index+1);
    const interior=frames.slice(ready+1,landing).find((f,i)=>{
      const previous=frames[ready+i];
      const fSamples=samples(f), pSamples=samples(previous);
      return f.phase==='turning'&&!flagged(f)&&
        f.angle.deg>tolerance&&f.angle.deg<180-tolerance&&
        Math.min(...fSamples)>start.ms&&
        fSamples.every((stamp,j)=>stamp>pSamples[j])&&
        Math.max(...fSamples)<Math.min(...samples(end));
    });
    if (!interior)
      return fail('D2_FRESH_INTERIOR_READBACK_REQUIRED',index+1);
    d2InteriorCycles.push({cycleId:rec.cycleId,mechanicalSeq:rec.seq,turningFrameMs:interior.ms,angleDeg:interior.angle.deg});
  }
  return {...base,...transport,d2InteriorCycles};
}
if (mode==='replay') {
  let verdict;
  try { verdict=audit(JSON.parse(readFileSync(0,'utf8'))); }
  catch { verdict=fail('INVALID_WITNESS_JSON'); }
  console.log(JSON.stringify(verdict,null,2));
  process.exitCode=verdict.verified?0:1;
} else {
  const {fixture}=load(witness+'test-physical-witness.cjs',true);
  load(witness+'test-whole-transfer.cjs');
  const t=require('node:test'), A=require('node:assert/strict');
  const cube=load(core), check=mode==='red'?testRecord:audit;
  function tests(name,setup,reason) {
    t(name,()=>{
      const input=setup();
      const before=JSON.stringify(input);
      const result=check(input);
      A.equal(JSON.stringify(input),before,'must not mutate the witness');
      A.equal(result.physicalAccept,false);
      A.equal(result.commandsIssued,0);
      A.equal(result.verified,!reason);
      if(mode==='test'&&!reason&&input.transition[0].move==='D2') {
        A.deepEqual(result.d2InteriorCycles,[{cycleId:'C0',mechanicalSeq:0,turningFrameMs:41,angleDeg:45}]);
      }
      if(reason) {
        A.equal(result.reason,reason);
        A.equal(result.finalFacelets,null);
      }
    });
  }
  function edit(m, fn) {const x=fixture(m);fn(x.transition[0],x);return x;}
  function d2(fn) {return edit('D2',fn);}
  const missing='D2_FRESH_INTERIOR_READBACK_REQUIRED';
  tests('D2: start-to-seat jump with turning record at 0°',()=>d2(r=>{
    r.frames.splice(4,2); r.frames[3].angle.deg=0;
  }),missing);
  tests('D2: turning samples at only the endpoints',()=>d2(r=>{
    r.frames[3].angle.deg=0;r.frames.splice(4,1);
  }),missing);
  tests('D2: samples on either calibrated boundary do not count',()=>d2((r,x)=>{
    const a=x.approvedCalibration.angularToleranceDeg;
    r.frames[3].angle.deg=a;r.frames[4].angle.deg=180-a;
  }),missing);
  tests('D2: sole interior angle is a repeated prior sample within legacy time skew',()=>d2(r=>{
    r.frames.splice(4,1);const prev=r.frames[2], f=r.frames[3];
    f.ms=prev.ms+2;
    for(const k of ['left','right','cup','angle']) f[k].sampleMs=f.ms;
    f.angle.sampleMs=prev.angle.sampleMs;
  }),missing);
  tests('D2: fresh interior angle cannot coexist with stale independent force',()=>d2(r=>{
    r.frames.splice(4,1);const prev=r.frames[2], f=r.frames[3];
    f.ms=prev.ms+2;
    for(const k of ['left','right','cup','angle']) f[k].sampleMs=f.ms;
    f.left.sampleMs=prev.left.sampleMs;
  }),missing);
  tests('D2: no negative-angle substitute',()=>d2(r=>{
    r.frames[3].angle.deg=-24;
  }),'WRONG_DIRECTION_OR_OVERSHOOT');
  tests('D2: sticker delta must still be validated',()=>d2(r=>{
    r.scanAfter.facelets=cube.applyMove(cube.SOLVED,'D');
  }),'ANGLE_ONLY_IS_NOT_CUBE_MOVEMENT');
  tests('D2: marked synthetic cycle remains rejected',()=>d2(r=>{
    r.synthetic=true;
  }),'MODEL_OR_SYNTHETIC_FEEDBACK_IS_NOT_HARDWARE');
  tests('D2: marked synthetic turning frame is not evidence',()=>d2(r=>{
    r.frames[3].synthetic=true;r.frames[4].injected=true;
  }),missing);
  for(const m of ['D',"D'",'D2']){
    tests('preserves existing structural witness '+m,()=>fixture(m));
  }
  t('D then D legally yields same states as D2 but is not one D2 witness',()=>{
    const x=fixture('D'),a=x.transition[0];
    x.transition.push(fixture('D',a.scanAfter.facelets,1,a.scanAfter.ms+1).transition[0]);
    const y=check(x);
    A.equal(y.verified,true);
    A.equal(y.finalFacelets,cube.applyMove(cube.SOLVED,'D2'));
    if(mode!=='red') A.deepEqual(y.d2InteriorCycles,[]);
  });
}

