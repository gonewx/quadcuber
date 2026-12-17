'use strict';
const fs=require('node:fs'), path=require('node:path'), A=require('node:assert/strict');
const {createHash}=require('node:crypto');
const root=path.resolve(process.argv[2]||path.join(__dirname,'../../../../../..'));
const file=path.join(root,'mechanical/experiments/three-way/four-arm/runtime.js');
A.equal(createHash('sha256').update(fs.readFileSync(file)).digest('hex'),
  '1838cafc3331f48a4ca154876544dac205473be2e1bbce0297cb7273f7b41730');
const R=require(file), e=R.engine(()=>({}));
const both=e.plan(['R']).context;
const onlyFB=R.advance(both,{type:'grip',arms:['R','L'],closed:false});
A.throws(()=>R.advance(onlyFB,{type:'grip',arms:['F','B'],closed:false}),/承重/);
const bothAgain=R.advance(onlyFB,{type:'grip',arms:['R','L'],closed:true});
const onlyRL=R.advance(bothAgain,{type:'grip',arms:['F','B'],closed:false});
A.equal(onlyRL.arms.B.roll,0);
A.ok(!onlyRL.arms.B.closed&&!onlyRL.arms.F.closed&&onlyRL.arms.R.closed&&onlyRL.arms.L.closed);
for(const q of [-1,1]){
 const s=R.advance(onlyRL,{type:'whole-flip',axis:'x',q});
 A.equal(s.arms.B.roll,0);
 A.ok(!s.arms.B.closed&&!s.arms.F.closed);
}
console.log(JSON.stringify({bothOpenedWithNoHoldingPairReject:true,
 B0OpenAfterAssumedRLCustodyAccepted:true,bothSignedWholeXFlipsLeaveB0Open:true,
 physicalCustodyOrReleaseProved:false,commandsIssued:0}));
