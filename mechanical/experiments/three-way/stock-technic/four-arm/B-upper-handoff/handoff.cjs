'use strict';
const A=require('node:assert/strict'),P=require('node:path');
const repo=P.resolve(process.argv[2]||P.join(__dirname,'../../../../../..'));
const R=require(P.join(repo,'mechanical/experiments/three-way/four-arm/runtime.js'));
let s=R.initial(),stages=[];
function go(k){
 s=R.advance(s,k);
 stages.push([k.type,s.drop,s.keys,s.arms.B.roll,s.arms.F.roll,s.arms.B.closed,s.arms.F.closed]);
}
go({type:'index-keys',in:true});go({type:'insert'});
go({type:'empty-roll',end:{B:0}});go({type:'empty-roll',end:{F:0}});
A.throws(()=>R.advance(s,{type:'index-keys',in:false}),/承重/);
go({type:'grip',arms:['F','B'],closed:true});
go({type:'index-keys',in:false});go({type:'tray',drop:40.8});
// Hypothetical observation admission. Neither original firmware nor old keys supply these observations.
const admitB=o=>o.highSupport && o.bothKeysPositive
 && o.cagePhysicallyClear && o.bothJawsReallyOpen && o.measurementFresh;
const admitDrop=o=>o.highSupport && o.bothKeysPositive && o.mechanicalB0
 && o.workLatchConfirmed && o.actualBothJawsHeld && o.measurementFresh;
const good={highSupport:true,bothKeysPositive:true,cagePhysicallyClear:true,bothJawsReallyOpen:true,
 measurementFresh:true,mechanicalB0:true,workLatchConfirmed:true,actualBothJawsHeld:true};
A.ok(admitB(good));A.ok(admitDrop(good));
for(const f of ['highSupport','bothKeysPositive','cagePhysicallyClear','bothJawsReallyOpen','measurementFresh'])
 A.equal(admitB({...good,[f]:false}),false);
for(const f of ['highSupport','bothKeysPositive','mechanicalB0','workLatchConfirmed','actualBothJawsHeld','measurementFresh'])
 A.equal(admitDrop({...good,[f]:false}),false);
console.log(JSON.stringify({oldDigitalOnly:stages,deficientShiftCasesRejected:5,deficientDropCasesRejected:6,
 sourceOfPhysicalObservationsStillMissing:true,commandsIssued:0},null,2));
