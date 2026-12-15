#!/usr/bin/env python3
"""Native stock MPD for one inspected frame, no positive acceptance."""
import argparse,importlib.util,json,math,re
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
def imp(name,file):
    s=importlib.util.spec_from_file_location(name,H/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
n=imp('native_export','five-x-module-v2-export.py')
a=imp('mesh_stocks','five-x-heel-assets.py')
def qm(a,b):
    x,y,z,w=a;A,B,C,D=b
    return [w*A+x*D+y*C-z*B,w*B-x*C+y*D+z*A,w*C+x*B-y*A+z*D,w*D-x*A-y*B-z*C]
def output(root,d,summary,path):
    row=next(x for x in summary['signed_corner_sample'] if x['offset_mm']==[.5,.25,-.5])
    assert d['standMotionMm']==0 and d['commits']==0
    t=['0 FILE five-x-heel-inspection.ldr','0 DIGITAL STOCK HOLD / NO POWER / NO CUBE ACTION OR LOAD ACCEPTANCE',
       '0 One sample only [X +0.50,Y +0.25,Z -0.50] mm; ideal cube not part of the model.',
       '0 Centre stand remains as in A2. Orange and blue are changed structural and moving stock pieces.',
       '0 Rubber belt installed geometry is not rendered, cannot infer preload or friction.']
    for o in d['parts']:
        if o['id']=='actual-ev3-medium-moving-hub':continue
        P=o['center'];q=o['quat'];pid=o['part'].removesuffix('.dat')+'.dat'
        if o['id']=='actual-ev3-medium-housing':pid='99455.dat'
        col=2 if o['id'].startswith(('center-','central-')) else 25 if o['added'] else 72
        if (turn:=o.get('turnBy')):
            angle=row['four_angles_deg'][turn]*o['localZ']*o['side']*math.pi/180
            c,s=math.cos(angle),math.sin(angle)
            x,y,z=np.asarray(P)-o['pivot'];P=(np.asarray([x,c*y-s*z,s*y+c*z])+o['pivot']).tolist()
            q=qm([math.sin(angle/2),0,0,math.cos(angle/2)],q);col=1
        t.extend(['0 QC '+o['id'],n.ldu.line({**o,'center':P,'quat':q,'part':pid},col)])
    t.append('0 NOFILE')
    lib={}
    for t0 in [(H/'five-x-tolerant-a.mpd').read_text(),(root/'generated/mechanical/models/FB0-held.mpd').read_text(),a.content({o['part'].removesuffix('.dat') for o in d['parts']})]:
        for b in re.split(r'(?m)^0 FILE ',t0)[1:]:
            name,_,data=b.partition('\n');name=n.normal(name)
            if name.endswith('.dat') and name not in lib:lib[name]=[l for l in data.splitlines() if l!='0 NOFILE']
    seen=set()
    def walk(k):
        if k in seen:return
        seen.add(k)
        for r in n.refs(lib[k]):walk(r)
    for k in n.refs(t):walk(k)
    for k in sorted(seen):t.extend(['0 FILE '+k,*lib[k],'0 NOFILE'])
    path.write_text('\n'.join(t)+'\n')
    print(json.dumps({'visualized_pose_mm':row['offset_mm'],'instances':sum(1 for l in t[:t.index("0 NOFILE")] if l.startswith('1 ')),
                      'native_definitions':len(seen),'unresolved':0,'stand_motion_mm':0,'layer_commits':0,'angle_deg':row['four_angles_deg']}))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path);p.add_argument('summary',type=Path)
    p.add_argument('--root',type=Path,default=H.parents[4]);p.add_argument('--output',type=Path,default=H/'five-x-heel-inspection.mpd')
    A=p.parse_args();output(A.root,json.loads(A.input.read_text()),json.loads(A.summary.read_text()),A.output)
