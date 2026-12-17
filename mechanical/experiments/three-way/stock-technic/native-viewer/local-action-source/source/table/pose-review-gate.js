/* Exact-key review gate. All selections are inspection only, never machine events. */
const External50PoseGate = (() => {
 'use strict';
 const fields='case revision pose root poseSHA256 role'.split(' ');
 const kinds=new Set(['snapshot','hard_stop','fault']);
 const digest=/^[a-f0-9]{64}$/;
 const valid=key=>key && typeof key==='object' && Object.keys(key).length===fields.length &&
  fields.every(k=>Object.hasOwn(key,k)&&typeof key[k]==='string') && key.case==='table' &&
  kinds.has(key.role) && digest.test(key.revision) && digest.test(key.poseSHA256);
 const same=(a,b)=>a && b && fields.every(k=>a[k]===b[k]);
 function create(rows){
  const pinned=new Map();
  if(!Array.isArray(rows)||rows.length!==4)throw Error('Incomplete evidence rows');
  for(const row of rows){
   if(!valid(row)||pinned.has(row.pose)||rows[0].revision!==row.revision)throw Error('Ambiguous evidence row');
   pinned.set(row.pose,Object.freeze({...row}));
  }
  if([...pinned.values()].filter(x=>x.role==='fault').length!==1)throw Error('Expected exactly one fault');
  let shown=null,last=null,fault=null;
  const snapshot=()=>Object.freeze({shown,lastNormal:last,fault,mayMove:false,maySolve:false});
  const result=code=>Object.freeze({code,state:snapshot()});
  function select(input,explicitFault=false){
   const key=valid(input)&&pinned.get(input.pose);
   if(!same(key,input))return result('NO_EXACT_KEY');
   if(fault)return result('FAULT_LATCHED');
   if(key.role==='fault'&&explicitFault!==true)return result('FAULT_REQUIRES_INSPECTION');
   if(key.role==='fault'){shown=fault=key;return result('FAULT_EVIDENCE_SHOWN');}
   if(key.role==='snapshot')last=key;
   shown=key;
   return result(key.role==='hard_stop'?'STATIC_HARD_STOP':'STATIC_EVIDENCE_SHOWN');
  }
  function acknowledge(input){
   if(!fault)return result('NOT_FAULTED');
   const key=valid(input)&&pinned.get(input.pose);
   if(!same(key,input)||!same(key,last))return result('RESET_REJECTED');
   shown=last;fault=null;
   return result('RESET_TO_PREVIOUS_INSPECTION');
  }
  return Object.freeze({snapshot,select,acknowledge});
 }
 return Object.freeze({create});
})();
