'use strict';
// Reports offline solver behavior for two fixed inputs; this is not mechanical replay.
const A=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), {createHash}=require('node:crypto');
const root=path.resolve(process.argv[2]||'.','mechanical/experiments/three-way/core');
for(const [f,id] of Object.entries({'cube3.js':'61ae4be4fa911e753d1843d88f2f06c0fa38af99','vendor/cube.js':'01d706be7d7a91313d3490f21636e958d0098652','vendor/solve.js':'d263e3aa2989b6798ac5b208351e3263b9c8527c'})){
 const b=fs.readFileSync(path.join(root,f));
 A.equal(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex'),id,f);
}
const C=require(path.join(root,'cube3.js'));
(async()=>{
 const fixtures=[
  ['A','LRBRUDRLDLBUDRUDLFBFFBFLDRLFBBFDUBDRUDDULLLRRRUFBBFUFU'],
  ['B','LDDRUUULLBFRRRFRRURUUDFDDBDLUBFDBFBRDUFLLLURFFFBLBBBDL']
 ];
 A.notEqual(fixtures[0][1],fixtures[1][1]);
 const cases=[];
 for(const [id,facelets] of fixtures){
  A.equal(C.validateState(facelets).valid,true);
  A.notEqual(facelets,C.SOLVED);
  const moves=await C.solve(facelets);
  A.ok(Array.isArray(moves)&&moves.length>0);
  A.equal(C.applyMoves(facelets,moves),C.SOLVED);
  cases.push({id,facelets,moves,moveCount:moves.length,solve:'PASS',stickerReplay:'PASS'});
 }
 console.log(JSON.stringify({scope:'OFFLINE_MATH_ONLY',cases,stockMechanicalReplay:'NOT_RUN: no full same-revision action chain verified',physicalTrials:'NOT_RUN_BY_THIS_TOOL'},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
