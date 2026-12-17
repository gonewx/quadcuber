 /* Optional local static red inspection. Never a row in the normal review gate. */
 const holdLossSeal=Object.freeze(__HOLD_LOSS_SEAL__);
 const holdLossSample=data.holdLoss?.sample, holdLossButton=$('inspect-hold-loss'), holdLossExit=$('exit-hold-loss');
 const holdLossPanel=$('hold-loss-panel'), holdLossProofStatus=$('hold-loss-proof-status');
 let holdLossActive=null, holdLossVerified=false, holdLossCheck='pending', holdLossGraphicsLost=false;
 function holdLossMatchesHeld(row){
  return row?.pose==='yf34'&&row.role==='snapshot'&&row.revision===holdLossSeal.revision&&
    row.root===holdLossSeal.holdRoot&&row.poseSHA256===holdLossSeal.holdSHA256;
 }
 function holdLossCanOpen(){
  const s=gate.snapshot();
  return holdLossVerified&&!holdLossGraphicsLost&&!holdLossActive&&shaftIndex===null&&!s.fault&&
    holdLossMatchesHeld(s.shown)&&holdLossMatchesHeld(s.lastNormal)&&
    stage.dataset.ready==='true'&&stage.dataset.sample==='yf34'&&stage.dataset.root===holdLossSeal.holdRoot&&
    stage.dataset.poseSha256===holdLossSeal.holdSHA256&&Number(stage.dataset.drawnTriangles)>0;
 }
 function syncHoldLoss(){
  holdLossButton.disabled=!holdLossCanOpen();
  holdLossPanel.hidden=!holdLossActive;
  if(holdLossActive){D.disabled=true;return;}
  holdLossProofStatus.textContent=holdLossGraphicsLost?'3D上下文已失效，未加载反例。':
    holdLossCheck==='invalid'?'哈希或原厂资源未验证，不能进入失保持反例。':
    holdLossCheck==='pending'?'正在核对本地反例与原厂资源。':
    holdLossButton.disabled?'需先验证并显示同版+34参考；此时不能打开红图。':'已核同版真源，可以单独查看静态红图。';
 }
 async function verifyHoldLossBytes(){
  try{
   const digest=async text=>{
    const d=await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
    return Array.from(new Uint8Array(d),i=>i.toString(16).padStart(2,'0')).join('');
   };
   const b=data.holdLoss,f=holdLossSample,p=samples.find(q=>q.id==='yf34'),idx=f?.indexed;
   const equalParts=f&&p&&JSON.stringify(f.parts.slice(1))===JSON.stringify(p.parts.slice(1));
   if(!globalThis.crypto?.subtle||typeof TextEncoder!=='function'||!b?.localDiagnosticOnly||
    b.revision!==holdLossSeal.revision||b.sourceProofSHA256!==holdLossSeal.proofSHA256||
    b.referenceSHA256!==holdLossSeal.redSHA256||!p||!equalParts||f.id!==holdLossSeal.redKey||
    f.root!==holdLossSeal.redRoot||f.poseSha256!==holdLossSeal.redSHA256||f.role!=='fault'||f.revision!==holdLossSeal.revision||
    f.parts.length!==70||data.mpdBlocks[f.parts[0]]!==f.placementBlock||f.leaves!==50||idx?.instances!==50||
    !Array.isArray(idx.groups)||idx.audit||data.nativeGeometry.length!==6)throw Error('not the exact local red reference');
   const stock=f.parts.slice(1).map(i=>data.mpdBlocks[i]).join('');
   const indexed=JSON.stringify(idx.groups.map(([i,c,r])=>[i,c,r.map(a=>a.map(v=>Math.round(v*10000000)))]));
   const values=await Promise.all([digest(f.placementBlock),digest(p.placementBlock),digest(stock),
      digest(indexed),digest(JSON.stringify(data.nativeGeometry))]);
   const expected=[holdLossSeal.redSHA256,holdLossSeal.holdSHA256,holdLossSeal.sharedStockSHA256,
      holdLossSeal.indexedSHA256,holdLossSeal.geometrySHA256];
   if(values.some((v,i)=>v!==expected[i]))throw Error('local resource digest mismatch');
   holdLossVerified=true;holdLossCheck='valid';
  }catch(_){holdLossVerified=false;holdLossCheck='invalid';}
  syncHoldLoss();
 }
 holdLossButton.onclick=()=>{
  if(!holdLossCanOpen())return;
  holdLossActive=gate.snapshot().shown;
  S.value='';S.disabled=true;bad.disabled=true;shaftOpen.disabled=true;
  $('prev').disabled=true;$('next').disabled=true;
  ack.hidden=true;ack.disabled=true;
  stage.dataset.sample=holdLossSample.id;stage.dataset.fault='hold-loss-latched';
  $('model-title').textContent='独立失保持红图 · +31.75 mm';
  $('status-badge').textContent='无正保持 · HOLD';
  $('status-badge').classList.toggle('reject',true);
  $('pose-line').textContent='50件同版静态红图；16件仅改变Y，34件不动。';
  $('sample-note').textContent=holdLossSample.note;
  $('model-stats').textContent='没有 B 动作、动画或真实落下。';
  $('source-note').textContent='同版 Outboard50；另行查验，不是正常后继。';
  $('source-hash').textContent='原生红图 SHA-256：'+holdLossSeal.redSHA256;
  holdLossProofStatus.textContent='独立红图；只可明确退出，不能从此处运行或继续。';
  draw();syncHoldLoss();
 };
 holdLossExit.onclick=()=>{
  if(!holdLossActive)return;
  const restore=holdLossActive,s=gate.snapshot();
  holdLossActive=null;
  ++ticket; // A pending red render can never install itself after exit.
  if(!holdLossGraphicsLost&&!s.fault&&holdLossMatchesHeld(restore)&&
    holdLossMatchesHeld(s.shown)&&holdLossMatchesHeld(s.lastNormal)){
   const r=gate.select(restore);
   if(r.code==='STATIC_EVIDENCE_SHOWN'){apply(r);return;}
  }
  clearNormalInspection();syncHoldLoss();
 };
 void verifyHoldLossBytes();
