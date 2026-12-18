/* Same-source common foot snapshots. No inputs, physics, playback or actuation. */
const commonFoot = (() => {
 'use strict';
 const KEYS=['raised-open-empty.ldr','raised-open-static-56.ldr','lowered-open-empty.ldr'];
 function known(data,key){
   if(data.source!=='common-foot-4bbccc1'||data.states.length!==3||!data.states.every((f,i)=>
      f.key===KEYS[i]&&f.footYmm===(i===2?16:0)&&f.idealCube===(i===1)))return null;
   const i=KEYS.indexOf(key);
   return i>=0?data.states[i]:null;
 }
 function setup(THREE,data){
   const geo=new Map(),mat=new Map(),slots=[];
   const buf=s=>Uint8Array.from(atob(s),v=>v.charCodeAt(0)).buffer;
   const root=new THREE.Group();
   root.scale.setScalar(.4);root.rotation.x=Math.PI;
   const tint=c=>{
     if(!mat.has(c))mat.set(c,new THREE.MeshLambertMaterial({color:'#'+(data.palette[c]??'92a0ac'),side:THREE.DoubleSide}));
     return mat.get(c);
   };
   const geometry=i=>{
     if(!geo.has(i)){
       const [a,b,n]=data.geometry[i],g=new THREE.BufferGeometry();
       g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(buf(a)),3));
       g.setIndex(new THREE.BufferAttribute(n===4?new Uint32Array(buf(b)):new Uint16Array(buf(b)),1));
       g.computeVertexNormals();geo.set(i,g);
     }
     return geo.get(i);
   };
   const b=new THREE.Matrix4(), groups={};
   for(const role of ['wings','foot']){
     const g=new THREE.Group(),p=data.models[role];
     if(p.instances!==(role==='wings'?1088:14))throw Error('原厂实例数不符');
     root.add(g);groups[role]=g;g.name=role;
     for(const [i,c,poses] of p.groups){
       const v=new THREE.InstancedMesh(geometry(i),tint(c),poses.length);
       poses.forEach((a,j)=>v.setMatrixAt(j,b.set(a[0],a[1],a[2],a[9],a[3],a[4],a[5],a[10],a[6],a[7],a[8],a[11],0,0,0,1)));
       v.instanceMatrix.needsUpdate=true;v.computeBoundingBox();v.computeBoundingSphere();
       g.add(v);slots.push({role,mesh:v});
     }
   }
   const ideal=new THREE.Mesh(geometry(data.ideal),new THREE.MeshBasicMaterial({
      color:0x4b99b5,opacity:.22,transparent:true,depthWrite:false,side:THREE.DoubleSide
   }));
   ideal.name='ideal-cube-authored-56';ideal.visible=false;ideal.renderOrder=4;root.add(ideal);
   let live=null;
   function apply(k){
     const f=known(data,k);if(!f)return null;
     groups.foot.position.y=f.footYmm/.4;
     ideal.visible=f.idealCube;
     root.updateMatrixWorld(true);
     live=k;return f;
   }
   return {root,groups,ideal,slots,apply,key:()=>live};
 }
 return Object.freeze({keys:KEYS,known,setup});
})();
if(typeof module!=='undefined')module.exports=commonFoot;
else(()=>{
 'use strict';
 const g=id=>document.getElementById(id),host=g('view'),select=g('foot-state'),reset=g('foot-reset'),out=g('render-status');
 const data=JSON.parse(g('payload').textContent);
 let renderer,camera,scene,controls,panel,dead=false,scheduled=false,pose=null;
 function hold(e){
   dead=true;select.disabled=reset.disabled=true;host.dataset.ready='false';
   if(renderer)renderer.domElement.style.visibility='hidden';
   out.textContent='HOLD｜'+(e?.message??String(e))+'。停止显示新姿态。';
 }
 function draw(){
   if(dead||renderer.getContext().isContextLost())throw Error('本机 WebGL 不可用');
   renderer.render(scene,camera);
   if(renderer.info.render.triangles<1)throw Error('没有可绘制的原生三角形');
   host.dataset.triangles=String(renderer.info.render.triangles);
   host.dataset.camera=JSON.stringify(camera.position.toArray());
 }
 function paint(){
   if(dead||scheduled)return;scheduled=true;
   requestAnimationFrame(()=>{scheduled=false;if(!dead)try{draw();}catch(e){hold(e);}});
 }
 function resize(){
   if(dead)return;const b=host.getBoundingClientRect();
   if(b.width<2||b.height<2)return;
   renderer.setSize(b.width,b.height,false);camera.aspect=b.width/b.height;camera.updateProjectionMatrix();paint();
 }
 function fit(){
   const b=new THREE.Box3().setFromObject(panel.root).getBoundingSphere(new THREE.Sphere());
   if(b.radius<=0)throw Error('未取得原生外包络');
   const a=Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(camera.aspect,1));
   const d=b.radius/Math.sin(a)*1.16;
   controls.target.copy(b.center);
   camera.position.copy(b.center).addScaledVector(new THREE.Vector3(1,.88,1.22).normalize(),d);
   controls.minDistance=b.radius*.14;controls.maxDistance=d*7;controls.update();paint();
 }
 function pick(k){
   if(dead)return;
   if(!commonFoot.known(data,k)){
     select.value=pose;out.textContent='HOLD · 不是这份原模型的三态，不切换。';return;
   }
   try{
     const f=panel.apply(k);draw();pose=k;select.value=k;
     host.dataset.pose=k;host.dataset.poseSHA256=f.poseSHA256;
     g('pose-line').textContent=f.idealCube?'高位／仅理想 56 mm 方':f.footYmm?'低位 d16／无方':'高位／无方';
     out.textContent='HOLD · 这是原生静态对照，不启动、不接重。';
   }catch(e){if(pose)try{panel.apply(pose);}catch(_){}hold(e);}
 }
 try{
   renderer=new THREE.WebGLRenderer({alpha:false,antialias:true});renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,1.5));
   host.append(renderer.domElement);
   renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();hold(Error('WebGL 上下文丢失'));});
   scene=new THREE.Scene();scene.background=new THREE.Color('#e8eef2');
   const light=new THREE.DirectionalLight(0xffffff,1.6);light.position.set(1,1.3,1.1);
   scene.add(light,new THREE.HemisphereLight(0xffffff,0x819099,1.85));
   camera=new THREE.PerspectiveCamera(35,1,.2,18000);
   controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=false;
   panel=commonFoot.setup(THREE,data);scene.add(panel.root);panel.apply(commonFoot.keys[0]);
   resize();fit();pick(commonFoot.keys[0]);
   if(dead)return;
   select.disabled=reset.disabled=false;host.dataset.ready='true';
   select.addEventListener('change',()=>pick(select.value));
   controls.addEventListener('change',paint);reset.addEventListener('click',()=>{try{fit();}catch(e){hold(e);}});
   new ResizeObserver(resize).observe(host);
   for(const [name,c] of data.credits){
     const li=document.createElement('li');li.textContent=name+' · '+c.join(' · ');g('credits').append(li);
   }
 }catch(e){hold(e);}
})();
