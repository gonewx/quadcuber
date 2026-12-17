/* Reviewer-only render-boundary adapter. This file is not connected to any current page. */
const createEmpty33RenderTap=(()=>{
 'use strict';
 const CASE='99550c01-case',ROTOR='99617c01-rotor';
 const META=['scope','trialKey','routeSHA256','poseSHA256','stationIndex','requestSerial','commitSerial','lastOutcome','lastReason','fixedRowsSHA256'];
 const need=(v,why)=>{if(!v)throw Error('HOLD: '+why);};
 const equal=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
 const floatMatch=(a,b)=>a.length===b.length&&a.every((v,i)=>Math.abs(v-b[i])<1e-7);
 function row(m,unit=1){
  const e=m?.elements;
  need(e?.length===16&&Array.from(e).every(Number.isFinite),'missing actual Matrix4');
  return [e[0],e[4],e[8],e[12]*unit,e[1],e[5],e[9],e[13]*unit,e[2],e[6],e[10],e[14]*unit,e[3],e[7],e[11],e[15]];
 }
 function inside(child,parent){for(let x=child;x;x=x.parent)if(x===parent)return true;return false;}
 return function(THREE){
  let last=null,serial=0,rendererUploads=new WeakMap();
  function render({renderer,scene,camera,fixture,slots,state,unitMm}){
   // Invalidate at the start. No old good frame survives a missing or interrupted draw.
   last=null;
   need(state?.scope==='unpowered-empty-local-coupon'&&Object.keys(slots??{}).length===2,'wrong or missing isolated coupon scope');
   need(typeof unitMm==='number'&&Number.isFinite(unitMm)&&unitMm>0,'missing root units');
   need(fixture&&inside(fixture,scene),'unmounted fixture root');
   const gl=renderer?.getContext?.();
   need(typeof renderer?.render==='function'&&gl&&!gl.isContextLost?.(),'missing/lost renderer context');
   let observed=rendererUploads.get(renderer);
   if(!observed||observed.gl!==gl){observed={gl,attributes:new WeakMap()};rendererUploads.set(renderer,observed);}
   // slot handles are produced by a future root-ID/geometry-bucket binding at setMatrixAt.
   // We never accept either the input row or a copied desired pose matrix.
   const byMesh=new Map();
   for(const partId of [CASE,ROTOR]){
    const handles=slots[partId];
    need(Array.isArray(handles)&&handles.length>0,'missing live slots for '+partId);
    for(const s of handles){const m=s.mesh;
     need(m?.isInstancedMesh===true&&typeof m.getMatrixAt==='function'&&m.instanceMatrix?.itemSize===16&&inside(m,fixture)&&
        Number.isInteger(s.index)&&s.index>=0&&s.index<m.count,'invalid or detached live instance slot');
     const list=byMesh.get(m)??[];
     need(!list.some(x=>x.index===s.index),'live slot assigned twice');
     list.push({partId,index:s.index,before:null,count:0,version:m.instanceMatrix.version});byMesh.set(m,list);
    }
   }
   const all=[...byMesh.values()].flat(),bindings=[],uploadHooks=new Map();let view=null;
   function checkUpload(attribute){
    const sample=observed.attributes.get(attribute);
    need(sample&&sample.version===attribute.version,'missing matching instance upload for draw-context version');
    need(equal(sample.array,Array.from(attribute.array)),'CPU array not the uploaded instance buffer');
   }
   const local=new THREE.Matrix4(),world=new THREE.Matrix4();
   function consume(m,index){m.getMatrixAt(index,local);return row(world.multiplyMatrices(m.matrixWorld,local),unitMm);}
   function currentView(){return {fixtureRootWorld:row(fixture.matrixWorld,unitMm),
      cameraWorld:row(camera.matrixWorld,unitMm),cameraProjection:row(camera.projectionMatrix)};}
   function sameView(a,b){return Object.keys(a).every(k=>equal(a[k],b[k]));}
   try{
    for(const [m,list] of byMesh){
     const attr=m.instanceMatrix;
     need(attr.updateRanges?.length===0&&typeof attr.onUploadCallback==='function',
          'partial or unverifiable upload is not a coupon witness');
     if(!uploadHooks.has(attr)){
      const prior=attr.onUploadCallback;uploadHooks.set(attr,prior);
      attr.onUploadCallback=function(...args){
       // The pinned Three WebGLAttributes calls this after bufferData/bufferSubData.
       // Record full upload, not a later intended matrix. Do not mutate the buffer.
       observed.attributes.set(attr,{version:attr.version,array:Array.from(attr.array)});
       prior.apply(this,args);
      };
     }
     const originalBefore=m.onBeforeRender,originalAfter=m.onAfterRender;
     bindings.push([m,originalBefore,originalAfter]);
     m.onBeforeRender=function(...args){
      if(originalBefore)originalBefore.apply(this,args);
      if(args[0]!==renderer||args[1]!==scene||args[2]!==camera)return;
      checkUpload(this.instanceMatrix);
      const v=currentView(); if(view)need(sameView(view,v),'camera or fixture changed inside one render');else view=v;
      for(const s of list){
       need(this.instanceMatrix.version===s.version,'instance buffer became dirty during draw');
       need(s.before===null,'nested render before previous draw completed');
       const m4=consume(this,s.index);if(s.complete)need(equal(m4,s.complete),'slot changed between draw calls');s.before=m4;
      }
     };
     m.onAfterRender=function(...args){
      if(originalAfter)originalAfter.apply(this,args);
      if(args[0]!==renderer||args[1]!==scene||args[2]!==camera)return;
      checkUpload(this.instanceMatrix);
      for(const s of list){
       need(s.before&&this.instanceMatrix.version===s.version&&equal(consume(this,s.index),s.before),
            'unpaired or mutated instance buffer at draw completion');
       s.complete=s.before;s.before=null;s.count++;
      }
     };
    }
    renderer.render(scene,camera);
   }finally{
    for(const [m,a,b] of bindings){m.onBeforeRender=a;m.onAfterRender=b;}
    for(const [attr,original] of uploadHooks)attr.onUploadCallback=original;
   }
   need(view&&all.every(x=>x.count>0&&!x.before),'required body slot not drawn');
   need(sameView(view,currentView()),'view changed after render');
   function body(id){
    const m=all.filter(x=>x.partId===id).map(x=>x.complete);
    need(m.length&&m.every(x=>floatMatch(x,m[0])),'native body color slots disagree');return m[0];
   }
   const viewport=renderer.getDrawingBufferSize(new THREE.Vector2()),ratio=renderer.getPixelRatio(),tris=renderer.info?.render?.triangles;
   need([viewport.x,viewport.y,ratio,tris].every(v=>Number.isFinite(v)&&v>0),'no populated render statistics');
   const result=Object.fromEntries(META.map(k=>[k,state[k]]));
   need(Object.values(result).every(v=>typeof v==='string'||typeof v==='number'||v===null),'missing rendered commit identity');
   last={schema:'quadcuber.33.empty.render-witness/v1',...result,...view,
         statorId:CASE,rotorId:ROTOR,statorWorld:body(CASE),rotorWorld:body(ROTOR),
         frameSerial:++serial,viewport:[viewport.x,viewport.y,ratio],drawnTriangles:tris};
   return readFrame();
  }
  function readFrame(){return last?JSON.parse(JSON.stringify(last)):null;}
  function invalidate(){last=null;rendererUploads=new WeakMap();}
  return Object.freeze({render,readFrame,invalidate});
 };
})();
if(typeof module!=='undefined')module.exports=createEmpty33RenderTap;
