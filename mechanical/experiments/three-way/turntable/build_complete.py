#!/usr/bin/env python3
"""Build the complete experimental turntable machine, using native Technic assets."""
from collections import Counter
import json
import math
import csv
import subprocess
from pathlib import Path

import design as d

HERE=Path(__file__).resolve().parent
AMPD=HERE/'assets/native-extra.mpd'
A=(-48,-48)
B=(-32,-96)


def evidence_library():
    out={}
    names=['50450','87761','32270','95650','95648']
    for name in names:
        root=HERE/'assets'/('ldraw-'+name)
        for p in sorted(root.rglob('*.dat')):
            norm='/'.join(p.relative_to(root).parts[1:]).lower()
            if norm not in out:
                out[norm]=p.read_text(encoding='utf-8-sig').splitlines()
    return out


def read_mpd(p):
    out={}
    for row in p.read_text(encoding='utf8').splitlines():
        if row.startswith('0 FILE '):
            k=row[7:].replace('\\','/').lower()
            out[k]=[row]
        elif not row.startswith('0 NOFILE'):
            out[k].append(row)
    return out


def native():
    files=d.mpd_defs()
    files.update(read_mpd(AMPD))
    return files


def qmul(a,b):
    x,y,z,w=a; u,v,t,k=b
    return [w*u+x*k+y*t-z*v,w*v-x*t+y*k+z*u,w*t+x*v-y*u+z*k,w*k-x*u-y*v-z*t]


def parts():
    core=[n for n in d.geometry() if n['id']=='frame' or n['id'] in ('table','input_drive') or n['parent'] in ('table','input_drive')
          or n['id'] in ('fixed-ring','motor-table','motor-drive-axle') or n['id'].startswith(('ring-bearer','ring-pin'))]
    d.NODES[:]=core
    P=d.part; N=d.root; I=d.I; R=d.rot
    zbeam=I; xbeam=R('y',90); ybeam=R('x',90)
    pin_y=R('z',90); pin_z=R('y',90)
    # Lower closed foundation plus paired tower frames. Foundation top does not rely on gear hubs.
    for x in [-72,72]:
        for z in [-88,16]:
            P(f'foundation-{x}-{z}',32278,(x,-72,z),zbeam,color=0)
            P(f'foundation-low-{x}-{z}',32278,(x,-88,z),zbeam,color=0)
    for z in [-120,-48,0,48]:
        for side in [-1,1]:
            for y in [-80,-64]:
                P(f'cross-bed-{side}-{y}-{z}',32525,(40*side,y,z),xbeam,color=72)
        for x in [-72,-8,8,72]:
            P(f'cross-pin-{x}-{z}',6558,(x,-76,z),pin_y,color=1)
    for x in [-56,56]:
        for y in [-16,-48]:
            P(f'outer-rear-frame-{x}-{y}',64179,(x,y,-96),R('z',90),color=72)
        for z in [-96,-48]:
            P(f'outer-y-brace-{x}-{z}',40490,(x,-40,z),ybeam,color=0)
            for y in [-56,-32,-16]:
                P(f'tower-side-pin-{x}-{y}-{z}',2780,(x+4*math.copysign(1,x),y,z),color=0)
    for y in [-56,-24,8]:
        for x in [-32,32]:
            P(f'back-cross-rig-{x}-{y}',32525,(x,y,-120),xbeam,color=72)
    for x in [-72,72]:
        for z in [-112,32]:
            P(f'foot-{x}-{z}',32524,(x,-96,z),zbeam,color=0)
    # Crank pivots and matched follower. Same coordinates as mechanism.linkage().
    N('crank-root','frame',(0,*A)); N('follower-root','frame',(0,*B))
    P('input-cross-shaft',50450,(0,0,0),parent='crank-root',color=0)
    P('follower-cross-shaft',50450,(0,0,0),parent='follower-root',color=0)
    for x in [-64,64]:
        P(f'input-link-{x}',32524,(x,0,24),zbeam,'crank-root',4)
        P(f'input-pin-{x}',6558,(x,0,48),parent='crank-root',color=1)
        P(f'input-bush-{x}',3713,(x+8*math.copysign(1,x),0,0),R('y',90),'crank-root',71)
    for x in [-72,72]:
        P(f'follower-link-{x}',32525,(x,0,40),zbeam,'follower-root',14)
        P(f'follower-pin-{x}',6558,(x,0,80),parent='follower-root',color=1)
        P(f'follower-bush-{x}',3713,(x+8*math.copysign(1,x),0,0),R('y',90),'follower-root',71)
    P('motor-rocker',95658,(112,*A),R('x',180),color=15,note='2nd EV3 large motor, coupled to A input axle at common support axis; shaft/coupler fit needs physical check.')
    # Measured three coordinate rows on the model are projections of one physical crank position.
    N('center-y','frame');N('center-z','center-y');N('coupler','center-z')
    for x in [-64,64]:
        for z in [-16,0]:
            P(f'coupler-post-{x}-{z}',32525,(x,-8,z),ybeam,'coupler',1)
        for y in [-48,-32,24,32]:
            P(f'coupler-tie-{x}-{y}',32523,(x,y,-8),zbeam,'coupler',1)
        for z in [-48,-32]:
            P(f'coupler-upper-{x}-{z}',40490,(x,24,z),ybeam,'coupler',1)
        for y in [40,48]:
            P(f'carrier-side-{x}-{y}',32525,(x,y,-40),zbeam,'coupler',1)
        for y,z in [(-48,0),(-32,-16),(40,-48),(48,-48)]:
            P(f'coupler-pin-{x}-{y}-{z}',2780,(x+4*math.copysign(1,x),y,z),parent='coupler',color=0)
    for x in [-32,32]:
        for y in [40,48]:
            P(f'carrier-bridge-{x}-{y}',32525,(x,y,-64),xbeam,'coupler',1)
    # Third actuator, same type as existing Geekservo. Opposed horizontal racks constrain both jaws.
    N('jaw-pinion','coupler',(0,48,-52))
    P('jaw-12t',32270,(0,0,0),I,'jaw-pinion',72)
    P('jaw-servo','geekservo',(0,48,-76),R('x',90),'coupler',15,
      note='Existing grey Geekservo, separate from the two EV3 motors; schematic servo horn/spline.')
    for sign,label,height in [(-1,'left',54),(1,'right',42)]:
        node=f'jaw-{label}'; N(node,'coupler')
        P(f'jaw-rack-{label}',87761,(0,height,-52),I if sign>0 else R('x',180),node,0)
        for z in [-48,-24,0]:
            P(f'jaw-rod-{label}-{z}',32525,(44*sign,40,z),zbeam,node,72)
        P(f'jaw-rod-front-{label}',32523,(44*sign,40,14),zbeam,node,72)
        P(f'jaw-stop-{label}',32316,(32*sign,8,0),zbeam,node,14,
          note='One centered 5L hard stop, ends at z=±19.6. It avoids the cup lip at y=-20 after 90° roll. Verify real load and tolerances.')
        for z in [-8,8]:
            P(f'jaw-finger-{label}-{z}',32316,(40*sign,24,z),ybeam,node,4)
            P(f'jaw-wheel-{label}-{z}',42610,(35*sign,8,z),parent=node,color=72)
            P(f'jaw-tire-{label}-{z}',50945,(35*sign,8,z),parent=node,color=0)
            P(f'jaw-pad-axle-{label}-{z}',32062,(35*sign,8,z),pin_z,node,0)
            for y in [16,32]:
                P(f'jaw-joint-{label}-{y}-{z}',2780,(40*sign,y,z),parent=node,color=0)
        for z in [-48,-32]:
            P(f'jaw-track-rear-{label}-{z}',32523,(44*sign,40,z),xbeam,node,72)
    # Hardware feedback mounting concept as actual parts (not used by digital simulation).
    P('touch-clamp-left',95648,(-72,56,-76),R('z',90),'coupler',0,note='Feedback fixture candidate. Independent left switch measures actuation limit only; does not measure clamping force.')
    P('touch-clamp-right',95648,(72,56,-76),R('z',-90),'coupler',0,note='Feedback fixture candidate. Servo/rack stop input, requires independently measured clamping and slack checks.')
    P('touch-cup-home',95648,(0,-64,-96),R('x',90),color=0,note='Independent cup index mounting option. Seating/contact confirmation still requires bench qualification.')
    # Rear left overhead mast gives the optional scanner an unobstructed initial U-face line.
    for x in [-96,-80]:
        for y in [-48,48]:
            P(f'scan-mast-{x}-{y}',32278,(x,y,-72),ybeam,color=71,optional=True)
    for y in [80,88]:
        P(f'scan-outrigger-{y}',32278,(-48,y,-72),xbeam,color=71,optional=True)
        P(f'scan-track-{y}',32278,(0,y,-32),zbeam,color=71,optional=True)
    P('scan-colour',95650,(0,88,-8),R('x',-90),color=15,optional=True,
      note='Optional geometric scan window. Check focal range, calibrated samples and unobstructed optical cone; this is not an automated scanning cycle.')
    return [dict(n) for n in d.NODES]


def joints():
    def j(id,name,kind,axis,lo,hi):
        return {'id':id,'nodeId':name,'type':kind,'axis':axis,'min':lo,'max':hi}
    return [
        j('table','table','revolute',[0,1,0],-360,720),
        j('drive','input_drive','revolute',[0,1,0],-2160,1080),
        j('crank','crank-root','revolute',[1,0,0],-90,0),
        j('follower','follower-root','revolute',[1,0,0],-120,120),
        j('carriage_y','center-y','prismatic',[0,1,0],-0.5,40),
        j('carriage_z','center-z','prismatic',[0,0,1],-8,8),
        j('carriage_roll','coupler','revolute',[1,0,0],0,90),
        j('jaw_left','jaw-left','prismatic',[-1,0,0],0,16),
        j('jaw_right','jaw-right','prismatic',[1,0,0],0,16),
        j('jaw_gear','jaw-pinion','revolute',[0,0,1],0,153),
    ]


def demo():
    js="""
const m=require('./mechanism.js');const I=[0,0,0,1],q=(r,a)=>r==='x'?[Math.sin(a*Math.PI/360),0,0,Math.cos(a*Math.PI/360)]:[0,Math.sin(a*Math.PI/360),0,Math.cos(a*Math.PI/360)];
const base=m.initial();
const frame=(s,tMs,contact,mode,cube={position:[0,0,0],quaternion:I,moves:[]})=>({tMs,contact,mode,pose:m.geom(s),cube});
const yaw=[0,30,60,90].map((a,i)=>frame({...base,deckDeg:a},i*360,'夹头张开，杯带整方转。','PARK',{position:[0,0,0],quaternion:q('y',a),moves:[]}));
const fbase={...base,deckDeg:90};const fi=[frame(fbase,0,'先经夹持微抬，空杯转到90°侧唇翻转专用位；本段从已落座开始。','PARK'),frame({...fbase,jaw:0},220,'舵机对置齿条夹住。','HOLD')];
for(let a=0;a<=90;a+=3){const f=m.linkage(a);fi.push(frame({...fbase,crank:a,jaw:0},240+12*a,'双侧四杆闭合，夹住整方翻滚。','ROLL',{position:[0,...f.center],quaternion:q('x',f.roll),moves:[]}));}
for(let a=90;a>=0;a-=3)fi.push(frame({...fbase,crank:a},1530+8*(90-a),'方已落座，夹头张开，空架返回。','RECOVER',{position:[0,0,0],quaternion:q('x',90),moves:[]}));
const layer=m.compileMove(base,{seq:0,move:'D',actionId:'preview-d'});
let t=0, fs=[];for(const event of layer.events){for(const frame of event.frames)fs.push({...frame,tMs:t+frame.tMs});t=(fs.at(-1)?.tMs??t)+20;}
console.log(JSON.stringify([{id:'whole-yaw',label:'① 整方转90°',frames:yaw},{id:'flip-reseat',label:'② 四杆夹持翻面、落座和复位',frames:fi},{id:'turn-bottom',label:'③ 保持上两层，拧底层再恢复',frames:fs}]));
"""
    return json.loads(subprocess.check_output(['node','-e',js],cwd=HERE,text=True))


def scene():
    return {'id':'turntable','label':'单臂＋转台','units':'mm','axes':'RH_Y_UP','cube':56,
            'cubeCenter':[0,0,0],'nodes':parts(),'joints':joints(),'actions':demo(),
            'status':'完整数字动作链 / 真实零件候选布局 / 实物未验',
            'description':'大EV3×2分别驱动低杯和双侧四杆；已有Geekservo经对置齿条夹持，不把夹指伪装成两台马达中的自由轴。支持与限位为模型反馈。',
            'physicalAcceptance':False,'feedbackMode':'synthetic_thresholds_not_sensor_io',
            'modes':[{'id':'auto','label':'2×EV3 大 + 1×Geekservo（自动化候选）'},
                     {'id':'one','label':'1×EV3 大 + 手拨台架（断电手操作）'},
                     {'id':'scan','label':'可选扫描观察位，未验证焦距/归位'}]}


def write_mpd(nodes,joints_,files,out,values):
    need={}; T={}; K={j['nodeId']:j for j in joints_}
    H=((1,0,0),(0,-1,0),(0,0,-1))
    top=['0 FILE turntable-complete.ldr','0 Experimental complete-machine candidate, not for powered use.',
         '0 CC BY LDraw authors/headers preserved in native blocks.']
    def add(name):
        if name in need:return
        need[name]=files[name]
        for row in files[name]:
            t=row.split()
            if t and t[0]=='1':add(' '.join(t[14:]).replace('\\','/').lower())
    for n in nodes:
        m,w=d.mat(n['quaternion']),n['position']
        if n['id'] in K:
            j=K[n['id']]; v=values.get(j['id'],0)
            if j['type']=='revolute':
                a=next(i for i,v in enumerate(j['axis']) if v)
                m=d.mmul(m,d.mat(d.rot('xyz'[a],v*j['axis'][a])))
            else:
                w=tuple(x+y for x,y in zip(w,d.vector(m,tuple(v*a for a in j['axis']))))
        if n['parent'] in T:
            m,w=d.compose(*T[n['parent']],m,w)
        T[n['id']]=(m,w)
        if 'meshId' not in n:continue
        part=n['meshId'];add(part)
        mm=d.mmul(H,d.mmul(m,H));p=tuple(v/.4 for v in d.vector(H,w))
        top.append(' '.join(['1',str(n['color']),*(f'{v:.8g}' for v in p),*(f'{v:.8g}' for row in mm for v in row),part]))
    out.write_text('\n'.join(top+['0 NOFILE']+sum([rows+['0 NOFILE'] for rows in need.values()],[]))+'\n',encoding='utf8')


def build():
    s=scene()
    (HERE/'scene.js').write_text('QUADCUBER_3D.register(Object.assign('+json.dumps(s,ensure_ascii=False,separators=(',',':'))+',{engine:globalThis.TurntableMechanism}));\n',encoding='utf8')
    c=Counter((n['partId'],n['color'],'optional' if n.get('optional') else 'complete_layout')
              for n in s['nodes'] if n.get('includeInBom'))
    with (HERE/'bom.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['part_id','ldraw_color','scope','layout_instance_count','limit'])
        for k,v in sorted(c.items()):w.writerow([*k,v,'verify pin fit, tolerances, wiring and load before purchase/build'])
    def stage(n):
        k=n['id']; q=n['parent']
        if k.startswith('scan-'):return 9
        if k.startswith('touch-'):return 8
        if q in ('jaw-left','jaw-right','jaw-pinion') or k in ('jaw-servo',):return 7
        if q=='coupler':return 6
        if q in ('crank-root','follower-root') or k=='motor-rocker':return 5
        if k.startswith(('outer-','tower-side-','back-cross-')):return 4
        if q=='table':return 3
        if q=='input_drive' or k.startswith(('fixed-ring','ring-','motor-table','motor-drive-')):return 2
        return 1
    labels=['闭环底架及四脚','固定齿盘与转台驱动','底杯地板与低限位','双塔及横撑',
            'A/B共轴双侧四杆','只随四杆运动的夹头框','对置齿条和独立夹指驱动',
            '反馈安装候选','可选扫描安装']
    steps=[{'step':i,'label':name,'nominal_part_placements':[n for n in s['nodes'] if 'partId' in n and stage(n)==i]} for i,name in enumerate(labels,1)]
    (HERE/'assembly-layout.json').write_text(json.dumps({'limit':'Coordinate placement only; insertion, stackup, gear contact, and physical acceptance not verified.', 'steps':steps},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    files=native()
    write_mpd(s['nodes'],s['joints'],files,HERE/'turntable-study.mpd',{'jaw_left':16,'jaw_right':16,'jaw_gear':152.79})
    write_mpd(s['nodes'],s['joints'],files,HERE/'turntable-hold.mpd',{})
    print(len(s['nodes']),sum(c.values()),len({k[0] for k in c}),len(s['actions']))


if __name__=='__main__':
    build()
