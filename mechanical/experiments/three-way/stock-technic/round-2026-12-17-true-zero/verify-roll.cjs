'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
if(process.argv.length!==3)throw Error('usage: node verify-roll.cjs LOCAL_DD9887_GIT_WORKTREE_OR_ARCHIVE');
const root=path.resolve(process.argv[2],'mechanical/experiments/three-way');
const PIN={
'four-arm/runtime.js':'1838cafc3331f48a4ca154876544dac205473be2e1bbce0297cb7273f7b41730',
'four-arm/README.md':'f88f3a495f4cac96f6cda63d13211fcd6462ce8a0d3d10a90c3c92a78189ed09',
'four-arm/fixtures-validation.json':'4637fc728dabe76aba3c6dc9f9401c39083cc55491a72c0e366d5b8f8f5f470e',
'core/cube3.js':'9d90915f3bf67b3b73110c589447ad88a79f11657b4234d8952a686c585ffbc4'};
for(const [p,h] of Object.entries(PIN))assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(root,p))).digest('hex'),h,p);
const r=require(path.join(root,'four-arm/runtime.js')), cube=require(path.join(root,'core/cube3.js'));
const {initial,advance}=r;
const e=r.engine((drop,roll,g)=>({...roll,drop,g}));
const RL=['R','L'],FB=['F','B'],ALL=['R','L','F','B'];
const check=(s,k,re)=>{try{advance(s,k);}catch(e){assert.match(e.message,re);return e.message;}throw Error('wrongly admitted: '+k.type);};
const grip=(s,arms,b)=>advance(s,{type:'grip',arms,closed:b});
const empty=(s,end)=>advance(s,{type:'empty-roll',end});
const flip=(s,axis,q)=>advance(s,{type:'whole-flip',axis,q});
const roll=s=>ALL.map(a=>s.arms[a].roll);
const dir=s=>r.orientation(s.orientation);
const work=e.compile(initial(),'R',0);
assert.equal(work.ok,true,work.error);
const home=work.state;
assert.deepEqual(roll(home),[0,0,0,0]);
const halfHead=empty(grip(home,RL,false),{R:180,L:-180});
assert.deepEqual(roll(halfHead),[180,-180,0,0]);
assert.deepEqual(dir(halfHead),dir(home));
assert.deepEqual(halfHead.faceMap,home.faceMap);
assert.equal(halfHead.seq,home.seq);
const halfHeadClosed=grip(halfHead,RL,true);
const layerF={type:'turn-layer',arm:'B',q:1,move:'F',seq:home.seq};
const layerR={type:'turn-layer',arm:'R',q:1,move:'R',seq:home.seq};
assert.equal(advance(home,layerF).seq,home.seq+1);
assert.equal(advance(halfHeadClosed,layerF).seq,home.seq+1);
assert.equal(advance(halfHeadClosed,layerR).arms.R.roll,270);
const continuation=e.compile(halfHeadClosed,'F',home.seq);
assert.equal(continuation.ok,false);
assert.match(continuation.error,/四爪工作基准/);
assert.deepEqual(continuation.steps,[]);
assert.throws(()=>e.unload(halfHeadClosed),/未归位/);
const movingStarts180=check(grip(halfHeadClosed,FB,false),{type:'whole-flip',axis:'x',q:1},/零位/);
const openFB180=empty(grip(home,FB,false),{F:180,B:-180});
assert.equal(flip(openFB180,'x',1).flips,home.flips+1);
const closedFB180=grip(openFB180,FB,true);
const towardUpper=empty(grip(closedFB180,RL,false),{R:50,L:50});
const trayReject=check(towardUpper,{type:'tray',drop:0},/F\/B零位/);

const upperEmpty=advance(initial(),{type:'index-keys',in:true});
const upperLoaded=advance(upperEmpty,{type:'insert'});
const upperRotateReject=check(upperLoaded,{type:'empty-roll',end:{F:180,B:-180}},/50°↔0°/);
const corruptedDock={...upperEmpty,arms:{...upperEmpty.arms,R:{roll:180,closed:false}}};
const upperManualInsertReject=check(corruptedDock,{type:'insert'},/装料角/);
const corruptedUnload={...upperLoaded,arms:{...upperLoaded.arms,R:{roll:0,closed:false}}};
const upperManualRemoveReject=check(corruptedUnload,{type:'remove'},/装料角/);

// Actual legal rules: opposite grips open for a flip, then take over. Re-zero the old
// flipping pair *empty* before the next move. No direct q=2 whole-flip command exists.
const acceptedQuarter=s=>{
 s=grip(s,FB,false);
 s=flip(s,'x',1);
 s=grip(s,FB,true);
 s=grip(s,RL,false);
 s=empty(s,{R:0,L:0});
 return grip(s,RL,true);
};
const whole180=acceptedQuarter(acceptedQuarter(home));
assert.deepEqual(roll(whole180),roll(home));
assert.deepEqual(dir(whole180),[1,0,0,0,-1,0,0,0,-1]);
assert.deepEqual(whole180.faceMap,{R:'R',L:'L',U:'D',D:'U',F:'B',B:'F'});
assert.equal(whole180.seq,home.seq);
const plan0=e.compile(home,'F',home.seq);
const plan180=e.compile(whole180,'F',whole180.seq);
for(const p of [plan0,plan180])assert.equal(p.ok,true,p.error);
const on=p=>p.steps.find(s=>s.type==='turn-layer').command.arm;
assert.deepEqual([on(plan0),on(plan180)],['B','F']);
const u=e.unload(whole180);
const reinsert=advance(u.state,{type:'insert'});
assert.deepEqual(dir(reinsert),dir(whole180)); // Software retains orientation; it does not read manual placement.
assert.deepEqual(dir(upperLoaded),dir(home)); // New session starts with identity.
const layer180=e.compile(initial(),'R2',0).steps.find(s=>s.type==='turn-layer');
assert.equal(layer180.after.arms.R.roll,180);
assert.deepEqual(dir(layer180.before),dir(layer180.after));
assert.equal(layer180.completion.scope,'digital');
assert.equal(layer180.completion.move,'R2');
const stickers=cube.fromMoves('R U F2');
assert.notEqual(cube.applyMove(stickers,'R2'),stickers);
const baseContract=JSON.parse(fs.readFileSync(path.join(root,'four-arm/fixtures-validation.json')));
assert.equal(baseContract.physical_pass,false);
assert.deepEqual(Object.keys(baseContract.indexed_upper_travel),['R_working_key','L_working_key']);

console.log(JSON.stringify({
 status:'HOLD_NO_GEOMETRIC_OR_PHYSICAL_EQUIVALENCE_CLAIM',
 sourceGit:'dd9887f89cb694b91a218a5c93368be3f4a5aa34',sourceSHA256:PIN,
 lowerTray:{
  emptyOrRegrip: {anchor:'F/B remain closed',rollOrder:ALL,headRollDegrees:roll(halfHead),cubeOrientationUnchanged:true,layerStateDidNotAdvance:true},
  primitiveTargetAndOrthogonalAnchorAdmitModulo180:true,
  alternateRollIncomingPlanRejected:continuation.error,alternateRollUnloadStartRejected:true,
  movingWholeFlipPairStarts180Rejected:movingStarts180,
  openedOrthogonalPairAt180AllowedByWholeFlipPrimitive:true
 },
 upperTray:{
  raisedWithFB180FromLegalLowStateRejected:trayReject,upperCommandToFB180Rejection:upperRotateReject,
  exact50AllOpenRequiredForInsertAndRemove:true,
  syntheticAlternateInsertRejection:upperManualInsertReject,syntheticAlternateRemoveRejection:upperManualRemoveReject,
  both32054AreTrayIndexOnly:true,nominalCadMountChecksNotARollPermit:true
 },
 distinct180Meanings:{
  emptyHeadVsCube:{emptyRHead180LeavesCubeOrientationAndFaceMapUnchanged:true},
  wholeCube:{constructedByTwoLegalQuarterFlipsWithEmptyHeadReset:true,headRollDegrees:roll(whole180),
    orientationMatrix:dir(whole180),faceMap:whole180.faceMap,layerCounterUnchanged:true,
    fixedLogicalFace:'F',physicalArmAtIdentity:on(plan0),physicalArmAfterCubeX180:on(plan180)},
  logicalLayerR2:{rHeadReaches180:true,physicalWholeCubeOrientationUnchanged:true,independentNonSymmetric54StickerStateChanges:true},
  manualLoad:{initialSessionAssumesIdentity:true,sameLogicalSessionReinsertInheritsPreviousOrientation:true,
    actualManualPlacementSensed:false}
 },noHardwareOrGeometrySurvey:true,noForceOrRetentionProved:true
},null,2));
