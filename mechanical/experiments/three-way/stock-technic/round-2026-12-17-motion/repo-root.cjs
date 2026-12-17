'use strict';
const fs=require('node:fs'), path=require('node:path'), sha=require('node:crypto');
const root=process.env.QC_REPO_ROOT||path.resolve(__dirname,'../../../../..');
const allowed={
 'core/cube3.js':'9d90915f3bf67b3b73110c589447ad88a79f11657b4234d8952a686c585ffbc4',
 'turntable/mechanism.js':'4a726468144691440c93410c14741f8c0a0120b6b44d97552da28039a1ea30a2',
};
function load(relative){
 const p=path.join(root,'mechanical/experiments/three-way',relative);
 if(!Object.hasOwn(allowed,relative)||sha.createHash('sha256').update(fs.readFileSync(p)).digest('hex')!==allowed[relative])
   throw Error('Wrong frozen repository input: '+relative);
 return require(p);
}
module.exports={load};
