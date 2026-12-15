'use strict';
// Stock-only X capture fixture, using the frozen single-palm cup and V3 shoes.
// Coordinates are RH Y-up mm, no electronic action is implemented here.
const fs=require('node:fs'),vm=require('node:vm'),p=require('node:path'),assert=require('node:assert/strict');
const cp=require('node:child_process');
const e=[0,0,0,1];
const q=(axis,d)=>[0,1,2].map(i=>i===axis?Math.sin(d*Math.PI/360):0).concat(Math.cos(d*Math.PI/360));
const qm=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c];
const cross=([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d];
function r(v,[x,y,z,w]){const a=[x,y,z],t=cross(a,v).map(x=>2*x),u=cross(a,t);return v.map((x,i)=>x+w*t[i]+u[i]);}
const path='mechanical/experiments/three-way/viewer/meshes.js';

function trace(facelets,diagnostic){
  assert.match(facelets,/^[URFDLB]{54}$/);
  const malformed=diagnostic?.sense?.stand!==undefined&&diagnostic.sense.stand!==0;
  function phase(id,x,locks){return {id,xWithdrawalMm:x,locks,standY:0,rollX:0,release:false,commit:false};}
  return {
    status:'HOLD',powerMode:'unpowered manual guide/lock candidate',powered:false,committed:0,facelets,
    reason:malformed?'CENTRE_ENVELOPE_CHANGED':'PHYSICAL_SUPPORT_AND_LOCK_NOT_PROVEN',
    phases:malformed?[phase('stop',40,false)]:[
      phase('fixed-palm-stand-up',40,false),phase('inspect-open-both',40,false),
      phase('inspect-seat-both',0,false),phase('inspect-insert-two-positive-locks',0,true),
      phase('hold-with-stand-up',0,true)],
  };
}
function build(root){
  const frozen=JSON.parse(cp.execFileSync(process.execPath,[p.join(__dirname,'five-x-coupling-source.cjs'),root],{maxBuffer:100*1024*1024}));
  const ctx={window:{}};vm.runInNewContext(fs.readFileSync(p.join(root,path),'utf8'),ctx);
  const catalog=ctx.window.QUADCUBER_MESHES,parts=[];
  const add=(id,part,center,quat=e,group='fixed',side=0)=>{
    const g=catalog[part]?.positions;assert.ok(g,'missing physical mesh '+part);
    const positions=[]; for(let i=0;i<g.length;i+=3)
      positions.push(...r(g.slice(i,i+3),quat).map((x,k)=>x+center[k]));
    parts.push({id,part:part+'.dat',center,quat,positions,group,side});
  };
  for(const part of [...frozen.inherited_capture,...frozen.shelves,...frozen.carry]){
    if(!part.id.startsWith('x-')||!/^x-[pn]-/.test(part.id)||frozen.removed.includes(part.id))continue;
    if(/(?:-bearing-bearer|-bearing-one-through|-shell-rim0-h-1|-motor|-pinion|-fixed-lock-cheek\d+|-capture-lock-)/.test(part.id))continue;
    const side=part.id.startsWith('x-p-')?1:-1;
    if(part.id.endsWith('-turntable-base')){
      add(part.id,'18939',part.center,qm(q(0,90*side),part.quat),'sliding',side);
    }else parts.push({...part,group:'sliding',side});
  }
  for(const s of [-1,1]){
    const prefix=s===1?'x-p':'x-n', mirror=s===1?e:q(1,180);
    const shop=(n,id,xyz,quat=e,group='fixed')=>add(prefix+'-'+n,id,r(xyz,mirror),qm(mirror,quat),group,s);
    for(const z of [-1,1]){
      // Fixed ring half only turned 90 degrees about X. Real outer bore mouths now Z=±20, Y=±8.
      shop('real-ring-bearer-'+z,'32525',[72,0,24*z],q(0,90),'sliding');
      for(const y of [-8,8])shop('real-ring-native-pin-'+z+'-'+y,'2780',[72,y,20*z],q(1,90),'sliding');
      // Drawbars on the outward face of each aligned bearer.
      shop('moving-drop-rail-'+z,'32525',[72,-24,32*z],q(0,90),'sliding');
      for(const y of [-24,-32])shop('moving-drop-pin-'+z+'-'+y,'2780',[72,y,28*z],q(1,90),'sliding');
      // 15100 has Y-axis 6-mm pin hole; its integrated pin points toward the drawbar.
      const eye=qm(q(0,90*z),q(2,-90));
      shop('moving-eye-'+z,'15100',[72,-48,40*z],eye,'sliding');
      shop('guide-rod-'+z,'3708',[92,-48,40*z]);
      for(const [xx,label] of [[56,'inner'],[128,'outer']]){
        shop('fixed-'+label+'-eye-'+z,'15100',[xx,-48,40*z],eye);
        shop('fixed-'+label+'-pillar-'+z,'40490',[xx,-80,32*z],q(0,90));
        for(const y of [-96,-104])shop('sole-pillar-pin-'+label+'-'+z+'-'+y,'2780',[xx,y,36*z],q(1,90));
      }
      for(const x of [50,62,122,134])
        shop('guide-retainer-'+z+'-'+x,'32123a',[x,-48,40*z],q(1,90));
      for(const y of [-96,-104])shop('sole-rail-'+z+'-'+y,'32278',[96,y,40*z],qm(q(0,90),q(1,90)));
      for(const x of [40,48])for(const y of [-96,-104])
        shop('palm-tie-pin-'+z+'-'+x+'-'+y,'2780',[x,y,44*z],q(1,90));
    }
    // The removable Z lock below the rods positively blocks carriage X pullout.
    // Moving tongue between fixed cheek faces; no lock represented during the stroke.
    shop('moving-lock-tongue','32523',[72,-64,-40],q(0,90),'sliding');
    for(const y of [-56,-64])
      shop('moving-lock-tongue-pin-'+y,'2780',[72,y,-36],q(1,90),'sliding');
    for(const z of [-48,-32])
      shop('fixed-lock-cheek-'+z,'32316',[72,-88,z],q(0,90));
    for(const y of [-96,-104])shop('fixed-lock-anchor-'+y,'6558',[72,y,-40],q(1,90));
    shop('locked-pin','32073',[72,-72,-40],q(1,90),'pin-locked-only');
    for(const z of [-54,-26])shop('locked-retainer-'+z,'32123a',[72,-72,z],e,'pin-locked-only');
    for(const z of [-1,1]){
      shop('palm-brace-'+z,'15100',[32,-104,40*z],z===1?q(1,-90):q(1,90));
      shop('palm-base-upright-'+z,'3706',[32,-115,40*z],q(2,90));
      for(const y of [-98,-130])shop('palm-base-stop-'+z+'-'+y,'32123a',[32,y,40*z],q(0,90));
    }
  }
  // The common frame mechanically connects the two side stations and the central stand.
  for(const z of [-1,1]){
    for(const y of [-96,-104])
      add('common-sole-'+z+'-'+y,'32278',[0,y,48*z],qm(q(0,90),q(1,90)));
    add('central-mount-rail-'+z,'32525',[0,-116,40*z],q(1,90));
    for(const y of [-116,-100]) add('central-guide-'+z+'-'+y,'32525',[0,y,8*z],q(1,90));
  }
  for(const x of [-32,32]){
    add('central-bottom-cross-'+x,'32525',[x,-124,0]);
    for(const z of [-8,8]){
      add('central-upright-'+x+'-'+z,'3707',[x,-106,z],q(2,90));
      for(const y of [-130,-94,-110])add('central-upright-retainer-'+x+'-'+z+'-'+y,'32123a',[x,y,z],q(0,90));
    }
  }
  for(const x of [-8,8])for(const z of [-8,8]){
    add('center-cap-'+x+'-'+z,'3713',[x,-32,z],q(0,-90));
    add('center-rod-'+x+'-'+z,'3708',[x,-76,z],q(2,90));
    for(const y of [-122,-94])add('center-rod-retainer-'+x+'-'+z+'-'+y,'32123a',[x,y,z],q(0,90));
  }
  return {source_mesh_sha256:frozen.mesh_sha256, units:'mm',axis:'RH_Y_UP',travel:40,parts};
}
exports.build=build; exports.trace=trace;
if(require.main===module)process.stdout.write(JSON.stringify(build(process.argv[2]??'/tmp/qc-stock-base')));
