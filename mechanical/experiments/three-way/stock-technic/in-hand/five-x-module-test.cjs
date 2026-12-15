'use strict';
const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs'),path=require('node:path');
const f=path.join(__dirname,'five-x-module.cjs');
const initial='UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB';
test('X-only mechanical gate always preserves stand and logical cube; failed data never opens release',()=>{
  const api=fs.existsSync(f)?require(f):{};
  assert.equal(typeof api.trace,'function','no fixed-gate implementation');
  for(const v of [undefined,{}, {supportLeftLoaded:true},{engineeringCAD:true},{nativeSignedContact:true},{sense:{stand:-0.1}},null]){
    const t=api.trace(initial,v);
    assert.equal(t.status,'HOLD');
    assert.equal(t.committed,0);
    assert.equal(t.facelets,initial);
    assert.equal(t.powered,false);
    assert.ok(t.phases.every(s=>s.standY===0 && s.rollX===0));
    assert.ok(!t.phases.some(s=>s.release||s.commit));
  }
});
test('a genuine native module manifest includes guided bilateral capture, fixed reaction and locked stage references',()=>{
  const api=fs.existsSync(f)?require(f):{};
  assert.equal(typeof api.build,'function','no real stock module manifest');
  const mesh=api.build(process.argv[2]||'/tmp/qc-stock-base');
  const P=new Map(mesh.parts.map(x=>[x.id,x]));
  for(const flank of ['x-p','x-n']){
    for(const rail of [-1,1]){
      assert.equal(P.get(flank+'-guide-rod-'+rail)?.part,'3708.dat');
      assert.equal(P.get(flank+'-moving-eye-'+rail)?.part,'15100.dat');
      assert.ok(P.get(flank+'-fixed-inner-eye-'+rail)&&P.get(flank+'-fixed-outer-eye-'+rail));
    }
    assert.equal(P.get(flank+'-locked-pin')?.group,'pin-locked-only');
    assert.ok(P.get(flank+'-moving-lock-tongue') && P.get(flank+'-palm-brace--1'));
  }
  assert.equal(mesh.parts.filter(p=>p.id.startsWith('center-cap-')).length,4);
  assert.ok(mesh.parts.every(p=>p.part.endsWith('.dat')&&p.positions.length>=9));
  assert.equal(P.size,mesh.parts.length);
  assert.ok(!mesh.parts.some(p=>p.part==='95658.dat'));
});
