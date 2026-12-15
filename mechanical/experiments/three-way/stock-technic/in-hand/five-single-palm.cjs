#!/usr/bin/env node
/* Single-palm sample: independent read-only check of actual inherited CAD + proposed 20/60 drive.
   Does not modify the original scene or emit a layer_turn_complete event. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),a=require('node:assert/strict');
const root=process.argv[2]??'/tmp/qc-stock-base';
const repo=rel=>path.join(root,rel);
const old='mechanical/experiments/three-way/in-hand/model.js';
const ctx={QUADCUBER_3D:{register:scene=>ctx.scene=scene}};
vm.runInNewContext(fs.readFileSync(repo(old),'utf8'),ctx,{filename:old});
const find=id=>{const p=ctx.scene.nodes.find(n=>n.id===id);a.ok(p,id);return p;};
const gear=find('layer-pinion'), ring=find('layer-turntable-ring'), fixed=find('layer-ring-base');
a.equal(gear.partId,'3648b.dat');a.equal(ring.partId,'18938.dat');a.equal(fixed.partId,'18939.dat');
const delta=gear.position.map((x,i)=>x-ring.position[i]);
const radius=Math.hypot(...delta);a.equal(radius,40);
const diameter=(N,module=1)=>N*module;
const separation=(a,b)=>(diameter(a)+diameter(b))/2;
a.equal(separation(60,24),42);a.equal(separation(60,20),radius);
const stock=repo('mechanical/experiments/three-way/turntable/assets/ldraw-32269/parts/32269.dat');
a.match(fs.readFileSync(stock,'utf8'),/^0 Technic Gear 20 Tooth Double Bevel/m);
const live=ctx.QC_IN_HAND;
const U=live.planMove({move:'U'}),R=live.planMove({move:'R'});
a.equal(U.blocker.id,'STATION-EVIDENCE-MISSING');a.equal(R.blocker.id,'HANDOFF-ENDSTOP-DRIVE-MISSING');
const other=live.planSequence({moves:['U','R']});a.equal(other.completed,0);
const C=56,clearance=56.8, radiusCube=C/Math.sqrt(2);
const slack=(Math.asin(clearance/(C*Math.SQRT2))-Math.PI/4)*180/Math.PI;
const yPivot=[0,48,0],pinionAxis=[0,48,-40];
const frames=[
  {name:'start',ring_math_y_deg:0},
  {name:'U reference',ring_math_y_deg:-90},
  {name:'return from U',ring_math_y_deg:0},
  {name:"U' reference",ring_math_y_deg:90},
  {name:'return from U prime',ring_math_y_deg:0}
].map(f=>({...f,pinion_math_y_deg:-3*f.ring_math_y_deg,cube_state:'unchanged CAD ruler'}));
const scope='Digital endpoint inspection, not torque, tooth contact, mounting or physical validation; no layer is logically committed.';
const p={
  source:old,status:'HOLD_PHYSICAL',scope, stockOnly:true, arm:'X/Z palm and central U socket',
  old:{gear:gear.partId,ring:ring.partId,axialCenterDistanceMm:radius,idealExternalCenterDistanceMm:42},
  proposed:{gear:'32269.dat',ring:ring.partId,fixedHalf:fixed.partId,
    idealExternalCenterDistanceMm:40,pitchRatio:3,ringAxis:{normal:[0,1,0],centerMm:yPivot},
    pinionAxis:{normal:[0,1,0],centerMm:pinionAxis},localCandidatePinionNode:{...gear,partId:'32269.dat',meshId:'32269.dat'},
    localAxisProvenOnly:true,retainsCenterSupport:true,lowerSleevePositiveLockRequired:true,mediumEv3MountUnmodeled:true},
  apertureNominal:{edgeMm:C,apertureMm:clearance,centredGapPerSideMm:(clearance-C)/2,
    cubeSweepRadiusMm:radiusCube,freeAngleOneSideDeg:slack},
  gates:{U:U.blocker,R:R.blocker,logicAdvanced:false,stickerCommits:0},
  frames
};
a.equal(p.frames[1].pinion_math_y_deg,270);a.equal(p.frames[3].pinion_math_y_deg,-270);
console.log(JSON.stringify(p,null,2));

