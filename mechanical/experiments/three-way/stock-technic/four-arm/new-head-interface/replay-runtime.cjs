'use strict';
const {createHash}=require('node:crypto'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const nativeRel='mechanical/experiments/three-way/four-arm/runtime.js';
const root=path.resolve(process.argv[2]||path.join(__dirname,'../../../../../..'));
const rtfile=path.join(root,nativeRel);
const sha=createHash('sha256').update(fs.readFileSync(rtfile)).digest('hex');
assert.equal(sha,'1838cafc3331f48a4ca154876544dac205473be2e1bbce0297cb7273f7b41730');
const runtime=require(rtfile);
const arms=['R','L','F','B'],engine=runtime.engine((drop,roll,q)=>({drop,roll,q}));
let work=runtime.initial();
const prep=[
 {type:'index-keys',in:true},{type:'insert'},{type:'empty-roll',end:{F:0,B:0}},{type:'grip',arms:['B','F'],closed:true},
 {type:'index-keys',in:false},{type:'tray',drop:40.8},{type:'empty-roll',end:{R:90,L:90}},
 {type:'empty-roll',end:{R:0,L:0}},{type:'grip',arms:['R','L'],closed:true}
];
for (const op of prep) work=runtime.advance(work,op);
const all=[];
for (const a of arms) for (const [suffix,q] of [['',1],["'",-1],['2',2]]) {
 const move=runtime.WORLD_FOR_ARM[a]+suffix;
 const z=engine.compileMove(work,{move,seq:work.seq,actionId:`fixture:${a}${q}`});
 assert(z.ok,z.error);assert.equal(z.steps.length,4);
 const [drive,release,home,regrip]=z.steps;
 assert.equal(drive.command.arm,a);assert.equal(drive.command.q,q);
 assert.deepEqual(z.steps.map(x=>x.type),['turn-layer','grip','empty-roll','grip']);
 const expectedAnchor=runtime.AXIS[a]==='x'?['B','F']:['R','L'];
 assert.deepEqual(drive.evidence.grip.anchor,expectedAnchor);
 assert.equal(drive.evidence.grip.physicalForceVerified,false);
 assert.equal(drive.evidence.clearance.wholeMachinePhysicalSweepVerified,false);
 assert.equal(drive.frames.length,13);
 assert(drive.frames.every(f=>expectedAnchor.every(k=>f.pose.roll[k]===0)));
 assert.equal(drive.frames[12].pose.roll[a],q*90);
 assert.deepEqual(drive.before.faceMap,drive.after.faceMap);
 assert.equal(home.before.arms[a].closed,false);assert.equal(home.after.arms[a].roll,0);
 assert(arms.every(k=>z.context.arms[k].closed && z.context.arms[k].roll===0));
 const s=drive.frames.slice(-3).map(f=>({
  roll_deg:f.pose.roll[a],canonical_layer_sense:f.cube.turn,anchor_roll_deg:expectedAnchor.map(k=>f.pose.roll[k])
 }));
 all.push({physicalArm:a,logicalMove:move,anchor:expectedAnchor,final_three_drive_frames:s,
  open_home_after_turn:[home.frames[0].pose.roll[a],home.frames.at(-1).pose.roll[a]],
  state_transition_only:true,physicalStateAdvanced:false});
}
const signedWhole=[];
for (const axis of ['x','z']) for (const q of [-1,1]) {
 const other=axis==='x'?['B','F']:['R','L'];
 const s=runtime.advance(work,{type:'grip',arms:other,closed:false});
 const b=runtime.advance(s,{type:'whole-flip',axis,q});
 assert.equal(b.seq,s.seq); assert.notDeepEqual(b.faceMap,s.faceMap);
 signedWhole.push({axis,q,rolls:Object.fromEntries(arms.map(a=>[a,b.arms[a].roll])),
  cubeLayerCommit:false});
}
const B65=runtime.initial();
const neg=runtime.advance(B65,{type:'index-keys',in:true});
neg.arms.R.roll=65;neg.arms.L.roll=65;neg.arms.F.roll=65;neg.arms.B.roll=0;
const refusal=engine.compileMove(neg,{move:'R',seq:0,actionId:'separate-fixed-B65-not-the-runtime'});
assert(!refusal.ok&&refusal.events.length===0&&refusal.state===neg);
console.log(JSON.stringify({runtimeSHA256:sha,model:'original four-driven legacy runtime, not the later fixed B three-drive route',
    all12DirectReplays:all,wholeFlipFourSignedReplays:signedWhole,fixedB65Rejected:refusal.error,
    negative180ActiveNotEmitted:'Singmaster half turn emits +180 only; checked opposite signed geometry remains a separately labelled synthetic envelope',
    motorSignals:0,physicalStateWrites:0}));
