 /* Native renderer above remains print-only until an exact evidence key is accepted. */
 const frozen=data.reviewEntries;
 const gate=External50PoseGate.create(frozen);
 const rows=new Map(frozen.map(row=>[row.pose,row]));
 const normal=frozen.filter(row=>row.role!=='fault');
 const faultRow=frozen.find(row=>row.role==='fault');
 const samples=data.families[0].variants[0].samples;
 function slot(row){return samples.findIndex(f=>f.id===row.pose&&f.root===row.root&&f.poseSha256===row.poseSHA256&&f.role===row.role&&f.revision===row.revision);}
 if(samples.length!==rows.size||[...rows.values()].some(row=>slot(row)<0))throw Error('Evidence keys and native model do not match.');
 function options(){
  S.replaceChildren(new Option('请选择一个原厂取证姿态',''),...normal.map(row=>new Option(samples[slot(row)].label,row.pose)));
 }
 const feedback=$('evidence-feedback'),bad=$('inspect-fault'),ack=$('acknowledge-fault');
 function ui(response){
  const result=response.state,k0=normal.findIndex(row=>row.pose===result.shown?.pose);
  S.value=result.fault?'':result.shown?.pose??'';
  S.disabled=Boolean(result.fault);
  D.disabled=!result.shown;
  $('prev').disabled=Boolean(result.fault)||k0<=0;
  $('next').disabled=Boolean(result.fault)||k0<0||k0===normal.length-1;
  bad.disabled=Boolean(result.fault);
  ack.hidden=!result.fault;
  ack.disabled=!result.fault;
  if(!result.shown)return;
  k=slot(result.shown);
  const f=currentState().sample;
  stage.dataset.sample=f.id;stage.dataset.fault=result.fault?'latched':'clear';
  $('model-title').textContent='外置50原厂退出试件 · '+f.label;
  $('pose-line').textContent='固定34件 + 活动16件 · 未放行';
  const badge=$('status-badge');
  badge.textContent=result.fault?'CAD 硬碰 · HOLD':f.role==='hard_stop'?'零余量 · HOLD':'取证姿态 · HOLD';
  badge.classList.toggle('reject',Boolean(result.fault||f.role==='hard_stop'));
  $('sample-note').textContent=f.note;
  $('model-stats').textContent='50 个原厂零件实例 · 无魔方、马达或整机';
  $('source-note').textContent='同版冻结来源：活动16 '+f.revision+'；本姿型 '+f.root+'。';
  $('source-hash').textContent='原始摆位块 SHA-256：'+f.poseSha256+'；原厂依赖单列。';
  draw();
 }
 function setNote(code){
  feedback.textContent=({
   NO_EXACT_KEY:'无匹配原始姿态，未切换。',
   FAULT_REQUIRES_INSPECTION:'红态只可从独立故障入口查看，未切换。',
   FAULT_LATCHED:'红态已锁存，普通导航不能覆盖该取证图。',
   FAULT_EVIDENCE_SHOWN:'只查看硬碰证据；没有驱动、修复或下一动作。',
   RESET_REJECTED:'尚无此前已选择的同版正常证据；保留红态。',
   RESET_TO_PREVIOUS_INSPECTION:'回到此前选过的最后一个同版正常姿态；只退出页面故障查看。',
   STATIC_HARD_STOP:'此姿态零余量；不能当作已退出。',
   STATIC_EVIDENCE_SHOWN:'已选择原厂冻结姿态。各检查点无连续动画。'
  })[code]??'未改变取证姿态。';
 }
 function apply(r){
  setNote(r.code);
  if(['FAULT_EVIDENCE_SHOWN','RESET_TO_PREVIOUS_INSPECTION','STATIC_EVIDENCE_SHOWN','STATIC_HARD_STOP'].includes(r.code))ui(r);
  else S.value=gate.snapshot().fault?'':gate.snapshot().shown?.pose??'';
 }
 function exact(key,diagnostic=false){const saved=rows.get(key);apply(gate.select(saved&&slot(saved)>=0?saved:null,diagnostic));}
 options();
 S.addEventListener('change',()=>exact(S.value));
 function page(by){
  const s=gate.snapshot(),index=normal.findIndex(row=>row.pose===s.shown?.pose);
  if(s.fault){setNote('FAULT_LATCHED');return;}
  if(index>=0&&normal[index+by])exact(normal[index+by].pose);
 }
 $('prev').onclick=()=>page(-1);
 $('next').onclick=()=>page(1);
 bad.onclick=()=>exact(faultRow.pose,true);
 ack.onclick=()=>apply(gate.acknowledge(gate.snapshot().lastNormal));
 for(const id of ['missing-b','missing-d'])$(id).onclick=()=>{
  feedback.textContent='无同版 B/D 执行姿态，未切换，也不使用旧版候选。';
 };
 ui({state:gate.snapshot()});
