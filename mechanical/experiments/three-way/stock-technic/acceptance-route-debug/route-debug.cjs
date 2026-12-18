'use strict';
// Frozen offline diagnostics. No device, browser, v0/v1 import, or sticker commits.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {createHash}=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {gunzipSync}=require('node:zlib');
const pin=require('./baseline.json');
const physical=()=>({status:'HOLD',commandsIssued:0,physicalFaceletsCommitted:0,installedLiveScanPresent:false});
const sha=(blob)=>createHash('sha256').update(blob).digest('hex');
const presetPinsSha='07faa392edc3b3013692f7a621098f2a81a79915d7f9faac787a805db3962eb9';
const fail=(code,id='')=>{throw Error(id ? code+': '+id:code);};
function load(repo){
 const declaration=fs.readFileSync(path.join(__dirname,'baseline.json'));
 if(sha(declaration)!==presetPinsSha)fail('BASELINE_MANIFEST_MISMATCH');
 let root;
 try{root=fs.realpathSync(repo);}catch{fail('BASELINE_ROOT_UNAVAILABLE');}
 const sources={};
 for(const [key,entry] of Object.entries(pin.files)){
  let file,raw;
  try{file=fs.realpathSync(path.resolve(root,entry.path));}catch{fail('BASELINE_FILE_MISSING',entry.path);}
  const rel=path.relative(root,file);
  if(rel==='..'||rel.startsWith('..'+path.sep)||path.isAbsolute(rel))fail('BASELINE_FILE_OUTSIDE_REPO',entry.path);
  try{raw=fs.readFileSync(file);}catch{fail('BASELINE_FILE_UNREADABLE',entry.path);}
  if(sha(raw)!==entry.sha256)fail('BASELINE_FILE_DIGEST_MISMATCH',entry.path);
  sources[key]={file,raw};
 }
 return sources;
}
function oracle(file,cases){
 const code='import json,runpy,sys\no=runpy.run_path(sys.argv[1]); x=json.load(sys.stdin); print(json.dumps([o["apply"](c["state"],c["moves"]) for c in x]))';
 const run=spawnSync('python3',['-I','-B','-c',code,file],{input:JSON.stringify(cases),encoding:'utf8',timeout:10000});
 if(run.status!==0)fail('INDEPENDENT_ORACLE_UNAVAILABLE_OR_FAILED');
 return JSON.parse(run.stdout);
}
const layerQuarter=t=>t.endsWith("'")?-1:t.endsWith('2')?2:1;
const gap=(code,why,sourceKeys)=>({at:'before-first-step',code,why,sourceKeys});
const variant=(integrationBlocker,nominal)=>({plannedOnly:true,viewerCanExecuteRequestedMove:false,integrationBlocker,nominal});
function fourArm(F,move) {
 const r=F.compileMove(F.initial(),{seq:0,move,actionId:'offline-route-diagnostic'});
 assert.equal(r.ok,true,'four-arm frozen nominal path changed');
 const layer=r.steps.find(s=>s.type==='turn-layer'), event=r.events.find(s=>s.type==='layer_turn_complete');
 const grip=r.steps.findIndex(k=>k.type==='grip'&&k.command.closed&&k.command.arms.includes('F')&&k.command.arms.includes('B'));
 const drop=r.steps.findIndex(k=>k.type==='tray');
 assert(grip>=0&&grip<drop&&layer?.command.seq===0&&event?.scope==='digital');
 assert.equal(layer.before.faceMap[move[0]],event.worldFace);
 return variant(gap('NEW_HEAD_NOT_INTEGRATED_AND_CUSTODY_MISSING',
   '11478只有独立夹头；没有装回四翼的驱动、可达退让及双向保持。三驱固定B另在高托时缺B50→B0真驱动/定位与工作锁；不能用原四驱的同名B动作。',['checkpoint','fourPreview','fourLoad','gate']),{
   sourceVariant:'旧四臂 runtime（不是11478或固定B整机）',
   firstMissingLoadedStage:{index:grip,name:'F/B 接管，早于退托',requires:'原托真实承重、F/B独立实夹、真锁后才允许原托卸载',earlierAssumption:'原托已可装方；仅数字索引钥、插方及空回零'},
   firstTrayDropStageIndex:drop,
   flips:r.steps.slice(0,r.steps.indexOf(layer)).filter(s=>s.type==='whole-flip').map(s=>({axis:s.command.axis,signedQuarter:s.command.q})),
   layer:{worldFace:event.worldFace,arm:layer.command.arm,signedQuarter:layer.command.q}
 });
}
function turntable(Q,traceBuf,state,moves){
 const t=JSON.parse(gunzipSync(traceBuf,{maxOutputLength:25_000_000}));
 assert.equal(t.input.facelets,state);
 assert.deepEqual(t.algorithm.moves,moves);
 assert.deepEqual(t.physical,{release:false,actuatorOutput:false,observationsIngested:0,stickersCommitted:0});
 const first=t.stages[0], i=t.stages.findIndex(x=>x.name==='bottom_layer_turn'), d=t.stages[i];
 assert(first.seq===0&&i>0&&d.seq===0&&first.hardwareHoldReason);
 const orientation=Q.orientationFromQuaternion(d.firstPose.cube.quaternion);
 assert.equal(Q.logicalToWorld(moves[0][0],orientation),'D');
 const deckDeltaDeg=d.lastPose.joints.table-d.firstPose.joints.table;
 assert.equal(deckDeltaDeg,90*layerQuarter(moves[0]));
 return variant(gap('239_ACTUATION_AND_INDEPENDENT_OPEN_HOLD_MISSING',
   '239局部只核提销与等退。两侧独立保持开位和真实A联动未闭合，不能启动B换向、接重或D。600的D碰轴负例也不直接迁移到239。',['checkpoint','tablePreview','tableD','gate']),{
   sourceVariant:'600',modelScope:'固定离线轨迹（不是239）',traceStages:t.stages.length,
   firstMissingLoadedStage:{index:0,name:first.name,requires:first.hardwareHoldReason,earlierAssumption:'同版名义初态假设已经落杯，不是已读真实杯载荷'},
   firstCandidateLayer:{stageIndex:i,worldFace:'D',deckDeltaDeg},
   laterKnown600Blocker:'600的原杯件与3706硬碰，另有齿相及真实抗滑缺证；不能回填更早的张夹/承重'
 });
}
function palmPlan(P,move){
 const r=P.planMove({move}), layer=r.steps.find(x=>x.kind==='layer_turn_request');
 const e=P.engine.compileMove(P.engine.initial(),{seq:0,move,actionId:'offline-route-diagnostic'});
 const blocker=e.events.find(x=>x.type==='blocked');
 assert(r.completed===0&&r.mapFound===true&&blocker?.blocker.id===r.blocker.id&&layer);
 assert(!e.events.some(ev=>ev.type==='layer_turn_complete'));
 return variant(gap('PALM_DRIVE_NOT_CAPTIVE_AND_CUSTODY_MISSING',
   '16/16+24只绑定局部齿条和独立轴孔对照，主动输入止拔、静架及中心柱→双杯实体承托均缺；未做整掌转层。',['checkpoint','palmPreview','palmLoad','gate']),{
   sourceVariant:'旧同掌数学/名义动作映射（不是16/16+24整掌）',
   firstMissingLoadedStage:{index:null,code:r.blocker.id,name:r.blocker.place,requires:r.blocker.reason,earlierAssumption:'中央四柱作为保留的名义承托，不是实测'},
   flips:Array.from(r.flips),layer:{worldFace:layer.worldFace,degrees:layer.degrees}
 });
}
function previews(S){
 const json=k=>JSON.parse(S[k].raw);
 const f=json('fourCpu'), t=json('tableCpu'), p=json('palmCpu');
 const reject=f.frames.find(x=>x.status==='REJECT')?.key;
 assert(reject&&f.fiveSourcePositionsOnly&&f.unverifiedControlsDisabled&&!f.actualWebGL&&!f.physicalCubeScanned);
 assert(t.guardedActionsDisabled&&t.noBrowser&&t.noHardware&&!t.completeSolution);
 assert(!p.integratedPalmPresent&&!p.browserExecuted&&!p.hardwareExecuted);
 return {
  fourArm:{sourceVariant:'11478 十件薄夹头',nativePositions:f.frames.length,cpuInstanceChecks:f.knownPoseInstanceChecks,
   liveRun:false,mouseWebGLFreshlyVerified:false,rejectedPose:reject,
   boundary:'闭/开/退离是独立位姿。开8 mm滚45°是红色拒证，不能拼成装好的四翼。',sourceKey:'fourCpu'},
  turntable:{sourceVariant:'239',nativePositions:t.authored.length,cpuInstanceChecks:t.trueMatrixSlotComparisons,
   liveRun:false,mouseWebGLFreshlyVerified:false,
   boundary:'四枚2780提销 +8 mm 后X/Z等退的限定样点；A、开位/失电保持、夹方和D均无执行。',sourceKey:'tableCpu'},
  inHand:{sourceVariant:'16/16+24 齿条',nativePositions:p.frames.length,cpuInstanceChecks:p.actualCPUPartMatrixChecks,
   liveRun:false,mouseWebGLFreshlyVerified:false,
   boundary:'齿面48 mm逐点；轴孔静对照不构成同一驱动/掌架，正止拔、承托和换掌都没有。',sourceKey:'palmCpu'}
 };
}
async function report(repo){
 const S=load(repo);
 const Q=require(S.core.file);
 const F=require(S.fourRuntime.file).engine(()=>({}));
 const context=vm.createContext({QUADCUBER_3D:{register(){}}},{codeGeneration:{strings:false,wasm:false}});
 vm.runInContext(S.palmRuntime.raw.toString('utf8'),context,{timeout:2000,filename:'frozen/in-hand/model.js'});
 const P=context.QC_IN_HAND;
 const frames=previews(S);
 const base=await Promise.all(['a','b'].map(async key=>{
   const raw=S[key].raw;
   assert.equal(raw.length,55);
   assert.equal(raw[54],10);
   const state=raw.subarray(0,54).toString('ascii');
   assert.match(state,/^[URFDLB]{54}$/);
   assert(Q.validateState(state).valid&&state!==Q.SOLVED);
   return {id:'legal-'+key,state,moves:await Q.solve(state),key};
 }));
 assert.notEqual(base[0].state,base[1].state);
 const observed=oracle(S.oracle.file,base);
 const cases=base.map((c,i)=>{
  assert(c.moves.length>0&&Q.applyMoves(c.state,c.moves)===Q.SOLVED&&observed[i]===Q.SOLVED);
  return {id:c.id,inputFaceletSha256:sha(c.state),moves:c.moves,solverReplay:true,oracleReplay:true,
   firstUnpermittedLogicalIndex:0,variants:{
    fourArm:fourArm(F,c.moves[0]),turntable:turntable(Q,S[c.key==='a'?'traceA':'traceB'].raw,c.state,c.moves),
    inHand:palmPlan(P,c.moves[0])
   }};
 });
 const flippedEdgeRejected=!Q.validateState(S.flipped.raw.toString('ascii').trim()).valid;
 assert(flippedEdgeRejected);
 return {schema:'quadcuber-acceptance-route-debug/v1',sourceGitCommit:pin.sourceGitCommit,
  physical:physical(),inputNegative:{flippedEdgeRejected},previews:frames,cases,
  sources:Object.fromEntries(Object.entries(pin.files).map(([k,v])=>[k,v.path]))};
}
function md(r){
 const t=['# 两套54格 × 三案：已知首个断点（HOLD）','',
 '冻结来源：'+r.sourceGitCommit+'。独立数学复演，不发命令，不改变实物面片；没有接入真实首扫。','',
 '| 数学输入 | 步数 | 求解序列（仅数学） |','|---|---:|---|'];
 for(const c of r.cases)t.push('| '+c.id.slice(-1).toUpperCase()+'（'+c.id+'） | '+c.moves.length+' | `'+c.moves.join(' ')+'` |');
 t.push('','| 输入 | 方案（最新3D） | 首步 | 仅名义需求 | 最早不可放行 |','|---|---|---|---|---|');
 const label={fourArm:'四臂',turntable:'单臂＋转台',inHand:'单掌'};
 for(const c of r.cases)for(const [id,v] of Object.entries(c.variants)){
  const n=v.nominal,p=r.previews[id];
  const names={close_on_cup:'原杯承托时双夹收拢',whole_yaw_y:'原杯带方绕Y、两夹全退'};
  const actuator=id==='fourArm'
   ? ((n.flips.length?'先整翻 '+n.flips.map(f=>f.axis+f.signedQuarter).join(',')+'，':'')+'物理 '+n.layer.arm+' 头 '+n.layer.signedQuarter+'×90°')
   : id==='turntable'?'600底杯 '+n.firstCandidateLayer.deckDeltaDeg+'°（阶段'+n.firstCandidateLayer.stageIndex+'）'
   : ((n.flips.length?'先 '+n.flips.join(',')+' 交接翻方，':'')+'世界U '+n.layer.degrees+'°');
  t.push('| '+[c.id,label[id]+' '+p.sourceVariant,c.moves[0],actuator+'；首缺：'+(names[n.firstMissingLoadedStage.name]??n.firstMissingLoadedStage.name),v.integrationBlocker.why].join(' | ')+' |');
 }
 t.push('','序号从0开始，名义需求不表示已发生或已清扫。三个3D的CPU样点分别为 '+Object.values(r.previews).map(x=>x.nativePositions).join('／')+'；局部页面不执行这些求解动作，未复验 WebGL/拖动。本报告不改 v0/v1。');
 return t.join('\n')+'\n';
}
async function main(){
 const args=process.argv.slice(2);
 let repo=path.resolve(__dirname,'../../../../..'), format='json';
 const seen=new Set();
 while(args.length){
  const key=args.shift(),value=args.shift();
  if(seen.has(key)||!value||value.startsWith('--'))fail('USAGE: [--repo PATH] [--format json|md]');
  seen.add(key);
  if(key==='--repo')repo=value;
  else if(key==='--format'&&['json','md'].includes(value))format=value;
  else fail('USAGE: [--repo PATH] [--format json|md]');
 }
 const result=await report(repo);
 process.stdout.write(format==='json'?JSON.stringify(result,null,2)+'\n':md(result));
}
if(require.main===module)main().catch(e=>{
 process.stderr.write(String(e.message)+'\n');
 process.stdout.write(JSON.stringify({physical:physical(),error:String(e.message)},null,2)+'\n');
 process.exitCode=2;
});
