/* Isolated step controls. Geometry, camera, scene setup and draw backend are pinned reuse of Bed58. */
(()=>{
 'use strict';
 const $=x=>document.getElementById(x),stage=$('view'),status=$('render-status');
 const prev=$('orth-prev'),next=$('orth-next'), out=$('orth-counter'),report=$('orth-status');
 const data=JSON.parse($('payload').textContent),ids=new Map(),mats=new Map(),geo=new Map();
 const CAM={iso:[.88,.70,1.42],front:[0,.18,1],side:[1,.14,0],top:[.001,1,.055]};
 const color={x:0x197c99,xz:0xa54518,lift:0x7455bd};
 const note=(s,error=false)=>{status.textContent=s;status.classList.toggle('error',error);};
 const need=(x,s)=>{if(!x)throw Error(s);};
 const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
 let renderer,scene,fixture,camera,controls,bound,cap;
 let ready=false,dead=false,queued=false,busy=false,point=0;
 /* SHARED_58_GEOMETRY */
 function label(){
  const s=data.stages[point];
  stage.dataset.step=String(point);
  stage.dataset.poseSourceSha256=s.nativeSignedMoveSHA256;
  out.textContent='提销 '+(s.lift/1000).toFixed(2)+' mm / 退让 '+(s.retreat/1000).toFixed(3)+' mm';
  prev.disabled=!ready||dead||busy||point<=0;
  next.disabled=!ready||dead||busy||point>=data.stages.length-1;
 }
 function hold(e){
  dead=true;ready=false;stage.dataset.ready='false';stage.dataset.drawnTriangles='0';
  if(renderer)renderer.domElement.style.visibility='hidden';
  label();
  note('HOLD｜'+(e?.message??String(e))+'。保留上一个已确认的数字样点。',true);
 }
 function draw(){
  need(renderer&&!renderer.getContext().isContextLost(),'WebGL 上下文丢失');
  renderer.render(scene,camera);
  const tris=renderer.info.render.triangles;
  need(tris>0,'未绘制原厂件');
  stage.dataset.camera=camera.position.toArray().map(x=>x.toFixed(6)).join(',');
  stage.dataset.drawnTriangles=String(tris);
 }
 function paint(){
  if(!renderer||dead||queued)return;
  queued=true;
  requestAnimationFrame(()=>{
   queued=false;
   if(dead||busy)return;
   try{draw();ready=true;stage.dataset.ready='true';label();}
   catch(e){hold(e);}
  });
 }
 /* SHARED_58_CAMERA */
 function apply(i){
  const {xyzMm}=data.stages[i];
  for(const k of Object.keys(data.profile)){
   const root=ids.get(k).group,home=data.roots[k].xyzMm, target=xyzMm[k];
   root.position.set(...target.map((x,j)=>(x-home[j])/.4));
  }
 }
 function instanceReadback(i){
  // Verify actual CPU scene matrices. This does not attest WebGL pixels or hardware motion.
  const p=data.stages[i].xyzMm, local=new THREE.Matrix4(), result=new THREE.Matrix4();
  for(const [k,v] of ids){
   const expected=p[k]??data.roots[k].xyzMm;
   for(const {mesh} of v.meshes){
    mesh.getMatrixAt(0,local);
    result.multiplyMatrices(mesh.matrixWorld,local);
    const e=result.elements;
    need([e[12],e[13],e[14]].every((x,i)=>Math.abs(x-expected[i])<1e-5),'实际槽位与源位置不同：'+k);
   }
  }
 }
 function step(delta){
  const target=point+delta;
  if(!ready||dead||busy||![-1,1].includes(delta)||target<0||target>=data.stages.length)return;
  const before=camera.matrixWorld.elements.slice(), projection=camera.projectionMatrix.elements.slice();
  busy=true;
  try{
   apply(target);draw();instanceReadback(target);
   need(equal(before,camera.matrixWorld.elements)&&equal(projection,camera.projectionMatrix.elements),'核验时视角变化');
   point=target;
   report.textContent='同一239局部第 '+(target+1)+' / 73 个CAD样点；旧B未转，未证明端锁或实物。';
  }catch(e){
   try{apply(point);draw();}catch(_){/* hold hides unreliable buffer */}
   hold(e);
  }finally{busy=false;label();}
 }
 function create(){
  need(data.stages.length===73&&data.stages.every((s,i)=>s.index===i&&s.lift===Math.min(i*250,8000)&&s.retreat===Math.max(i-32,0)*25)
       &&Object.keys(data.roots).length===240&&!Object.hasOwn(data.profile,'B:movingHub'),'同源样点或真实零件缺失');
  $('families').hidden=true;$('omission-note').hidden=true;
  $('model-title').textContent='左右上夹、原厂正交导向及共床';
  $('status-badge').textContent='HOLD · 239件局部';
  stage.dataset.fixtureSourceSha256=data.sourceSHA256;
  for(const [name,v] of data.credits){
   const item=document.createElement('li');item.textContent=name+' · '+v.join(' · ');$('bed-credits').append(item);
  }
  /* SHARED_58_SCENE */
  for(const [k,axis] of Object.entries(data.profile)){
   for(const slot of ids.get(k).meshes)slot.mesh.material=material(slot.color,axis[1]?'lift':axis[2]?'xz':'x');
  }
  prev.addEventListener('click',()=>step(-1));next.addEventListener('click',()=>step(1));
  new ResizeObserver(resize).observe(stage);
  report.textContent='0.000 mm初始CAD位置；青色沿 X，橙色沿 X/Z，紫色为四枚提销。四销保留，动作是名义位姿，不是实体闭锁验收。';
  label();resize();fit('iso');note('只读数字样点；拖动不改姿态，也不启动A、D或硬件。');
 }
 try{create();}catch(e){hold(e);}
})();
