'use strict';
// Standalone synthetic examples. Never imports v0/v1, actuates or accepts live logs.
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const fs=require('node:fs'), path=require('node:path');
const published='6355660c9ac522601f246b16bd1cc6e07ef62844';
const routePath='mechanical/experiments/three-way/stock-technic/acceptance-route-debug/route-debug.cjs';
const pinnedRoute='ad587eaab2cfdfdb0e25c9d4ce5858fbb5d7c6a130db0c4e0f499f095eed4c84';
const physical=()=>({status:'HOLD',commands:0,stickersCommitted:0});
const contracts={
 'fourFB-before-tray':{
  canExampleRelease:true,
  sourceScope:'旧四臂F/B尚在原高托上接管、降托前；不代表11478已装、固定B会动或已经降托',
  optical:{datum:'同一底架坐标：原托高位实面、方心、层缝与F/B实际抓带；首步不转层',
   noSlip:'两轮为正确带位且方位稳定；分辨误咬邻层、悬空和双钥假接重'},
  mechanical:{trayLoad:'卸载前原托实测支反力来源和方向',
   holdF:'F 独立承托/抗滑下界，按已批准载荷与力向',holdB:'B 独立承托/抗滑下界，按已批准载荷与力向',
   holdPair:'合成载荷平衡和持续接管的原始依据；由独立F、B读值及载荷需求核算，不重复计入第二个传感源',
   lock:'原高托正止和B真零双向工作锁的实体读回，不以钥到位代替；之后才可考虑释放'}
 },
 'cup-close-on-seat':{
  canExampleRelease:false,
  sourceScope:'600的第0段合夹；杯始终承重，没有提升、翻方或放杯；不能作为239证据',
  optical:{seated:'实际方在杯座稳定，杯角不动',jawPath:'左右爪分别接到指定保持带，不掀方或夹到将来D层'},
  mechanical:{cupLoad:'杯实际持续支反力',holdL:'左有效夹力/接触压力独立读回',holdR:'右有效夹力/接触压力独立读回',
   stop:'真实杯座与闭合止面，真实执行器已接合；限位不能用PWM代替'}
 },
 'cup-yaw-jaws-open':{
  canExampleRelease:false,
  sourceScope:'600的第0段已落杯后仅整方绕 Y；夹爪不接方，不推到239、X翻方或D层',
  optical:{yaw:'杯与方相对实际角的连续、有符号整方偏航；夹/方净空，两侧或盲区覆盖',
   rigid:'同一实际中心方向定义；只变空间朝向，内部54格不变，禁止错把底层跟转当整翻'},
  mechanical:{cupLoad:'杯真实持续承方，不靠可见接触角',openL:'左真开位保持，残余夹力上界须在开位限内',
   openR:'右真开位保持，不能拿左力代签',stop:'本段必须留在停位的止挡/开口保持实读，不要求活动杯全程顶在一个角限位'}
 },
 'palm-engage-U':{
  canExampleRelease:false,
  sourceScope:'旧单掌 A 顶U前的空动作见证窗，不执行U或撤中央柱，现16/16+24齿链不等于整掌',
  optical:{layers:'顶套只入世界U目标层，基准、缝与中央柱可见；下套不会跟目标一起动',
   pose:'方与掌不滑、顶/下套相对位置可见；未转层，未从动画读贴纸'},
  mechanical:{columnLoad:'中央柱在基准位置有真实支反力',
   upperSeat:'顶套真实在位/轴向保持；不靠马达角度',
   stop:'顶套输入防拔与下套实际锁定的实体见证'},
  qualification:{lowerReturnPlus:'下两层到同一掌架正向反扭的独立量测或预先批准的同版台架实证',
   lowerReturnMinus:'下两层到同一掌架负向反扭的独立量测或预先批准的同版台架实证'}
 },
 'palm-z-plus-handoff':{
  canExampleRelease:true,
  sourceScope:'旧单掌 B 的Z+双杯先接中央柱，还没有撤柱或翻方；不借桌面/第二只手',
  optical:{alignment:'两杯确在同掌中层，实方对掌基准无滑移，未绕Z或拧U',
   columnPose:'两杯接住前柱未降；看得到两侧和旧柱，停站驱动退出不等于两杯夹住'},
  mechanical:{columnLoad:'旧柱的承重和卸载实际时序',
   cupL:'左杯真实支反力与允许抗滑下界',cupR:'右杯独立支反力与允许抗滑下界',
   holdPair:'两杯分载合力能接住方，合计值不能冒充两个通道',
   stop:'各杯真实正锁/轴向止拔，反力回同一掌架'}
 }
};
const norm=o=>Object.keys(o??{}).sort().join('/');
const rootDefault=()=>path.resolve(__dirname,'../../../../..');
const minExample=1; // Unit-free and synthetic ONLY. It is not a hardware threshold.
const derived=new Set(['holdPair']);
function fixture(s){
 return {class:'synthetic-contract-fixture',caseId:s.caseId,action:s.action,nominalModel:s.nominalModel,
  epoch:'synthetic-one-epoch',windowMs:[100,110],releaseAtMs:s.canExampleRelease?112:null,
  releaseUncertaintyMs:s.canExampleRelease?1:null,
  observations:Object.fromEntries(Object.entries(s.observations).map(([k,f])=>[k,{
   status:'known',source:f==='optical'?'external-optics':f==='qualification'?'same-build-prior-torque-fixture':derived.has(k)?'computed-from-two-witnesses':'independent-'+k,
   rawId:s.caseId+'-'+s.action+'-'+k,epoch:'synthetic-one-epoch',spanMs:f==='qualification'?[75,85]:[97,113],timeErrorMs:1,
   signedReserve:1.05,valueError:.02
  }]))};
}
function review(s,r) {
 const fail=(reason,at=null)=>({reason,at,structurallyComplete:false,physical:physical()});
 if(r?.class!=='synthetic-contract-fixture'||r.caseId!==s.caseId||r.action!==s.action
    ||r.nominalModel!==s.nominalModel||r.epoch!=='synthetic-one-epoch') return fail('WRONG_SYNTHETIC_CONTEXT');
 if(norm(r.observations)!==norm(s.observations)) return fail('OBSERVATION_SET_INCOMPLETE');
 if(!s.canExampleRelease&&(r.releaseAtMs!==null||r.releaseUncertaintyMs!==null))return fail('RELEASE_NOT_IN_SCOPE');
 const [start,end]=Array.isArray(r.windowMs)?r.windowMs:[];
 if(!Number.isFinite(start)||!Number.isFinite(end)||end<=start)return fail('BAD_EVENT_WINDOW');
 const seen=new Set(), linkedSources=new Set(), optics=new Set();
 for(const [k,fam] of Object.entries(s.observations)){
  const o=r.observations[k];
  if(o?.status!=='known'||o.epoch!==r.epoch)return fail('OBSERVATION_UNAVAILABLE',k);
  if(!o.rawId||seen.has(o.rawId))return fail('RAW_REUSED',k);
  seen.add(o.rawId);
  if(fam==='optical')optics.add(o.source);
  if(fam==='mechanical'&&!derived.has(k)){
   if(!o.source||linkedSources.has(o.source))return fail('SOURCE_ID_NOT_INDEPENDENT',k);
   linkedSources.add(o.source);
  }
  if(derived.has(k)&&o.source!=='computed-from-two-witnesses')return fail('UNDECLARED_DERIVATION',k);
  const [a,b]=Array.isArray(o.spanMs)?o.spanMs:[], u=o.timeErrorMs;
  if(![a,b,u].every(Number.isFinite)||u<0||a+u>=b-u
    ||(fam==='qualification'?b+u>=start:a+u>start||b-u<end))
   return fail('WITNESS_WINDOW_NOT_GUARANTEED',k);
  const x=o.signedReserve,err=o.valueError;
  if(![x,err].every(Number.isFinite)||err<0||x-err<minExample)
   return fail('OUTSIDE_SYNTHETIC_BOUND',k);
 }
 if([...optics].some(x=>!x||linkedSources.has(x)))return fail('SOURCE_ID_NOT_INDEPENDENT');
 if(s.canExampleRelease&&(![r.releaseAtMs,r.releaseUncertaintyMs].every(Number.isFinite)
   ||r.releaseUncertaintyMs<0||r.releaseAtMs-r.releaseUncertaintyMs<=end))return fail('RELEASE_BEFORE_CONFIRMED_OVERLAP');
 return {reason:'STRUCTURE_ONLY_SYNTHETIC',structurallyComplete:true,physical:physical()};
}
function spec(t,c,variant,key){
 const route=c.variants[variant], content=contracts[key];
 const base=t.previews[variant].sourceVariant;
 return {caseId:c.id,firstMove:c.moves[0],variant,action:key,nominalModel:route.nominal.sourceVariant,
  nativePreview:base,viewerBlocker:route.integrationBlocker,
  firstNominalStage:route.nominal.firstMissingLoadedStage.name,
  sourceScope:content.sourceScope,canExampleRelease:content.canExampleRelease,roles:{
   optical:content.optical,mechanical:content.mechanical,priorQualification:content.qualification??{}
  },observations:Object.fromEntries(['optical','mechanical','qualification'].flatMap(f=>Object.keys(content[f]??{}).map(k=>[k,f])))};
}
const mutations=[
 ['F/B左侧仍有一点接触，但F安全方向余量下界低于条件','holdF',r=>r.observations.holdF.signedReserve=1.01],
 ['600 A闭合时杯卸载趋势；爪在位也不能补证','cupLoad',r=>r.observations.cupLoad.signedReserve=1.01],
 ['掌 A负向反扭未被观察，不能复制正向','lowerReturnMinus',r=>r.observations.lowerReturnMinus.status='not-observed'],
 ['F/B最后一个读回晚1合成毫秒，安全重叠不成立','holdB',r=>r.observations.holdB.spanMs[0]=100],
 ['600 B右开净空/残力接近上限，计误差不能确认开','openR',r=>r.observations.openR.signedReserve=1.01],
 ['掌B双杯读数齐但拟撤柱的最早时刻仍与确认边界重叠','release',r=>r.releaseAtMs=111]
];
async function run(repo=rootDefault()){
 const cli=path.join(repo,routePath);
 const digest=createHash('sha256').update(fs.readFileSync(cli)).digest('hex');
 assert.equal(digest,pinnedRoute,'6355660 route-debug.cjs SHA256 mismatch');
 const p=spawnSync(process.execPath,[cli,'--repo',repo],{encoding:'utf8',timeout:40000});
 if(p.status!==0)throw Error('ORIGINAL_ROUTE_DEBUG_HELD: '+p.stderr.trim());
 const t=JSON.parse(p.stdout);
 assert.equal(t.schema,'quadcuber-acceptance-route-debug/v1');
 assert.equal(t.sourceGitCommit,'6f6b52b1a4d39ecb976be3fc8dc1c243a546bb85');
 assert.deepEqual(t.physical,{status:'HOLD',commandsIssued:0,physicalFaceletsCommitted:0,installedLiveScanPresent:false});
 const [a,b]=t.cases;
 assert(a.id==='legal-a'&&b.id==='legal-b'&&a.moves[0]==="U'"&&b.moves[0]==='R2'
   &&[a,b].every(x=>x.firstUnpermittedLogicalIndex===0&&x.oracleReplay));
 assert.equal(a.variants.turntable.nominal.firstMissingLoadedStage.name,'close_on_cup');
 assert.equal(b.variants.turntable.nominal.firstMissingLoadedStage.name,'whole_yaw_y');
 assert.equal(a.variants.inHand.nominal.firstMissingLoadedStage.code,'STATION-EVIDENCE-MISSING');
 assert.equal(b.variants.inHand.nominal.firstMissingLoadedStage.code,'HANDOFF-ENDSTOP-DRIVE-MISSING');
 const list=[spec(t,a,'fourArm','fourFB-before-tray'),spec(t,a,'turntable','cup-close-on-seat'),
  spec(t,a,'inHand','palm-engage-U'),spec(t,b,'fourArm','fourFB-before-tray'),
  spec(t,b,'turntable','cup-yaw-jaws-open'),spec(t,b,'inHand','palm-z-plus-handoff')];
 const apply=(s,scenario,edit)=>{
  const r=fixture(s);if(edit)edit(r);
  return {caseId:s.caseId,variant:s.variant,scenario,...review(s,r)};
 };
 const syntheticPositive=list.map(s=>apply(s,'nominal synthetic complete',null));
 const syntheticNegative=list.map((s,i)=>apply(s,mutations[i][0],mutations[i][2]));
 syntheticNegative.push(apply(list[0],'F/B共用同一源ID但标签分别填写',r=>r.observations.holdB.source=r.observations.holdF.source));
 syntheticNegative.push(apply(list[5],'把左杯原始编号复用于右杯',r=>r.observations.cupR.rawId=r.observations.cupL.rawId));
 return {schema:'quadcuber-synthetic-prelayer-contract/v1',routeSource:published,physical:physical(),
  contracts:list,syntheticPositive,syntheticNegative};
}
module.exports={run,review,fixture};
if(require.main===module){
 const args=process.argv.slice(2);
 if(args.length!==0&&(args.length!==2||args[0]!=='--repo')){
  process.stderr.write('Usage: node contracts.cjs [--repo /checkout]\n');
  process.exitCode=2;
 }else run(args[1]).then(x=>process.stdout.write(JSON.stringify(x,null,2)+'\n')).catch(e=>{
  process.stderr.write(e.message+'\n');process.stdout.write(JSON.stringify({physical:physical(),error:e.message})+'\n');process.exitCode=2;
 });
}
