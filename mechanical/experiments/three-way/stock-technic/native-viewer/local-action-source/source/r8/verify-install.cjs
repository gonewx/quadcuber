const nodefs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const prior=path.join(__dirname,'..','qc-r8-source-stations-local','verify-local-viewer.cjs');
let h=nodefs.readFileSync(prior,'utf8');
h=h.split('const delay=ms')[0];
h=h.replace("const begin=src.indexOf('/* Review only.',split);","assert.match(text,/R8 R翼 · 3706 真轴馈入/,'existing R8 tray display has no same-version shaft branch');\nconst begin=src.indexOf('/* Review only.',split);");
h+=nodefs.readFileSync(path.join(__dirname,'assertions.cjs'),'utf8');
vm.runInThisContext('(function(require,__dirname){'+h+'\n})',{filename:'r8-actual-html-install-verification.cjs'})(require,__dirname);
