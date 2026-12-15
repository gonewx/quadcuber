/* Create a single, double-clickable HTML without fetch, modules or a server. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const output=process.argv[2];
assert(output,'Usage: node viewer/build-offline.cjs /absolute/path/QuadCuber-3D.html');
const safe=file=>fs.readFileSync(file,'utf8').replace(/<\/script/gi,'<\\/script');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8').replace(/<script defer src="([^"]+)"><\/script>/g,(_,src)=>'<script>\n'+safe(path.join(root,src))+'\n</script>');
const attribution=['THREE-LICENSE','LDRAW-NOTICES.txt','../core/vendor/LICENSE'].map(file=>fs.readFileSync(path.join(__dirname,file),'utf8')).join('\n\n');
const esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
fs.writeFileSync(output,html.replace('</main>', '<details><summary>资产来源与许可</summary><pre style="white-space:pre-wrap">'+esc(attribution)+'</pre></details></main>'));
console.log('Offline HTML: '+fs.statSync(output).size+' bytes');
