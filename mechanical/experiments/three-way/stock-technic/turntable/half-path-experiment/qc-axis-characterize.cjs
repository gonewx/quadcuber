'use strict';
// Read-only synthetic characterization. Usage: node qc-axis-characterize.cjs <local-repo> [characterize|manifest|all]
// The local repository must contain caf7e8c and 5a8ff1d. No files are changed.
const {execFileSync}=require('node:child_process');
const A=require('node:assert/strict'), t=require('node:test');
const [repo,mode='characterize']=process.argv.slice(2);
if(!repo||!['characterize','manifest','all'].includes(mode)||process.argv.length>4){
 console.error('Usage: node qc-axis-characterize.cjs <local-repo> [characterize|manifest|all]');
 process.exit(2);
}
const wrapperRev='caf7e8c8c23a9794449e8edc6ac210cf8e861f2f';
const pinned='5a8ff1d9105ad455d52b531b47dac928615194ac';
const wrapperPath='mechanical/experiments/three-way/stock-technic/turntable/half-path-experiment/qc-d2-replay.cjs';
const show=(ref,path)=>execFileSync('git',['-C',repo,'show',ref+':'+path],{encoding:'utf8'});
const rq=id=>id==='node:child_process'?{execFileSync(cmd,args){
 A.equal(cmd,'git');A.equal(args.slice(0,3).join(' '),'-C '+repo+' show');A.ok(args[3].startsWith(pinned+':'));
 return show(pinned,args[3].slice(pinned.length+1));
}}:require(id);
const {audit,base,fixture,cube}=new Function('require','process',show(wrapperRev,wrapperPath)+'\nreturn {audit,base:testRecord,fixture:load(witness+"test-physical-witness.cjs",true).fixture,cube:load(core)}')(rq,{argv:['node','qc-d2-replay.cjs',repo,'test'],env:{}});
const noHW=v=>{A.equal(v.commandsIssued,0);A.equal(v.physicalAccept,false);};
if(mode!=='manifest'){
for(const f of 'URFDLB')for(const s of ['',"'","2"])t('token '+f+s,()=>{
 const m=f+s,x=fixture(m),before=JSON.stringify(x),v=audit(x);noHW(v);A.equal(JSON.stringify(x),before);A.ok(v.verified);A.equal(v.finalFacelets,cube.applyMove(cube.SOLVED,m));A.equal(v.d2InteriorCycles.length,m==='D2'?1:0);
});
for(const f of 'URFDLB')t('half jump '+f,()=>{
 const x=fixture(f+'2');x.transition[0].frames.splice(4,2);x.transition[0].frames[3].angle.deg=0;
 A.ok(base(x).verified);const v=audit(x);noHW(v);A.equal(v.verified,f!=='D');
 if(f==='D')A.equal(v.reason,'D2_FRESH_INTERIOR_READBACK_REQUIRED');
});
t('two quarters do not populate D2',()=>{
 const x=fixture('D'),a=x.transition[0];
 x.transition.push(fixture('D',a.scanAfter.facelets,1,a.scanAfter.ms+1).transition[0]);
 const v=audit(x);noHW(v);A.ok(v.verified);A.equal(v.finalFacelets,cube.applyMove(cube.SOLVED,'D2'));A.equal(v.d2InteriorCycles.length,0);
});

t('flagged synthetic second D2 seat frame still satisfies legacy settled-frame count',()=>{
 const r=fixture('D2');r.transition[0].frames[7].synthetic=true;
 const v=audit(r);noHW(v);A.ok(v.verified);A.equal(v.d2InteriorCycles.length,1);
});
for(const [name,i] of [['ready',1],['landing',6]])t('duplicate '+name+' acquisition still satisfies legacy settled-frame count',()=>{
 const r=fixture('D2'),f=r.transition[0].frames,a=f[i],b=f[i+1];b.ms=a.ms+2;
 for(const k of ['left','right','angle','cup'])b[k].sampleMs=a[k].sampleMs;
 const v=audit(r);noHW(v);A.ok(v.verified);A.equal(v.d2InteriorCycles.length,1);
});
}

// Experimental coverage only. Supply rows and selection out-of-band from the observer input.
// The caller must verify origin and calibration against physical records separately.
function coverage(input,rows,selection,requestedMove){
 const noHW={commandsIssued:0,physicalAccept:false};
 const fail=reason=>({verified:false,reason,cell:null,...noHW});
 const matching=Array.isArray(rows)?rows.filter(x=>x&&x.station===selection?.station&&x.axis===selection?.axis):[];
 if(matching.length!==1)return fail('AXIS_NOT_CONFIGURED');
 const row=matching[0], c=input?.approvedCalibration;
 if(![row.station,row.axis,row.orientation,row.calibration].every(v=>typeof v==='string'&&v.length)||
    row.orientation!==selection.orientation||row.calibration!==selection.calibration)return fail('AXIS_CONTEXT_MISMATCH');
 // This frozen observer's physical geometry and positive native half profile are D-only.
 if(row.face!=='D'||row.halfSign!==1)return fail('AXIS_GEOMETRY_UNSUPPORTED');
 if(!['D',"D'",'D2'].includes(requestedMove)||!Array.isArray(input?.transition)||
    input.transition.length!==1||input.transition[0]?.move!==requestedMove)return fail('NATIVE_SINGLE_MOVE_REQUIRED');
 const channels=['left','right','cup','angle','scan'];
 if(channels.some(k=>typeof row.channels?.[k]!=='string'||row.channels[k]!==c?.channels?.[k]))
    return fail('AXIS_CHANNEL_MISMATCH');
 const rec=input.transition[0], seen=Object.create(null);
 if(!Array.isArray(rec.frames))return fail('CREDIT_REQUIRES_FRESH_CHANNELS');
 for(const f of rec.frames){
  if(f?.synthetic===true||f?.injected===true)return fail('SYNTHETIC_FRAME_NOT_CREDITABLE');
  for(const k of channels.slice(0,4)){
   const ms=f?.[k]?.sampleMs;
   if(!Number.isSafeInteger(ms)||ms<=(seen[k]??-Infinity))return fail('CREDIT_REQUIRES_FRESH_CHANNELS');
   seen[k]=ms;
  }
 }
 const out=audit(input);
 if(!out.verified)return {...out,cell:null,...noHW};
 if(requestedMove==='D2'&&out.d2InteriorCycles.length!==1)return fail('NATIVE_HALF_INTERIOR_REQUIRED');
 return {...out,...noHW,cell:{station:row.station,axis:row.axis,move:requestedMove,
  degrees:requestedMove.endsWith("'")?-90:requestedMove.endsWith('2')?180:90}};
}

if(mode!=='characterize'){

const rows=Object.freeze([{station:'turntable-fixture',axis:'cup-y',face:'D',orientation:'fixture-fixed-D',calibration:'synthetic-cal-1',channels:Object.freeze({...fixture().approvedCalibration.channels}),halfSign:1}]);
const selection=Object.freeze({station:'turntable-fixture',axis:'cup-y',orientation:'fixture-fixed-D',calibration:'synthetic-cal-1'});
for(const move of ['D',"D'",'D2'])t('manifest isolates one structural row '+move,()=>{
 const r=coverage(fixture(move),rows,selection,move);noHW(r);A.ok(r.verified);
 A.deepEqual(r.cell,{station:'turntable-fixture',axis:'cup-y',move,degrees:move.endsWith("'")?-90:move.endsWith('2')?180:90});
});
for(const [name, mutate, reason] of [
 ['unconfigured axis',(x,c)=>c.axis='unknown','AXIS_NOT_CONFIGURED'],
 ['orientation mismatch',(x,c)=>c.orientation='other','AXIS_CONTEXT_MISMATCH'],
 ['calibration mismatch',(x,c)=>c.calibration='other','AXIS_CONTEXT_MISMATCH'],
 ['wrong angle source',(x,c)=>{x.approvedCalibration.channels.angle='other';for(const f of x.transition[0].frames)f.angle.channel='other'},'AXIS_CHANNEL_MISMATCH'],
 ['duplicate ready acquisition',x=>repeat(x,1),'CREDIT_REQUIRES_FRESH_CHANNELS'],
 ['duplicate landing acquisition',x=>repeat(x,6),'CREDIT_REQUIRES_FRESH_CHANNELS'],
 ['synthetic landing',x=>x.transition[0].frames[7].synthetic=true,'SYNTHETIC_FRAME_NOT_CREDITABLE'],
 ['two quarters',x=>{const a=fixture('D').transition[0];x.transition=[a,fixture('D',a.scanAfter.facelets,1,a.scanAfter.ms+1).transition[0]]},'NATIVE_SINGLE_MOVE_REQUIRED'],
 ['unrelated physical token',x=>x.transition[0].move='R2','NATIVE_SINGLE_MOVE_REQUIRED'],
])t('manifest rejects '+name,()=>{
 const r=fixture('D2'), c={...selection};mutate(r,c);
 const v=coverage(r,rows,c,'D2');noHW(v);A.equal(v.verified,false);A.equal(v.reason,reason);A.equal(v.cell,null);
});
function repeat(r,i){const f=r.transition[0].frames,a=f[i],b=f[i+1];b.ms=a.ms+2;for(const k of ['left','right','angle','cup'])b[k].sampleMs=a[k].sampleMs;}

}
