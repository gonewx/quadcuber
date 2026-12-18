'use strict';
// Read-only companion: no additions to route-debug, a viewer, or the mechanical command path.
const assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path');
const {createHash}=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {gunzipSync}=require('node:zlib');
const prefix='mechanical/experiments/three-way/stock-technic/';
const cliSha='ad587eaab2cfdfdb0e25c9d4ce5858fbb5d7c6a130db0c4e0f499f095eed4c84';
const baselineSha='07faa392edc3b3013692f7a621098f2a81a79915d7f9faac787a805db3962eb9';
const pinned=[
 ['four-compact-rail','four-arm/11478-compact-two-height-rail/report.json','286d6b886e4e484d737645c29ad14118f0a8e0b6f6bee1a95e9d92030be4b7fa'],
 ['four-open-bed','four-arm/11478-open-seat-keeper/report.json','120cd8ba3ff9a685c1086340ed75ce8974ab7f29975f0246d789932f03a1e9d5'],
 ['table-low61-opposed','turntable/independent-61-opposed-stock-base/witness.json','a537dfe0b7f53263ba7e4da5a1ef3ad93e14c51386ab6b4ddd9e971ecbb3ccb5'],
 ['table-74-a-slot','turntable/independent-74-A-native-input-slot/witness.json','2a1646fe449556604a8330478b8d62636a0a3a3aedd50cf149c5bb46639a0e6b'],
 ['palm-moving-cage','in-hand/palm-g2-candidate-moving-cage/witness.json','c61e69585db53a7804f3f47fc87e28dc3f29375d1bef0e816dacf7e6d23f6a16'],
];
const HOLD={status:'HOLD',commandsIssued:0,physicalFaceletsCommitted:0,installedLiveScanPresent:false};
const sha=x=>createHash('sha256').update(x).digest('hex');
const fail=(code,rel='')=>{throw Error(rel?code+': '+rel:code);};
function read(root,rel,digest,code){
 let raw;
 try{
  const target=fs.realpathSync(path.resolve(root,rel)), r=path.relative(root,target);
  if(path.isAbsolute(r)||r==='..'||r.startsWith('..'+path.sep))fail(code,rel);
  raw=fs.readFileSync(target);
 }catch{fail(code,rel);}
 if(sha(raw)!==digest)fail(code,rel);
 return raw;
}
const round=n=>Number(n.toFixed(6));
function attach(root){
 const a=pinned.map(([id,rel,digest])=>{
  const repoPath=prefix+rel;
  const value=JSON.parse(read(root,repoPath,digest,'STATIC_SOURCE_IDENTITY_FAILED'));
  const meta={id,repoPath,sha256:digest,bindsAnyRouteIndex:false,motionKey:null,nextKey:null,physicalAcceptance:false};
  return {meta,value};
 });
 const [rail,bed,t61,t74,palm]=a.map(x=>x.value);
 const rt=Object.values(rail.paths).map(x=>x.parallel_separate_configuration_flat_6536_contact);
 assert(rail.high_and_low_are_distinct_station_coefficients_not_an_executable_switch&&rail.no_loaded_turn_no_independent_capture_interlock);
 assert.equal(rail.actual_hardware_commands,0);
 const bs=Object.values(bed.two_independent_fixed_station_constructions);
 assert.equal(bed.prior_two_height_short_rail_sha,a[0].meta.sha256);
 assert.equal(bed.hardware_commands,0);
 assert.equal(bed.positive_rotor_permission,false);
 assert(bs.length===2&&bs.every(v=>v.vertical_swept_bound.separating_lower_bound_mm===0));
 // An empty collision list in this named negative case means the false closure succeeds in CAD.
 const falseClose=bs.every(v=>Array.isArray(v.independent_longer_rocker_with_captive_latch_candidates.geometric_counterexample_keeper_and_both_real_bolts_can_close_without_any_tray_present)&&v.independent_longer_rocker_with_captive_latch_candidates.geometric_counterexample_keeper_and_both_real_bolts_can_close_without_any_tray_present.length===0);
 assert(falseClose);
 assert(t61.nominalOpposedFortyOn61&&t61.noClampingTest&&!t61.physical&&t61.rightUnchanged);
 assert(t74.source74NoLegacyMotorOrCarrier&&!t74.physicalAcceptance&&!t74.poweredRelease);
 assert.equal(t74.same74ExistingSleeveGeometry.realInputOnAnySleeve,false);
 assert(palm.staticG2Variant===false&&palm.entireExistingWristIncludedInScan===false&&palm.lateralAxleCapture===false&&palm.physicalAcceptance===false&&palm.realKinematicTransfer===false);
 return [
  {...a[0].meta,checkedRailPlanesV:rt.map(v=>v.shaft_line_V),towerAndSpacerBySetup:rt.map(v=>[v.edge_fixing_parts.towers,v.edge_fixing_parts.compressive_spacers]),scope:'V68/V80 各用不同固定塔和隔套；不是带载换高度或已有回托。'},
  {...a[1].meta,checkedDockPlanesV:bs.map(v=>v.fixed_bed_dock_V_plane),nominalFootPatchMm2:round(bs[0].actual_true_native_compression_chain_patch_area_mm2['tray-to-land+8']),lowerBoundAtIntendedContactMm:0,emptyTrayStillCanCloseBothKeepers:falseClose,scope:'同静止翼原厂开床去掉贯体轴要求；实测两侧分别到位/承力是独立的，闭扣不能证明存在托盘。'},
  {...a[2].meta,newLeftInstanceCount:Object.keys(t61.stockPlacements).length,originalRotatingParts:30,leftOnlyIdealYawSeparatingBoundMm:round(t61.leftVsMoving30ContinuousAxisAlone[0]),scope:'低61的对置固定支架；仅左新增对原杯30件的名义绕转分离。无带载夹持、独立保持、交接或239可用动作。'},
  {...a[3].meta,same74NominalSleeveUpYmm:t74.same74ExistingSleeveGeometry.nominalSynchronousYUpAndDownDegreeOfFreedomOnlyMm,same74HasRealAInput:false,singleSlotPositionContextsExamined:Object.keys(t74.one41665CandidateForEachRealContactPair).length,scope:'独立74没有同版A输入、机械先径向后升套、正向拉回；旧600不借。'},
  {...a[4].meta,virtualMovingPieces:palm.movingPartCountIncluding12OriginalColumnsAndTwoRings,virtualStations:palm.numberOfSamples,lateralCaptureProved:false,checksFullWrist:false,virtualLostFootprintZShiftMm:Object.keys(palm.independent_bundle_support_loss_virtual).map(Number),scope:'32件虚移−24 mm仅对独立G2局部；四柱不一定随笼联动，不能先撤或合并接管。'}
 ];
}
const gate=(id,normalStates,faultRecords)=>({id,normalStates,missingNormalStateRecords:normalStates.length,minSameSourceDirectedIntervals:normalStates.length-1,faultRecords,sampledEndpointsAlonePass:false});
const noSide=['左或对应第一侧未真实接重/锁止，不撤原支承、不转动','右或对应第二侧未真实接重/锁止，不撤原支承、不转动'];
const gates={
 fourArm:gate('real_F_B_custody_before_tray_drop',
  ['同版四翼、真托仍支承；F/B接触面的轴、层别、俯仰与托导向可追踪','F及B分别接管且原托仍同时保持，不能用夹头闭标记当受力','同步同轴降托到真实止位，方及F/B未丢保持，证层与方不动'],
  ['原生空床双扣闭合，无托盘必须拒绝。',...noSide]),
 tableA:gate('cup_supported_before_dual_clamp',
  ['方真实落座在同一杯；盘停，左右夹都开并有独立保持','同版双侧进给首次同时正确接触，旧杯仍持方，独立记录两侧','夹压真实保持并可证原杯所需的初始交接；无层转'],
  noSide),
 tableB:gate('open_locked_before_loaded_yaw',
  ['同一杯真实承重、B停、左/右各有真开位保持','同版在两夹开时绕Y进入可检的中间姿态；方中心、方体与杯同动，无相对滑','到实测终位时两夹仍开锁、杯独立保持，真实方体角而非只有马达角'],
  noSide),
 palmA:gate('palm_U_custody_first',
  ['同版四柱真实保持，原掌U套口未接触','真实U套只接目标层，下两层回力已建立，原保持未丢','确认动作前保持和反扭矩路径、层位及轴正反；未证不转'],
  noSide),
 palmB:gate('palm_Z_custody_first',
  ['四柱仍真实托住，两侧杯在同版触前位置','Z两杯分别接重、四柱仍持，驱动及笼的左右防逃可读','通过实际保持后，13件原柱或规定的同版新笼才退到经证位置；方未滑'],
  noSide)
};
function first600(root,files,name,state){
 const pin=files[name];
 const t=JSON.parse(gunzipSync(read(root,pin.path,pin.sha256,'LEGACY_TRACE_IDENTITY_FAILED'),{maxOutputLength:25_000_000}));
 assert(t.stages[0]?.seq===0&&t.algorithm.moves[0]===state);
 return t.stages[0];
}
function routeMath(root){
 const here=fs.realpathSync(__dirname);
 read(here,'route-debug.cjs',cliSha,'ORIGINAL_ROUTE_TOOL_IDENTITY_FAILED');
 const base=JSON.parse(read(here,'baseline.json',baselineSha,'ORIGINAL_ROUTE_TOOL_IDENTITY_FAILED'));
 const run=spawnSync(process.execPath,[path.join(here,'route-debug.cjs'),'--repo',root],{encoding:'utf8',timeout:30000,maxBuffer:1024*1024});
 if(run.status!==0)fail('ORIGINAL_ROUTE_REPLAY_HOLD',String(run.stderr).trim());
 const r=JSON.parse(run.stdout);
 assert.deepEqual(r.physical,HOLD);
 assert.equal(r.inputNegative.flippedEdgeRejected,true);
 const [a,b]=r.cases;
 assert(r.cases.length===2&&a.id==='legal-a'&&b.id==='legal-b'&&a.inputFaceletSha256!==b.inputFaceletSha256);
 const pairs=[];
 for(const [i,c] of r.cases.entries()){
  assert(c.moves.length===22&&c.moves[0]===(i?'R2':"U'")&&c.oracleReplay&&c.solverReplay&&c.firstUnpermittedLogicalIndex===0);
  const old600=first600(root,base.files,i?'traceB':'traceA',c.moves[0]);
  for(const [variant,v] of Object.entries(c.variants)){
   assert(v.plannedOnly&&v.viewerCanExecuteRequestedMove===false&&v.integrationBlocker.at==='before-first-step');
   const n=v.nominal;
   let g, later;
   if(variant==='fourArm'){
    g=gates.fourArm;
    later={legacyVariant:n.sourceVariant,wholeFlip:n.flips.map(f=>({axis:f.axis,signedDeg:90*f.signedQuarter})),
      physicalRequestedHead:{arm:n.layer.arm,worldFace:n.layer.worldFace,signedDeg:90*n.layer.signedQuarter},
      fixedBRemappingCannotBeInferred:true};
   }else if(variant==='turntable'){
    assert.equal(n.firstMissingLoadedStage.name,old600.name);
    g=i?gates.tableB:gates.tableA;
    later={legacyVariant:n.sourceVariant,laterDLayer:n.firstCandidateLayer,
      ...(i?{loadedWholeYawYDeg:old600.lastPose.model.yaw-old600.firstPose.model.yaw}
           :{nominalOldCloseQ:[old600.firstPose.model.q,old600.lastPose.model.q]})};
   }else if(variant==='inHand'){
    g=i?gates.palmB:gates.palmA;
    later={legacyVariant:n.sourceVariant,flips:n.flips,layer:n.layer};
   }else fail('UNEXPECTED_ROUTE_VARIANT',variant);
   pairs.push({case:c.id,variant,firstMove:c.moves[0],firstLogicalIndex:0,originalIntegrationBlocker:v.integrationBlocker.code,
    earliestNamedGate:g,firstMotorOrStickerAllowed:false,laterLegacyOnly:later});
  }
 }
 assert.equal(pairs.length,6);
 return {r,pairs};
}
function main(){
 const args=process.argv.slice(2), [k1,v1,k2,v2]=args;
 if(args.length!==4||k1!=='--route-repo'||k2!=='--static-repo'||!v1||!v2)fail('USAGE: --route-repo FROZEN --static-repo CURRENT');
 const staticCAD=attach(fs.realpathSync(v2));
 const {r,pairs}=routeMath(fs.realpathSync(v1));
 process.stdout.write(JSON.stringify({schema:'quadcuber-route-static-appendix/v1',
  staticSourceSnapshot:'7f099c287a540c5c4634096fe41a654ce7b75171',
  physical:HOLD,routeUnchanged:r,staticCAD,gapAtFirstLogicalIndex:{
   sameRevisionDynamicBindingsPresent:0,
   scope:'每案每输入的三类数据位与两个有序区间是首门证据下限，不是独立CAD测试数、连续清扫证书或可插帧指令。共享证据不可相加；某些同位状态只有独立受力/故障数据的变化。',
   neededForAll:['同一整机源哈希、固定及随动实例ID和绝对矩阵、关节/方坐标与符号',
    '每个真实有序区间的物理或可追溯曲线及扫掠界，不能从两端插出','接触、负载、开锁/闭锁独立读回和单侧故障拒绝',
    '整方转向保持54格置换不变；层转只在确认后更新目标层，另有物理扫描'],
   pairs
  },viewerChanged:false,interpolationAllowed:false},null,2)+'\n');
}
try{main();}catch(e){
 process.stderr.write(String(e.message)+'\n');
 process.stdout.write(JSON.stringify({physical:HOLD,error:String(e.message)},null,2)+'\n');
 process.exitCode=3;
}
