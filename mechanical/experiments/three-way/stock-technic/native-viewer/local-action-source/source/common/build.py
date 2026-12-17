#!/usr/bin/env python3
"""Build a single offline HOLD reader from the recorded native stock MPDs."""
import argparse,hashlib,html,json,re
from native_geometry import NativeGeometry
from pathlib import Path
HERE=Path(__file__).resolve().parent
FILE=re.compile(r'(?im)^0\s+FILE[ \t]+([^\r\n]+)[\r\n]+')
MULTISPACE=re.compile(r'[ \t]+')
def key(x):return x.strip().replace('\\','/').lower()
def json_literal(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
def model(source,root,tag):
    h=list(FILE.finditer(source))
    if not h:raise ValueError(f'{tag}: missing native MPD sections')
    raw={}
    for i,m in enumerate(h):
        k=key(m[1]);end=h[i+1].start() if i+1<len(h) else len(source)
        data=source[m.end():end].strip('\r\n')
        if k in raw and raw[k]!=data:raise ValueError(f'{tag}: duplicate MPD block {k}')
        raw[k]=data
    root=key(root) if root else key(h[0][1])
    state={}
    chosen=[]
    counts={}
    if not root.endswith(('.ldr','.mpd')):raise ValueError(f'{tag}: root is not an assembly: {root}')
    def refs(k):
        if k not in raw:raise ValueError(f'{tag}: missing local dependency {k}')
        out=[]
        for line in raw[k].splitlines():
            u=line.strip()
            if not u.startswith('1 '):continue
            s=u.split(maxsplit=14)
            if len(s)!=15:raise ValueError(f'{tag}: bad type-1 line in {k}: {line}')
            out.append(key(s[14]))
        return out
    def visit(k):
        if state.get(k)==1:raise ValueError(f'{tag}: MPD dependency cycle at {k}')
        if state.get(k)==2:return counts[k]
        state[k]=1;chosen.append(k)
        v=[(name,visit(name)) for name in refs(k)]
        counts[k]=1 if k.endswith('.dat') else sum(z for _,z in v)
        state[k]=2
        return counts[k]
    leaves=visit(root)
    if not leaves:raise ValueError(f'{tag}: no stock shapes')
    # Normalize only equivalent case and separators, preserve author comments and triangle/transform text.
    def block(k):
        lines=[]
        for q in raw[k].splitlines():
            if q.lstrip().startswith('1 '):
                s=q.strip().split(maxsplit=14);q=' '.join(s[:14]+[key(s[14])])
            lines.append(q)
        return '0 FILE '+k+'\n'+'\n'.join(lines)+'\n'
    blocks=[block(k) for k in chosen]
    return dict(mpd=''.join(blocks),blocks=blocks,roots=len(refs(root)),leaves=leaves,
                files=len(chosen),root=root,rawsha=hashlib.sha256(source.encode()).hexdigest())
def witness_geometry(blocks,highlights):
    """For the rendered mesh only, tint exactly located root instances; preserve original exports."""
    lines=blocks[0].splitlines()
    seen=set()
    for i in range(1,len(lines)-1):
        label=lines[i].removeprefix('0 ').strip()
        if not lines[i].startswith('0 ') or label not in highlights:continue
        parts=lines[i+1].split(maxsplit=14)
        h=highlights[label]
        if label in seen or len(parts)!=15 or parts[0]!='1' or parts[14]!=h['part']:
            raise ValueError(f'invalid or duplicate display witness {label}')
        if not re.fullmatch(r'0x2[a-f0-9]{6}',h['color']):raise ValueError(f'invalid witness color {label}')
        parts[1]=h['color']
        lines[i+1]=' '.join(parts)
        seen.add(label)
    if seen!=set(highlights):raise ValueError(f'missing display witness: {set(highlights)-seen}')
    return ['\n'.join(lines)+'\n',*blocks[1:]]
def escape_script(s):return re.sub(r'</script','<\\\\/script',s,flags=re.I)
def build(manifest,inputs,repo,out):
    d=json.loads(manifest.read_text())
    pool=[];by={};ng=NativeGeometry()
    for family in d['families']:
        for v in family['variants']:
            for frame in v['samples']:
                name=frame.pop('file'); p=inputs/name
                source=p.read_bytes().decode('utf-8-sig')
                t=model(source,frame.get('root'),name)
                if frame.get('leaves') is not None and frame['leaves']!=t['leaves']:
                    raise ValueError(f'{name}: expected {frame["leaves"]}, found {t["leaves"]} native leaves')
                if frame.get('sha') and frame['sha']!=t['rawsha']:raise ValueError(f'{name}: frozen source hash changed')
                blocks=[]
                raw_blocks=t.pop('blocks')
                draw_blocks=witness_geometry(raw_blocks,frame['drawWitness']) if 'drawWitness' in frame else raw_blocks
                frame['indexed']=ng.frame(draw_blocks,t['root'],audit_overlay='auditTriangles' in frame)
                if frame.get('auditTriangles',0)!=frame['indexed'].get('auditTriangles',0):
                    raise ValueError(f'{name}: frozen audit surface size mismatch')
                if frame['indexed']['instances'] != t['leaves']:raise ValueError(f'{name}: indexed part count mismatch')
                for b in raw_blocks:
                    if b not in by:by[b]=len(pool);pool.append(b)
                    blocks.append(by[b])
                frame.update({k:v for k,v in t.items() if k!='mpd'},parts=blocks)
    d['mpdBlocks']=pool; d['nativeGeometry']=ng.geometry
    native=json.loads((repo/'web/native-presentation.json').read_text())
    colors=(repo/'web/candidate-colors.ldr').read_text()
    d['palette']={code:rgb for code,rgb in re.findall(r'\bCODE\s+(\d+)\s+VALUE\s+#([a-f0-9]{6})',colors,re.I)}
    license=(repo/'web/vendor/THREE-LICENSE').read_text()
    source='\n'.join([native['library'],(HERE/'viewer.js').read_text()])
    markup=(HERE/'index.template.html').read_text()
    for k,v in {'CSS':(HERE/'viewer.css').read_text(),'PAYLOAD':json_literal(d),'SCRIPT':escape_script(source),
                'LICENSE':html.escape(license)}.items():
        markup=markup.replace(f'{{{{{k}}}}}',v,1)
    if re.search(r'\{\{(CSS|PAYLOAD|SCRIPT|LICENSE)\}\}',markup):
        raise ValueError('unreplaced build token')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(markup)
    print(f'{out} · {out.stat().st_size:,} 字节 · {len(pool)}个去重原厂/模型块')
def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--models',type=Path,default=HERE/'input')
    p.add_argument('--manifest',type=Path,default=HERE/'manifest.json')
    p.add_argument('--output',type=Path,default=HERE/'QuadCuber-原厂三案-离线审阅.html')
    a=p.parse_args()
    build(a.manifest,a.models,a.repo,a.output)
if __name__=='__main__':main()
