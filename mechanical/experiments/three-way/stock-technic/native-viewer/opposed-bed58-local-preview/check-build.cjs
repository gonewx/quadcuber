'use strict';
// Actual generated page data only; tests graph and inline source, not a fake browser.
const assert=require('node:assert/strict'),fs=require('node:fs'),crypto=require('node:crypto');
const graph=require('./graph.js');
const [pageFile,auditFile,jsOut]=process.argv.slice(2);
const raw=fs.readFileSync(pageFile),audit=JSON.parse(fs.readFileSync(auditFile));
assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),audit.htmlSHA256);
const page=raw.toString('utf8'),scripts=[...page.matchAll(/<script(?: [^>]*)?>([\s\S]+?)<\/script>/g)].map(m=>m[1]);
assert.equal(scripts.length,2);
assert.ok(page.includes("connect-src 'none'")&&!/<script[^>]+\bsrc=/i.test(page));
for(const k of ['data-bed-cut="bedCross:-8"','data-bed-cut="bedCross:8"','id="bed-next"','id="bed-prev"'])assert.ok(page.includes(k));
assert.ok(scripts[1].includes('.setMatrixAt(i,mat(r))')&&scripts[1].includes('x.group.visible=presentIDs.has(key)'));
const data=JSON.parse(scripts[0]),test=graph(data),nodes=Object.keys(data.roots);
assert.equal(nodes.length,58);assert.equal(data.credits.length,61);assert.equal(data.edges.length,74);
assert.equal(data.bedSHA256,audit.assemblySHA256);assert.equal(audit.realBrowserExecuted,false);
for(const [cuts,count,left,right] of [
 [[],2,58,58],[['bedCross:-8'],1,57,57],[['bedCross:8'],1,57,57],[['bedCross:-8','bedCross:8'],0,28,28]
]){
 const row=test.view(cuts);
 assert.equal(row.connected,count>0);assert.equal(row.visible.length,58-cuts.length);
 assert.equal(row.routes.length,count);assert.deepEqual([row.leftCount,row.rightCount],[left,right]);
 for(const q of row.routes){
  assert.deepEqual(q.path,data.reference[q.cross.split(':')[1]]);assert.equal(q.path.length,25);
  assert.equal(q.path[0],'-1:MHardFace');assert.equal(q.path[24],'1:MHardFace');
  assert.ok(cuts.every(x=>!q.path.includes(x)));
 }
 assert.deepEqual(row.visible,nodes.filter(n=>!cuts.includes(n)));
 console.log('cuts='+JSON.stringify(cuts)+' paths='+count+' visible='+row.visible.length+' components '+left+'/'+right);
}
assert.throws(()=>test.view(['old-Outboard50']),/未知/);
assert.throws(()=>test.view(['bedCross:8','bedCross:8']),/未知/);
fs.writeFileSync(jsOut,scripts[1]);
