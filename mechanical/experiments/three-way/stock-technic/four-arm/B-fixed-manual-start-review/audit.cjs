'use strict';
// Offline, immutable pin audit. No actuator, serial, firmware or network imports.
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(process.argv[2] || path.join(__dirname,'../../../../../..'));
const three = 'mechanical/experiments/three-way';
const stock = three+'/stock-technic/four-arm';
const hash = data => createHash('sha256').update(data).digest('hex');
const pins = [
 ['runtime',three+'/four-arm/runtime.js','1838cafc3331f48a4ca154876544dac205473be2e1bbce0297cb7273f7b41730'],
 ['loading',stock+'/B-fixed-side-infeed/report.json','d90e8ab6b3d7ddeccca874ff81de382d1e3a53ae6a18324494123dcc06878fe6'],
 ['tray',stock+'/B-fixed-65-load-custody/path-support.json','14f01eccf634ff961fca2b2c611fb9c024218f21dc7892590bfad60e257360d9'],
 ['work',stock+'/fixed-B-three-drive/report.json','6ff3b3ef5403f00076c7e4ee562261ec623766beb6dd015e7d67ed0fa6273fce']
];
const sources = Object.fromEntries(pins.map(([id,rel,digest],i)=>{
  const source = path.resolve(i>0 && process.argv[i+2] ? process.argv[i+2] : path.join(root,rel));
  const bytes = fs.readFileSync(source);
  assert.equal(hash(bytes),digest, 'wrong pinned input: '+rel);
  return [id, id==='runtime' ? source : JSON.parse(bytes)];
}));
const old = require(sources.runtime);
const tray = sources.tray, loading = sources.loading, work = sources.work;
assert.deepEqual(tray.model_path,loading.fixedPose65BothOldArmAndCubeSweepsClear.XYZRoute_mm);
assert(loading.fixedPose65BothOldArmAndCubeSweepsClear.phaseBoxVsHardware.every(x=>x.length===0));
assert.deepEqual(tray.cube_bottom_Y,[-87,12,20,28]);
assert.equal(tray.native_common_three_deck_y,28);
assert.equal(loading.actualF_BHoldTorsionAndB0AntiEscapeTested,false);
assert.equal(loading.trayMayNotDropFromAnyOfTheseResults,true);
assert.equal(work.workStartsAlreadyLoaded,true);
assert.equal(work.physicalAcceptance,false);

function model(pose,loaded=false) {
  const st=old.initial();
  st.keys=true; st.loaded=loaded;
  if(loaded){st.cubeY=140;st.phase='tray';}
  for(const [arm,angle] of Object.entries(pose))st.arms[arm].roll=angle;
  return st;
}
const fixed={B:0,F:65,R:65,L:65};
function expectRejected(tag,st,k,error) {
  const raw=JSON.stringify(st);
  let found;
  try{old.advance(st,k);} catch(e){found=e.message;}
  assert.equal(found,error);
  assert.equal(JSON.stringify(st),raw);
  return {tag,error:found,simulated_input_unchanged:true,layer_commit:0};
}
const oldInsertError='装方需要托盘上位及四爪开在装料角';
const oldRollError='上位仅允许 F/B 50°↔0°装卸轨迹';
const oldGripError='托盘上位只允许 F/B 零位交接，R/L 必须张开停在50°';
const denials=[
 expectRejected('original insert with candidate fixed B0 and F/R/L65',model(fixed),{type:'insert'},oldInsertError),
 expectRejected('hypothetical actual tray stable and hands absent; original F65→0 stage',model(fixed,true),{type:'empty-roll',end:{F:0}},oldRollError),
 expectRejected('hypothetically move R/L to legacy50 only: old still rejects F65',model({...fixed,R:50,L:50},true),{type:'empty-roll',end:{F:0}},oldRollError),
 expectRejected('hypothetical F already at zero: original tray grip still rejects R/L65',model({...fixed,F:0},true),{type:'grip',arms:['B','F'],closed:true},oldGripError),
];
let affirm = old.initial();
for (const k of [{type:'index-keys',in:true},{type:'insert'},{type:'empty-roll',end:{F:0,B:0}},{type:'grip',arms:['B','F'],closed:true},{type:'index-keys',in:false},{type:'tray',drop:40.8}]) affirm=old.advance(affirm,k);
assert.equal(affirm.drop,40.8);
assert.equal(affirm.seq,0);
const candidate = model(fixed,true);
const syntheticCompile = old.engine(()=>({})).compileMove(candidate,{move:'U',seq:0,actionId:'offline-high-tray'});
assert.equal(syntheticCompile.ok,false);
assert.equal(syntheticCompile.error,'上一段未回到四爪工作基准，不能续编');
assert.deepEqual(syntheticCompile.context,candidate);
assert.equal(syntheticCompile.events.length,0);
process.stdout.write(JSON.stringify({
 disposition:'HOLD before any actuator and before any layer',
 robot:'three existing EV3 route candidate; R,L independent and F driven, B physically fixed but still grips',
 report_digests:Object.fromEntries(pins.map(([id,rel,digest])=>[id,{path:rel,sha256:digest}])),
 evidence:{
   manual_polyline_nominal_mm:tray.model_path,
   original_high_deck_Y_mm:tray.native_common_three_deck_y,
   ideal_cube_bottom_at_four_stations_Y_mm:tray.cube_bottom_Y,
   ideal_support_margin_middle_mm:tray.centered_middle_original_32524_alone.signed_interior_margin_at_center_mm,
   ideal_support_margin_three_mm:tray.centered_three_decks_alone.signed_interior_margin_at_center_mm,
   F65_to_0_clearance_to_nominal_cube_only_mm:loading.FReturnAtNominalCenter.cubeVsFContinuousAllAngleMargin_mm,
   F65_to_0_machine_snapshots:loading.FReturnAtNominalCenter.otherHardwareSamples.length,
   F_B_grip_samples:loading.aboveTrayFAndBClosureGeometrySamplesOnly.length,
   tray_support_observed_in_actual_machine:false, actual_hands_and_aids_clear_receipt:false,
   empirical_hub_fixture_and_holding_evidence:false
 },
 first_real_hold:'SEATED tray must independently support actual cube and hands/aids must be completely clear; real dual high keys and B0/index-lock separately known. No such receipt in the frozen inputs.',
 after_that_original_runtime_hold:'F65 to zero is not a legal legacy high-tray stage. Geometric replay cannot substitute for updating and validating a new protocol, which is not done here.',
 legacy_runtime_negative:denials,
 legacy_nominal_control_counterexample:{scope:'OLD ALL50, NOT THE FIXED B0 ROUTE OR ACTUAL MACHINE',toy_logic_lowered:affirm.drop,
    confirms_that_loaded_closed_and_keys_are_nominal_flags_without_independent_force_or_clearance:true},
 solver_from_actual_candidate_snapshot:{success:syntheticCompile.ok,error:syntheticCompile.error,events:syntheticCompile.events.length},
 future_after_valid_start:'Before removing either 32054 or lowering tray, both F and B must demonstrably take real weight continuously while tray remains retained; B true stop/anti-extraction and reaction torques both signs separate. This cannot be inferred from sampled tire geometry or command state.',
 external_support_during_solve_allowed:false, hardware_commands_issued:0, physical_layers_committed:0
},null,2)+'\n');
