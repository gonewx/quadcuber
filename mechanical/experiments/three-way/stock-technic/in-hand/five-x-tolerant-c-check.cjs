'use strict';
const assert=require('assert/strict'),p=require('path'),fs=require('fs');
const root=process.argv[2]??'/tmp/qc-stock-base',read=n=>fs.readFileSync(p.join(__dirname,n),'utf8');
const pack=read('five-x-tolerant-c.mpd'), r=JSON.parse(read('five-x-tolerant-c-audit.json'));
assert.equal(r.stand_mm,0);assert.equal(r.commands_implemented,false);assert.equal(r.payload_transfer_allowed,false);
const qs=r.signed_y_requested_toe_angles;
assert.deepEqual(qs.map(x=>x.reference_cube_shift_y_mm),[-.25,0,.25]);
for(const z of qs){
 assert(z.compress_mm_relative_official_free_pose>3.8 && z.compress_mm_relative_official_free_pose<4);
 assert(z.virtual_torque_z_Nmm_for_unit_axial_spring_force<0);
 assert(z.strict_real_parts.every(p=>!p.classification.includes('unresolved')));
}
const base=JSON.parse(fs.readFileSync(p.join(root,'web/native-presentation.json'),'utf8'));
const {LDrawLoader,LDrawConditionalLineMaterial}=new Function(base.library+'\nreturn {LDrawLoader,LDrawConditionalLineMaterial};')();
const colors=fs.readFileSync(p.join(root,'web/candidate-colors.ldr'),'utf8');
const ids=[...pack.matchAll(/^0 FILE (.+)$/gm)].map(m=>m[1]);
let requests=0;global.fetch=()=>{++requests;throw Error('external loader');};
async function check(){
 const results=[];
 for(const [mode,expected] of [['capture-shoe-coupon.ldr',50],['free-shock-reference.ldr',1]]){
  const loader=new LDrawLoader();loader.setConditionalLineMaterial(LDrawConditionalLineMaterial);
  loader.setFileMap(Object.fromEntries(ids.map(n=>[n,n])));
  const txt=pack.replace(' capture-shoe-coupon.ldr\n',' '+mode+'\n').replace('\n','\n'+colors+'\n');
  const g=await new Promise((res,rej)=>loader.parse(txt,res,rej));
  assert.equal(g.children[0].children.length,expected);
  let triangles=0;g.traverse(m=>{if(m.isMesh)triangles+=(m.geometry.index?.count??m.geometry.attributes.position.count)/3;});
  assert(triangles>1000);results.push({mode,refs:expected,triangles});
 }
 assert.equal(requests,0);
 console.log(JSON.stringify({results,nativeRequests:requests,standMotion:0,actuation:false,loadedTransferAccepted:false,onlyUnloadedGeometry:true},null,2));
}
check().catch(e=>{console.error(e);process.exitCode=1;});
