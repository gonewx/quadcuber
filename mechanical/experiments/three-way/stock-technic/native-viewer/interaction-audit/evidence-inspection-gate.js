/* Inspection-only gate for three independently sourced stock-Technic models.
   Renderer adapter must verify actual loaded mesh and hash; not a motor transport.
   Evidence records supplied to next() are geometry inspection data, not bench authentication.
   HOLD is permanent here; physical release belongs to an independently witnessed controller.
   No DOM/WebGL implementation or browser acceptance claimed. */
(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.QuadEvidenceInspection=factory()})(typeof globalThis==='object'?globalThis:this,function(){
'use strict';
const hex=/^[0-9a-f]{64}$/;
const part=/^[a-z0-9][a-z0-9_.-]*\.dat$/i;
const roles=new Set(['snapshot','hard_stop','fault']);
const family=new Set(['table','four-arm','in-hand']);
const exact=(a,b)=>a&&b&&a.revision===b.revision&&a.pose===b.pose&&a.root===b.root&&a.sha256===b.sha256;
const clone=v=>JSON.parse(JSON.stringify(v));
function createInspection(manifest){
 if(!manifest||!family.has(manifest.family)||!hex.test(manifest.revision)||!Array.isArray(manifest.poses)||!manifest.poses.length||!Array.isArray(manifest.transitions))throw Error('Invalid evidence manifest');
 const map=new Map(),edges=new Map();
 for(const v of manifest.poses){
  if(!v.id||typeof v.id!=='string'||map.has(v.id)||!roles.has(v.role)||typeof v.root!=='string'||!v.root.endsWith('.ldr')||!hex.test(v.sha256)
   ||!Array.isArray(v.parts)||v.parts.some(p=>typeof p!=='string'||!part.test(p))||v.revision&&v.revision!==manifest.revision)throw Error('Invalid, unpinned, duplicate, mixed-revision or non-LDraw pose');
  map.set(v.id,Object.freeze({...v,parts:Object.freeze(v.parts.slice())}));
 }
 for(const e of manifest.transitions){
  const key=e.from+'\0'+e.to;
  if(edges.has(key)||!map.has(e.from)||!map.has(e.to)||e.from===e.to||map.get(e.from).role!=='snapshot'||map.get(e.to).role==='fault'
   ||e.scope!=='geometry'||typeof e.evidenceId!=='string'||!e.evidenceId||!hex.test(e.evidenceSha256)||!Array.isArray(e.requires)||e.requires.some(v=>typeof v!=='string'||!v))throw Error('Forbidden or ambiguous transition');
  edges.set(key,Object.freeze({...e,requires:Object.freeze(e.requires.slice())}));
 }
 const revision=manifest.revision;
 let selected=null,last=null,fault=null,rendered=false,cameraState={yaw:0,pitch:0,zoom:1};
 const snap=()=>Object.freeze({family:manifest.family,revision,selected,lastNormal:last,fault,rendered,camera:clone(cameraState),status:'HOLD',mayMove:false,maySolve:false,physicalAccepted:false});
 const result=code=>Object.freeze({code,state:snap()});
 function pick(id){selected=id;rendered=false;if(map.get(id).role==='snapshot')last=id}
 function select(id,explicitFault=false){
  if(fault)return result('FAULT_LATCHED');
  const p=map.get(id);if(!p)return result('UNKNOWN_POSE');
  if(p.role==='fault'){if(explicitFault!==true)return result('FAULT_REQUIRES_INSPECTION');fault=id}
  pick(id);return result(p.role==='hard_stop'?'STATIC_HARD_STOP':p.role==='fault'?'FAULT_SHOWN':'INSPECTION_SELECTED')
 }
 function bindRender(r){
  const p=map.get(selected);
  if(!p||!exact(r,{revision,pose:p.id,root:p.root,sha256:p.sha256})||!Number.isSafeInteger(r.triangles)||r.triangles<=0){rendered=false;return result('RENDER_KEY_MISMATCH')}
  rendered=true;return result('RENDER_KEY_MATCH');
 }
 function next(to,evidence){
  if(fault)return result('FAULT_LATCHED');
  if(!rendered)return result('RENDER_EVIDENCE_MISSING');
  const e=edges.get(selected+'\0'+to);
  if(!e)return result('NO_DECLARED_TRANSITION');
  if(!evidence||evidence.source!=='verified-geometry'||evidence.revision!==revision||evidence.from!==selected||evidence.to!==to||evidence.evidenceId!==e.evidenceId||evidence.evidenceSha256!==e.evidenceSha256||e.requires.some(k=>evidence[k]!==true))return result('HOLD_MISSING_REQUIRED_EVIDENCE');
  pick(to);return result(map.get(to).role==='hard_stop'?'STATIC_HARD_STOP':'INSPECTION_ADVANCED');
 }
 function reset(id){
  if(!fault||id!==last)return result('RESET_REJECTED');
  fault=null;pick(id);return result('RETURNED_TO_PRIOR_INSPECTION');
 }
 function parts(query=''){if(typeof query!=='string'||!selected)return [];return [...new Set(map.get(selected).parts.filter(p=>p.toLowerCase().includes(query.toLowerCase())))].sort()}
 function camera(v){if(!v||!['yaw','pitch','zoom'].every(k=>Number.isFinite(v[k]))||v.zoom<=0)return result('CAMERA_REJECTED');
  cameraState={yaw:v.yaw%360,pitch:Math.min(89.99,Math.max(-89.99,v.pitch)),zoom:Math.min(100,Math.max(.01,v.zoom))};return result('CAMERA_UPDATED')}
 function resetCamera(){cameraState={yaw:0,pitch:0,zoom:1};return result('CAMERA_RESET')}
 return Object.freeze({snapshot:snap,select,bindRender,next,reset,parts,camera,resetCamera});
}
return {createInspection};
});