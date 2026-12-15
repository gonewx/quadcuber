/* Live solve controls. Only verified mechanical events from core.step() change state. */
(() => {
'use strict';
document.addEventListener('DOMContentLoaded', () => {
  const $=id=>document.getElementById(id);
  const box=$('run-panel'), input=$('run-input'), output=$('run-result'), log=$('run-log');
  const viewport=window.QC_VIEWPORT, core=window.QuadCube3;
  if(!core||!viewport){output.textContent='离线求解或 WebGL 运行库未载入。';$('run-solve').disabled=$('run-random').disabled=true;return;}
  let run=null, snap=null, pending=null, playing=false, ticket=0, raf=0, tickAt=0, busy=false;
  const stateText=s=>typeof s==='string'?s.replace(/\s+/g,'').toUpperCase():'';
  function status(kind,text){
    output.textContent=text; output.dataset.state=kind; box.dataset.status=kind;
  }
  function setButtons(){
    const can=!!run&&!snap?.failed&&!snap?.done;
    $('run-solve').disabled=busy; $('run-random').disabled=busy;
    $('run-play').disabled=!can; $('run-step').disabled=!can||playing;
    $('run-play').textContent=playing?'暂停':'执行';
  }
  function report(s){
    snap=s; box.dataset.state=s?.state??''; box.dataset.completed=String(s?.completed??0);
    box.dataset.total=String(s?.total??0); box.dataset.done=String(!!s?.done);
    if(s?.state)$('run-final').textContent=s.state.match(/.{1,9}/g).join(' ');
  }
  function pause(){
    if(raf)cancelAnimationFrame(raf);
    raf=0;playing=false;tickAt=0;setButtons();
  }
  function reset(toDemo){
    ticket++;pause();run=snap=pending=null;busy=false;
    log.replaceChildren(); $('run-plan').textContent='';$('run-final').textContent='';
    delete box.dataset.initial;
    report(null);if(toDemo)viewport.resumeDemo();
    status('idle','等待输入。数字执行，不连接硬件。');setButtons();
  }
  function append(event,s){
    if(!event)return;
    const li=document.createElement('li');li.dataset.type=String(event.type??'');
    const label={approach:'机械动作',support_confirmed:'支撑确认',pose_confirmed:'姿态确认',
      layer_turn_complete:'转层完成',release:'撤爪 / 释放',home:'回位',blocked:'安全停止'}[event.type]??String(event.type);
    const part=event.frames?.at(-1);
    const contact=event.label??event.contact??part?.contact;
    const notes=[label, contact, event.reason??part?.warning].filter(x=>typeof x==='string'&&x);
    li.textContent=notes.join(' · ');li.dataset.seq=String(event.seq??'');
    if(event.type==='layer_turn_complete')li.dataset.state=s.state;
    log.appendChild(li);
  }
  async function prepare(){
    reset(true);
    const token=ticket,state=stateText(input.value);
    let checked;
    try{checked=core.validateState(state);}catch(e){checked={valid:false,reason:e.message};}
    if(!checked?.valid){status('invalid','输入无效：'+(checked?.reason??'需要合法的 54 个贴纸'));return;}
    const current=viewport.current();
    busy=true;status('preparing','正在从 54 个贴纸求解…');setButtons();
    try{
      const solution=await core.solve(state);
      if(token!==ticket)return;
      box.dataset.initial=state;
      $('run-plan').textContent=solution.length?'求解序列：'+solution.join(' '):'输入已复原，无需转层';
      if(!current.engine){status('failed','未加载本方案的整机适配器，不会模拟提交转层。');return;}
      let context=current.engine.initial({state});
      const compileMove=req=>{
        const compiled=current.engine.compileMove(context,req);
        if(!compiled||!Array.isArray(compiled.events)) throw new Error('整机适配器未提供可核验的机械事件。');
        context=compiled.context??compiled.next??context;
        return compiled;
      };
      run=core.createRun({state,solution,compileMove});
      report(run.snapshot());viewport.stamp(snap.state,false);
      finishStatus();
    }catch(e){
      if(token===ticket){run=null;status('failed',String(e.message??e));}
    }finally{
      if(token===ticket){busy=false;setButtons();}
    }
  }
  function finishStatus(){
    if(snap?.failed){
      pause();status('failed','安全停止：'+(snap.reason??'机械门未通过')+
        ' · 已完成 '+snap.completed+'/'+snap.total+' 层');return true;
    }
    if(snap?.done){
      pause();
      status(snap.solved?'solved':'failed',snap.solved ?
        (snap.total?'数字整机执行完成 · 54 格已复原 · 实物未验':'输入已复原 · 未发出机械动作') :
        '已结束但 54 格未复原，不算成功完成。');
      return true;
    }
    if(snap)status('ready','整机仿真 '+snap.completed+'/'+snap.total+' 层 · '+(snap.activeMove??'待执行')+' · 实物未验');
    return false;
  }
  function finishPending(){
    if(!pending)return false;
    const {event,snapshot,duration}=pending;pending=null;
    if(duration)viewport.at(duration);
    report(snapshot);append(event,snapshot);
    if(event?.type==='layer_turn_complete')viewport.stamp(snapshot.state);
    return finishStatus();
  }
  function pull(){
    if(!run||snap?.done||snap?.failed)return false;
    try{
      const {event,snapshot}=run.step();
      const duration=Array.isArray(event?.frames)&&event.frames.length
        ? viewport.useRunFrames(event.frames,snap.state) : 0;
      pending={snapshot,event,duration,elapsed:0};
      if(!duration)finishPending();
      return true;
    }catch(e){
      pause();status('failed','安全停止：'+String(e.message??e));run=null;setButtons();return false;
    }
  }
  function tick(now){
    if(!playing)return;
    const delta=tickAt?Math.min(200,now-tickAt):0;tickAt=now;
    if(!pending)pull();
    if(pending){
      pending.elapsed+=delta*Number($('run-speed').value);
      if(pending.elapsed>=pending.duration)finishPending();else viewport.at(pending.elapsed);
    }
    if(playing)raf=requestAnimationFrame(tick);
  }
  $('run-solve').addEventListener('click',prepare);
  $('run-random').addEventListener('click',()=>{
    reset(true);input.value=core.fromMoves(core.randomScramble(25));status('idle','已随机打乱。可检查 54 格，再求解。');
  });
  $('run-reset').addEventListener('click',()=>reset(true));
  input.addEventListener('input',()=>reset(true));
  $('run-play').addEventListener('click',()=>{
    if(playing)pause();
    else if(run&&!snap?.done&&!snap?.failed){playing=true;setButtons();raf=requestAnimationFrame(tick);}
  });
  $('run-step').addEventListener('click',()=>{
    if(!run||playing)return;
    if(!pending)pull();
    if(pending)finishPending();
    setButtons();
  });
  window.addEventListener('qc-scheme-change',()=>reset(false));
  setButtons();
});
})();
