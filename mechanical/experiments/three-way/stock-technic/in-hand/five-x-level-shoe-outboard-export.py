#!/usr/bin/env python3
"""One true native 472-body candidate frame. The band is not modeled as stock."""
import argparse,importlib.util,json,math,re
from pathlib import Path
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('exportlib',H/'five-x-module-v2-export.py')
N=importlib.util.module_from_spec(s);s.loader.exec_module(N)

def mul(i,j):
    x,y,z,w=i
    a,b,c,d=j
    return [w*a+x*d+y*c-z*b,w*b-x*c+y*d+z*a,w*c+x*b-y*a+z*d,w*d-x*a-y*b-z*c]

def pack_objects(o):
    P=o['parts'];D={p['id']:p for p in P}
    gone=set();parts=[]
    for a,sg in [('x-p',1),('x-n',-1)]:
        prefix=a+'-level-'
        gone.update(prefix+k for k in ('fixed-band-pulley-axle','fixed-band-pulley-keeper-82','single-fixed-crossshaft-collar-70'))
        mirror=[0,1,0,0] if sg<0 else [0,0,0,1]
        def native(k,c,q,n):
            parts.append({'id':prefix+n,'part':k+'.dat','center':[c[0]*sg,c[1],c[2]*sg],'quat':mul(mirror,q),'added':True})
        def mimic(src,c,n,turn=False):
            base=D['x-p-level-'+src]
            q=base['quat']
            if turn:
                h=math.sqrt(.5);q=mul([-h,0,0,h],q)
            native(base['part'].replace('.dat',''),c,q,n)
        wheel_brace='fixed-band-second-half-key';collar='fixed-band-pulley-keeper-82'
        native('15462',[94.2,-32,16],[0,1,0,0],'inward-shoulder-15462')
        mimic(wheel_brace,[77,-40,16],'keyed-41677-arm-to-original-crossshaft')
        mimic(collar,[73,-40,16],'original-crossshaft-collar-relocated-x73')
        mimic(wheel_brace,[107.2,-32,16],'outboard-removable-41677',True)
        mimic(collar,[103.2,-32,16],'cover-inboard-collar')
        mimic(collar,[111.2,-32,16],'cover-outboard-collar')
        native('87083',[88.8,-32,8],[0,0,0,1],'outward-shoulder-87083')
    return [p for p in P if p['id'] not in gone]+parts

def export(input,root,out):
    raw=json.loads(input.read_text())
    assert raw['dy_mm']==-.4 and raw['layerCommits']==0 and raw['standMotionMm']==0
    P=pack_objects(raw)
    out_head=['0 FILE five-x-level-shoe-outboard-inspection.ldr','0 DIGITAL STOCK HOLD / SERVICE GATE AT LOW PARK -0.4 MM',
         '0 Native candidate, original centre stand supports and no layer commits. The belt is not simulated as stock.',
         '0 Turquoise: outboard service hardware. Green: original centre stand. Orange/blue: prior platform. No physical acceptance.']
    for p in P:
        i=p['id']
        if i=='actual-ev3-medium-moving-hub':continue
        color=2 if i.startswith('center-') else 25 if p.get('added') else 72
        if p.get('couponGroup')=='bar':color=1
        if i in {('x-'+s+'-level-'+t) for s in ('p','n') for t in ('inward-shoulder-15462','keyed-41677-arm-to-original-crossshaft','original-crossshaft-collar-relocated-x73','outboard-removable-41677','cover-inboard-collar','cover-outboard-collar','outward-shoulder-87083')}:color=3
        a={**p,'part':('99455.dat' if i=='actual-ev3-medium-housing' else p['part'].removesuffix('.dat')+'.dat')}
        out_head.extend(['0 QC '+i,N.ldu.line(a,color)])
    count=sum(x.startswith('1 ') for x in out_head);out_head.append('0 NOFILE')
    assert count==471
    db={};
    for f in [H/'five-x-level-shoe-stock-band-x96-inspection.mpd',H/'five-x-heel-short-inspection.mpd',root/'generated/mechanical/models/FB0-held.mpd']:
        for section in re.split(r'(?m)^0 FILE ',f.read_text())[1:]:
            part,_,body=section.partition('\n'); part=N.normal(part)
            if part.endswith('.dat') and part not in db:db[part]=[l for l in body.splitlines() if not l.startswith('0 NOFILE')]
    db['15462.dat']=(H/'five-stock-15462.dat').read_text().splitlines()
    seen=set()
    def visit(x):
        if x in seen:return
        seen.add(x)
        for dep in N.refs(db[x]):visit(dep)
    for x in N.refs(out_head):visit(x)
    for x in sorted(seen):out_head.extend(['0 FILE '+x,*db[x],'0 NOFILE'])
    out.write_text('\n'.join(out_head)+'\n')
    print(json.dumps({'part_roots':count,'definitions':len(seen),'native_only':True,'loose_ideal_band_omitted':True,'stand_motion_mm':0,'mechanical_acceptance':False}))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input',type=Path);a.add_argument('root',type=Path);a.add_argument('--output',type=Path,default=H/'five-x-level-shoe-stock-outboard-inspection.mpd');x=a.parse_args()
    export(x.input,x.root,x.output)
