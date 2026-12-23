'use strict';
const A=require('node:assert/strict');
const {createInspection}=require('./evidence-inspection-gate.js');
const h=c=>c.repeat(64);
const pose=(id,role='snapshot',parts=['45590.dat'])=>({id,root:id+'.ldr',sha256:h(id==='a'?'a':id==='b'?'b':'c'),role,parts});
const rows=[pose('a'),pose('b'),pose('c','fault')], edge={from:'a',to:'b',scope:'geometry',evidenceId:'g1',evidenceSha256:h('e'),requires:['grip','seat','angle']};
const manifest={family:'table',revision:h('d'),poses:rows,transitions:[edge]};
function test(name,fn){fn();console.log('PASS',name)}
test('unknown root digest and no renderer evidence cannot advance',()=>{
 const g=createInspection(manifest);A.equal(g.select('a').code,'INSPECTION_SELECTED');
 A.equal(g.next('b').code,'RENDER_EVIDENCE_MISSING');
 A.equal(g.bindRender({revision:h('d'),pose:'a',root:'bad.ldr',sha256:h('a'),triangles:1}).code,'RENDER_KEY_MISMATCH');
 A.equal(g.snapshot().mayMove,false);A.equal(g.snapshot().maySolve,false)
});
test('strict visible posture with genuine model evidence advances only the declared neighbor',()=>{
 const g=createInspection(manifest);g.select('a');
 A.equal(g.bindRender({revision:h('d'),pose:'a',root:'a.ldr',sha256:h('a'),triangles:1}).code,'RENDER_KEY_MATCH');
 A.equal(g.next('c').code,'NO_DECLARED_TRANSITION');
 A.equal(g.next('b').code,'HOLD_MISSING_REQUIRED_EVIDENCE');
 A.equal(g.next('b',{revision:h('d'),from:'a',to:'b',evidenceId:'g1',evidenceSha256:h('e'),grip:true,seat:true,angle:true,source:'synthetic'}).code,'HOLD_MISSING_REQUIRED_EVIDENCE');
 A.equal(g.next('b',{revision:h('d'),from:'a',to:'b',evidenceId:'g1',evidenceSha256:h('f'),grip:true,seat:true,angle:true,source:'verified-geometry'}).code,'HOLD_MISSING_REQUIRED_EVIDENCE');
 A.equal(g.next('b',{revision:h('d'),from:'a',to:'b',evidenceId:'g1',evidenceSha256:h('e'),grip:true,seat:true,angle:true,source:'verified-geometry'}).code,'INSPECTION_ADVANCED');
 A.equal(g.snapshot().maySolve,false);A.equal(g.snapshot().mayMove,false)
});
test('fault latch rejects alternate pose and reset requires previous normal root',()=>{
 const g=createInspection(manifest);g.select('a');g.select('c',true);
 A.equal(g.select('b').code,'FAULT_LATCHED');A.equal(g.reset('b').code,'RESET_REJECTED');
 A.equal(g.reset('a').code,'RETURNED_TO_PRIOR_INSPECTION');A.equal(g.snapshot().selected,'a');
});
test('part search, camera controls, and reset do not change selected or qualify it',()=>{
 const g=createInspection(manifest);g.select('a');
 A.deepEqual(g.parts('455'),['45590.dat']);A.deepEqual(g.parts('bogus'),[]);
 const s=g.snapshot();A.equal(g.camera({yaw:45,pitch:20,zoom:2}).code,'CAMERA_UPDATED');
 A.equal(g.resetCamera().code,'CAMERA_RESET');
 A.equal(g.snapshot().selected,s.selected);A.equal(g.snapshot().rendered,s.rendered);A.equal(g.snapshot().maySolve,false);
});
test('missing, malformed, mixed revision and duplicate manifests fail closed',()=>{
 A.throws(()=>createInspection({...manifest,revision:'bad'}));
 A.throws(()=>createInspection({...manifest,poses:[rows[0],rows[0]]}));
 A.throws(()=>createInspection({...manifest,poses:[{...rows[0],parts:['custom.stl']}]}));
 A.throws(()=>createInspection({...manifest,transitions:[{...edge,to:'no-such-pose'}]}))
})