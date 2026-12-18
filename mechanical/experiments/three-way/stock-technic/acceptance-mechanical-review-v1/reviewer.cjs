'use strict';
// Offline review only. No control, authority grant, or writable machine state.
const C=require('node:crypto');
const {readBaseline}=require('./baseline.cjs');
const roles=['left','right','limit'];
const sha=s=>C.createHash('sha256').update(s).digest('hex');
const hash=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
const id=x=>typeof x==='string'&&x.length>0&&x===x.trim();
const int=x=>Number.isSafeInteger(x)&&x>=0;
function obj(x){
  return x!==null&&typeof x==='object'&&(Object.getPrototypeOf(x)===Object.prototype||Object.getPrototypeOf(x)===null);
}
function fields(x,...k){return obj(x)&&Object.keys(x).sort().join(',')===k.sort().join(',');}
function need(ok,reason){if(!ok)throw Error(reason);}
function canonical(x){
  if(x===null||typeof x==='boolean'||typeof x==='string'||(typeof x==='number'&&Number.isFinite(x)))
    return JSON.stringify(x);
  if(Array.isArray(x))return '['+x.map(canonical).join(',')+']';
  need(obj(x),'NON_JSON_CANONICAL_INPUT');
  return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}';
}
const digest=x=>sha(canonical(x));
function getPolicy(policy,expectedPolicySha256,context){
  need(hash(expectedPolicySha256),'INDEPENDENT_POLICY_PIN_REQUIRED');
  need(obj(policy)&&digest(policy)===expectedPolicySha256,'INDEPENDENT_POLICY_PIN_MISMATCH');
  need(fields(policy,'schema','contextSha256','sources','limitsByKind')
    &&policy.schema==='quadcuber-mechanical-review-policy/v1'
    &&policy.contextSha256===digest(context)
    &&fields(policy.sources,...roles)&&fields(policy.limitsByKind,'layer','rigid'),'POLICY_SCOPE_MISMATCH');
  for(const names of Object.values(policy.limitsByKind)){
    need(Array.isArray(names)&&names.length>0&&names.every(id)
      && new Set(names).size===names.length,'MISSING_REQUIRED_HARD_LIMIT_POLICY');
  }
  const keys={};const sourceIds=[];const fingerprints=[];
  for(const r of roles){
    const entry=policy.sources[r];
    need(fields(entry,'sourceId','maxTimeErrorMs','publicKeyPem')
      &&id(entry.sourceId)&&int(entry.maxTimeErrorMs)&&typeof entry.publicKeyPem==='string','ROLE_PUBLIC_KEY_REQUIRED');
    let publicKey;
    try{publicKey=C.createPublicKey(entry.publicKeyPem);}catch{throw Error('ROLE_PUBLIC_KEY_REQUIRED');}
    need(publicKey.asymmetricKeyType==='ed25519','ROLE_PUBLIC_KEY_REQUIRED');
    const publicDer=publicKey.export({format:'der',type:'spki'});
    fingerprints.push(sha(publicDer));sourceIds.push(entry.sourceId);
    keys[r]={...entry,publicKey};
  }
  need(new Set(fingerprints).size===3&&new Set(sourceIds).size===3
    && sourceIds.every(x=>![context.scanner,context.commandSource,context.motionSource].includes(x)),'ROLE_SOURCES_NOT_INDEPENDENT');
  return keys;
}
function validSignature(text,body,key){
  if(typeof text!=='string'||!/^[A-Za-z0-9+/]{86}==$/.test(text))return false;
  const bytes=Buffer.from(text,'base64');
  return bytes.length===64&&bytes.toString('base64')===text&&C.verify(null,Buffer.from(canonical(body),'utf8'),key,bytes);
}
function reviewV1(record,opts={}){
  let at='session',mechanicalPacketsVerified=0;
  const hold=(reason,complete=false,detail={})=>({
    status:'HOLD',mechanicalRecordStructurallyComplete:complete,physicalAccept:false,
    commandsIssued:0,committedPhysicalFacelets:0,reason,at,mechanicalPacketsVerified,...detail
  });
  try{
    need(fields(record,'schema','base','mechanical')&&record.schema==='quadcuber-mechanical-review/v1'
      &&obj(record.base)&&fields(record.mechanical,'runs'),'INVALID_V1_RECORD_SHAPE');
    const baseline=readBaseline({repoRoot:opts.repoRoot});
    const legacy=require(baseline.legacyPath).audit;
    const b=legacy(record.base);
    if(!b.structurallyComplete||record.base.recordClass!=='bench_evidence')
      return hold('ORIGINAL_V0_RECORD_REJECTED',false,{legacyReason:b.reason,legacyAt:b.at??null});
    const keys=getPolicy(opts.policy,opts.expectedPolicySha256,record.base.context);
    const expectation=opts.policy.limitsByKind;
    const contextSha256=opts.policy.contextSha256;
    const mechanical=record.mechanical.runs,input=record.base.runs;
    need(Array.isArray(mechanical)&&mechanical.length===input.length,'MECHANICAL_SEQUENCE_MISMATCH');
    const usedIDs=new Set(),usedDigests=new Set();
    // A scan, command or generic motion proof also cannot be reused as new
    // independent per-role raw evidence, even though its envelope differs.
    for(const run of input){
      const original=[run.initial,run.final,run.coverage,...run.steps.flatMap(e=>[e,e.proof,e.after])];
      for(const a of original){usedIDs.add(a.id);usedDigests.add(a.rawSha256);}
    }
    const result=[];
    for(const [i,run] of input.entries()){
      at=run.id;
      const m=mechanical[i];
      need(fields(m,'runId','steps')&&m.runId===run.id&&Array.isArray(m.steps)
        &&m.steps.length===run.steps.length,'MECHANICAL_SEQUENCE_MISMATCH');
      for(const [j,step] of run.steps.entries()){
        at=run.id+':'+j;
        const x=m.steps[j];
        need(obj(x)&&x.seq===j,'MECHANICAL_SEQUENCE_MISMATCH');
        need(Array.isArray(x.hardLimits)&&x.hardLimits.length>0,'MISSING_REQUIRED_HARD_LIMIT');
        need(fields(x.contactBySide,'left','right'),'MISSING_BILATERAL_CONTACT');
        need(fields(x,'seq','hardLimits','contactBySide'),'INVALID_MECHANICAL_STEP_SHAPE');
        const ids=expectation[step.kind],subjectMap=new Map();
        for(const p of x.hardLimits){
          const subject=p?.body?.subject;
          need(ids.includes(subject)&&!subjectMap.has(subject),'MISSING_OR_EXTRA_LIMIT_ROLES');
          subjectMap.set(subject,p);
        }
        need(subjectMap.size===ids.length,'MISSING_OR_EXTRA_LIMIT_ROLES');
        const eventSha256=digest({runId:run.id,epoch:run.epoch,caseId:run.case,step});
        function check(pkt,role,subject,assertion){
          need(fields(pkt,'body','signature'),'MISSING_OR_MALFORMED_MECHANICAL_PACKET');
          const p=pkt.body,k=keys[role];
          need(fields(p,'role','subject','assertion','contextSha256','eventSha256','id','rawSha256','sourceId','startMs','endMs')
            &&id(p.id)&&hash(p.rawSha256),'MISSING_OR_MALFORMED_MECHANICAL_PACKET');
          need(p.role===role&&p.sourceId===k.sourceId&&p.subject===subject,'WRONG_ROLE_OR_SOURCE');
          need(p.contextSha256===contextSha256&&p.eventSha256===eventSha256,'PACKET_NOT_BOUND_TO_THIS_EVENT');
          need(p.assertion===assertion,'WRONG_WITNESS_ASSERTION');
          need(validSignature(pkt.signature,p,k.publicKey),'INVALID_PACKET_SIGNATURE');
          need(int(p.startMs)&&int(p.endMs)&&p.startMs<p.endMs&&int(p.startMs+k.maxTimeErrorMs)
            &&p.startMs>=step.proof.startMs&&p.endMs<=step.proof.endMs
            &&p.startMs+k.maxTimeErrorMs<=step.startMs&&p.endMs-k.maxTimeErrorMs>=step.endMs,
            'WITNESS_WINDOW_NOT_COVERING_EVENT');
          need(!usedIDs.has(p.id)&&!usedDigests.has(p.rawSha256),'REPLAYED_MECHANICAL_PACKET');
          usedIDs.add(p.id);usedDigests.add(p.rawSha256);mechanicalPacketsVerified++;
        }
        check(x.contactBySide.left,'left','left','holding');
        check(x.contactBySide.right,'right','right','holding');
        for(const s of ids)check(subjectMap.get(s),'limit',s,'at-required-stop');
      }
      result.push({case:run.case,transitions:run.steps.length});
    }
    at='complete-format-only';
    return hold('SIGNED_EVIDENCE_CHAIN_ONLY_AWAITS_INDEPENDENT_PHYSICAL_REVIEW',true,{runs:result});
  }catch(e){
    if(e.baselineFailure)return hold(e.code,false,{baselinePath:e.baselinePath});
    return hold(e.message);
  }
}
module.exports={reviewV1};
