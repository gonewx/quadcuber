 /* Independent shaft-fault branch: precomputed original keyframes only. */
 const shaftPictures=data.shaftFault.samples;
 let shaftIndex=null;
 const shaftPanel=$('shaft-panel'), shaftOpen=$('inspect-shaft-fault');
 function updateAxle(){
  const active=shaftIndex!==null;
  shaftPanel.hidden=!active;
  shaftOpen.disabled=active||Boolean(gate.snapshot().fault);
  $('shaft-next').disabled=!active||shaftIndex===shaftPictures.length-1;
  if(!active)return;
  const f=shaftPictures[shaftIndex];
  S.disabled=true;S.value='';D.disabled=false;
  bad.disabled=true;$('prev').disabled=true;$('next').disabled=true;
  ack.hidden=true;ack.disabled=true;
  stage.dataset.sample=f.id;stage.dataset.fault='shaft-latched';
  $('model-title').textContent='独立脱轴故障 · '+f.label;
  $('pose-line').textContent='仅3708沿 +Y，其他49件固定；没有真实驱动。';
  const badge=$('status-badge');
  badge.textContent='无正止退 · HOLD';
  badge.classList.toggle('reject',true);
  $('sample-note').textContent=f.note;
  $('model-stats').textContent='50个原厂实体 · 紫色仅标单根被试轴';
  $('source-note').textContent='外置50同版、初始双翼闭位；轴 X40/Z16。225个刚体样点。';
  $('source-hash').textContent='原生摆位块 SHA-256：'+f.poseSha256;
  feedback.textContent='红态 '+(shaftIndex+1)+' / 5。逐站检视，不能作为装配或生产退出。';
  draw();
 }
 shaftOpen.onclick=()=>{
  if(shaftIndex!==null||gate.snapshot().fault)return;
  shaftIndex=0;updateAxle();
 };
 $('shaft-next').onclick=()=>{
  if(shaftIndex===null||shaftIndex>=shaftPictures.length-1)return;
  const expected=shaftPictures[shaftIndex];
  if(stage.dataset.ready!=='true'||stage.dataset.root!==expected.root||stage.dataset.poseSha256!==expected.poseSha256){
   feedback.textContent='当前原生网格尚未载入，不推进下一站。';return;
  }
  ++shaftIndex;updateAxle();
 };
 $('exit-shaft-fault').onclick=()=>{
  if(shaftIndex===null)return;
  shaftIndex=null;
  // Never return to a zero-gap station or a guessed angle. The only
  // candidate is the previous explicit normal snapshot from the base gate.
  const previous=gate.snapshot().lastNormal;
  if(previous&&slot(previous)>=0){
   const result=gate.select(previous);
   if(result.code==='STATIC_EVIDENCE_SHOWN'){
    ui(result);feedback.textContent='已退出红态，返回此前同版正常取证，不复位机器。';return;
   }
  }
  // The report started in fault, or only reviewed a hard stop. No green
  // scene or stale red canvas is allowed to substitute for a prior view.
  clearNormalInspection();
  feedback.textContent='已退出红态；此前没选过同版正常证据，保持空白。';
 };
 function clearNormalInspection(){
  ++ticket;
  if(current)destroyGroup(current);
  current=null;bound=null;
  paint();busy=false;
  for(const key of ['sample','root','poseSha256','vertices'])delete stage.dataset[key];
  stage.dataset.ready='false';stage.dataset.drawnTriangles='0';stage.dataset.fault='clear';
  S.disabled=false;S.value='';D.disabled=true;
  $('prev').disabled=true;$('next').disabled=true;bad.disabled=false;ack.hidden=true;ack.disabled=true;
  updateAxle();
  $('model-title').textContent='选择一个检查点';
  $('pose-line').textContent='无最近正常取证';
  $('sample-note').textContent='';$('source-note').textContent='';$('source-hash').textContent='';$('model-stats').textContent='';
  $('status-badge').textContent='未放行';$('status-badge').classList.toggle('reject',false);
  announce('先选一个检查点。');
 }
