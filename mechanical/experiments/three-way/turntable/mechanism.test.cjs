const test=require('node:test'),assert=require('node:assert/strict');
const m=require('./mechanism.js');
test('pinned 7L/11L input drives one closed quadrilateral and exact 90 degree reseating',()=>{
  for(let n=0;n<=90;n++){
    const f=m.linkage(n);
    assert.ok(Math.abs(Math.hypot(f.p[0]+48,f.p[1]+48)-48)<1e-9);
    assert.ok(Math.abs(Math.hypot(f.q[0]+32,f.q[1]+96)-80)<1e-9);
    assert.ok(Math.abs(Math.hypot(f.q[0]-f.p[0],f.q[1]-f.p[1])-Math.sqrt(512))<1e-9);
  }
  const end=m.linkage(90);
  assert.deepEqual(end.center.map(x=>Math.round(x)),[0,0]);
  assert.equal(Math.round(end.roll),90);
});
test('all 18 legitimate commands map real target to down, only one layer commit, then hardware homes',()=>{
  for(const face of 'URFDLB')for(const suffix of ['', "'",'2']){
    const move=face+suffix,r=m.compileMove(m.initial(),{seq:0,move,actionId:'test-'+move});
    assert.ok(r.ok,r.reason);
    const ev=r.events.find(e=>e.type==='pose_confirmed');
    assert.equal(ev.orientation[face],'D');
    const commit=r.events.filter(e=>e.type==='layer_turn_complete');
    assert.equal(commit.length,1);
    assert.equal(commit[0].worldFace,'D');assert.equal(commit[0].move,move);
    assert.ok(commit[0].gripOk&&commit[0].clearanceOk);
    assert.equal(r.context.deckDeg,0);
    assert.equal(r.events.at(-1).type,'home');
    assert.equal(r.context.seq,1);
    assert.deepEqual(r.context.moves,[move]);
  }
});
test('injured contact states cannot change or commit cube state',()=>{
  for(const fault of ['no_grip','collision','unseated','incomplete_turn','broken_latch']){
    const state=m.initial(), res=m.compileMove(state,{seq:0,move:'U',actionId:'fail',fault});
    assert.equal(res.ok,false);
    assert.ok(res.events.some(v=>v.type==='blocked'));
    assert.ok(!res.events.some(v=>v.type==='layer_turn_complete'));
    assert.equal(res.context.seq,0);
    assert.deepEqual(res.context.moves,[]);
  }
});
test('face orientation graph has 24 proper rotations and requests cannot skip sequence',()=>{
  assert.equal(m.orientationCount(),24);
  const r=m.compileMove(m.initial(),{seq:3,move:'R',actionId:'wrong'});
  assert.equal(r.ok,false);
});
