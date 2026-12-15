#!/usr/bin/env python3
"""Technic turntable and a single upper yoke. Native-part pose proposal, not a release."""
import argparse
from collections import Counter, deque
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FROZEN = ROOT / 'generated/mechanical/models/head-closed.mpd'
LDRAW_PATCH = HERE / 'assets/ldraw-32269'
CUBE_SIDE = 56.0
HALF = CUBE_SIDE / 2
FLIP_RISE = 24
PARK = 88
CUBE_RADIUS = HALF * math.sqrt(2)
I = [0, 0, 0, 1]


def rot(axis, deg):
    s = math.sin(math.radians(deg) / 2)
    q = [0.0, 0.0, 0.0, math.cos(math.radians(deg) / 2)]
    q['xyz'.index(axis)] = s
    return q


def mat(q):
    x, y, z, w = q
    return ((1-2*y*y-2*z*z, 2*x*y-2*z*w, 2*x*z+2*y*w),
            (2*x*y+2*z*w, 1-2*x*x-2*z*z, 2*y*z-2*x*w),
            (2*x*z-2*y*w, 2*y*z+2*x*w, 1-2*x*x-2*y*y))


def mmul(a, b):
    return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def to_orientation(q):
    return tuple(round(v) for row in mat(q) for v in row)


def unflat(a):
    return tuple(tuple(a[i:i+3]) for i in (0,3,6))


def orientations():
    """Shortest representative words for all whole-cube orientations from +X/+Y quarter-turns."""
    a0 = to_orientation(I)
    words, pending = {a0: ()}, deque([a0])
    ops = {k: mat(rot(k, 90)) for k in "xy"}
    while pending:
        m = pending.popleft()
        for name, a in ops.items():
            key = tuple(round(v) for row in mmul(a, unflat(m)) for v in row)
            if key not in words:
                words[key] = words[m] + (name,)
                pending.append(key)
    return words


def bottom_turn(world_y_degrees):
    """D clockwise is +90 about +Y, viewed outside the -Y face."""
    return {0: '', 1: 'D', 2: 'D2', 3: "D'"}[round(world_y_degrees / 90) % 4]


NODES = []


def root(name, parent=None, xyz=(0,0,0)):
    NODES.append({'id':name, 'parent':parent, 'position':list(xyz), 'quaternion':I})
    return name


def part(name, p, xyz, q=I, parent='frame', color=71, optional=False, note=None):
    datum = {'id':name,'parent':parent,'position':list(xyz),'quaternion':q,'partId':str(p),
             'meshId':str(p)+'.dat','color':color,'includeInBom':True}
    if str(p) == '50945':
        datum['meshId'] = '50945_nominal.dat'
        datum['geometryEvidence'] = 'stock-part revised nominal rubber mesh, not force data'
    if str(p) == '32269':
        datum['geometryEvidence'] = 'LDraw official 32269 with all recursive files, CC BY 4.0'
    if optional:
        datum['optional'] = True
    if note:
        datum['note'] = note
    NODES.append(datum)


def geometry():
    NODES.clear()
    root('frame')
    root('table', 'frame')
    root('input_drive', 'frame', (40,-48,0))
    root('arm_slide_stage', 'frame')
    root('arm_lift_stage', 'arm_slide_stage')
    root('arm_roll_stage', 'arm_lift_stage')
    # Closed bolt-path base. Each side layer has two crossing sites (8 friction pins).
    for x in [-48,48]:
        for y in [-72,-56]:
            part(f'base-side-{x}-{y}',32278,(x,y,0),color=0)
    for y in [-64]:
        for z in [-40,40]:
            part(f'base-cross-{y}-{z}',32278,(0,y,z),rot('y',90),color=0)
    for x in [-48,48]:
        for z in [-40,40]:
            for y in [-68,-60]:
                part(f'base-pin-{x}-{y}-{z}',2780,(x,y,z),rot('z',90),color=0)
    # Reinforced feet avoid letting the stock EV3 housing become the table support.
    for x in [-48,48]:
        for z in [-40,40]:
            for y in [-80,-88]:
                part(f'foot-{x}-{y}-{z}',32523,(x,y,z),color=0)
            part(f'foot-pin-{x}-{z}',6558,(x,-80,z),rot('z',90),color=1)
    # Fixed/rotating halves share the real LDraw turntable axis.
    part('fixed-ring',18939,(0,-48,0),color=72)
    part('rotating-ring',18938,(0,-48,0),parent='table')
    # Actual 8 mm hole spacing: the lower and upper ears share x=+/-16.
    for z in [-8,8]:
        for y,g in [(-56,'frame'),(-40,'table')]:
            part(f'ring-bearer-{z}-{y}',32525,(0,y,z),[.5,.5,.5,.5],g,
                 color=72 if g=='frame' else 7)
            for x in [-16,16]:
                part(f'ring-pin-{x}-{y}-{z}',2780,(x,y,z/2),rot('y',90),g,color=0)
    # Seat is built from thick liftarms. Their top is y=-28. No ordinary bricks.
    for x in [-24,-16,-8,0,8,16,24]:
        part(f'seat-{x}',32524,(x,-32,0),parent='table',color=14)
    # Ordinary Technic right-angle connector ties deck to transverse ring bearer:
    # the exact two-axis mating and accessibility are tracked as open in the audit.
    for x in [-24,24]:
        for z in [-16,16]:
            part(f'seat-angle-{x}-{z}',6536,(x,-36,z),rot('z',90),parent='table',color=0)
    # Short opposing lips are perpendicular to yoke fingers. y_max=-20.0.
    for z in [-32,32]:
        part(f'bottom-lip-{z}',32524,(0,-24,z),rot('y',90),parent='table',color=4)
        for x in [-24,24]:
            part(f'bottom-lip-anchor-{x}-{z}',32526,(x,-40,z),rot('y',0 if z>0 else 180),
                 parent='table',color=14,note='Proposed connection: check pin axes and cup against gear stack physically.')
    part('pinion-20',32269,(0,0,0),rot('x',90),parent='input_drive',
         color=72,note='Official Technic 20T: 40 mm theoretical center distance. Real LDraw gear; contact pattern under load unverified.')
    part('motor-drive-axle',4519,(40,-56,0),rot('z',90),color=0)
    part('motor-table',95658,(40,-64,0),rot('z',90),color=15,
         note='Table shaft has known 40 mm axis spacing; offset motor bracket / body clearance not released.')
    # Structural gantry: two visible Technic frames, tied by braced base members.
    for x in [-48,48]:
        part(f'tower-{x}',64179,(x,-36,-48),rot('z',90),color=72)
        part(f'tower-track-{x}',32278,(x,-12,-52),color=0)
    part('tower-tie',32278,(0,-20,-48),rot('y',90),color=0)
    part('roll-axle',3706,(56,0,0),parent='arm_roll_stage',color=0,
         note='Trunnion right-side – CAD placement, no matched bearing and power linkage yet.')
    # One U yoke, with two supported side rails and four nominal pad contacts.
    for x in [-48,48]:
        part(f'yoke-side-{x}',32525,(x,16,-8),parent='arm_roll_stage',color=1)
    part('yoke-back',32278,(0,16,-44),rot('y',90),'arm_roll_stage',color=1)
    for x in [-35,35]:
        for z in [-16,16]:
            part(f'pad-wheel-{x}-{z}',42610,(x,8,z),parent='arm_roll_stage',color=72)
            part(f'pad-tire-{x}-{z}',50945,(x,8,z),parent='arm_roll_stage',color=0,
                 note='Nominal contact only; axle locking / preload / retention gate not closed.')
    # Second actuator is reserved for the yoke. It is not a hidden third actuator.
    part('motor-arm',95658,(72,-16,-64),I,color=15,optional=True,
         note='Location allowance for motor #2; a physical sequencer/cam must realize the lift/roll/return stages.')
    return [dict(n) for n in NODES]


def pose(table=0, slide=PARK, rise=0, roll=0):
    return dict(table=table, drive=-3*table, arm_slide=slide, arm_lift=rise, arm_roll=roll)


def frame(t, p, contact, cube_q=I, y=0, turn=None, moves=(), warning=None, mode=None):
    cube = {'position':[0,y,0], 'quaternion':cube_q}
    if turn is not None:
        cube['turn'] = {'axis':'y','side':-1,'degrees':turn}
    if moves:
        cube['moves'] = list(moves)
    f = {'tMs':t,'pose':p,'cube':cube,'contact':contact}
    if mode:
        f['mode'] = mode
    if warning:
        f['warning'] = warning
    return f


def scene():
    nodes = geometry()
    joints = [
        {'id':'table','nodeId':'table','type':'revolute','axis':[0,1,0],'min':-180,'max':180},
        {'id':'drive','nodeId':'input_drive','type':'revolute','axis':[0,1,0],'min':-540,'max':540},
        {'id':'arm_slide','nodeId':'arm_slide_stage','type':'prismatic','axis':[0,0,-1],'min':0,'max':PARK},
        {'id':'arm_lift','nodeId':'arm_lift_stage','type':'prismatic','axis':[0,1,0],'min':0,'max':FLIP_RISE},
        {'id':'arm_roll','nodeId':'arm_roll_stage','type':'revolute','axis':[1,0,0],'min':0,'max':90},
    ]
    yaw = {'id':'whole-yaw','label':'① 整方转 90°','frames':[
        frame(0,pose(),'压头在停车位；托盘支撑并限位。',mode='PARK'),
        frame(1500,pose(table=90),'托盘带动整个魔方；层指令不变。',rot('y',90),mode='PARK'),
    ]}
    flip_open = '翻转为目标运动。夹持保持、抬升导轨、单轴机械顺序器未通过；不能据此带电。'
    flip = {'id':'flip-reseat','label':'② 翻面 90°并重新落座','frames':[
        frame(0,pose(),'托盘支撑，转台锁住。',mode='PARK',warning=flip_open),
        frame(650,pose(slide=0),'U 形夹头接触两侧；须核实已夹住。',mode='CAPTURE'),
        frame(1350,pose(slide=0,rise=FLIP_RISE),'夹头抬升24mm后，离开矮边。',y=FLIP_RISE,mode='CLEAR'),
        frame(2450,pose(slide=0,rise=FLIP_RISE,roll=90),'夹头与整方绕世界 +X 翻90°。',rot('x',90),FLIP_RISE,mode='ROLL'),
        frame(3250,pose(slide=0,roll=90),'方正落座，托面接住后再放。',rot('x',90),mode='RESEAT'),
        frame(3900,pose(roll=90),'夹头侧向退开，魔方不跟走。',rot('x',90),mode='RETREAT'),
        frame(4600,pose(),'回到停车位；整方姿态已变。',rot('x',90),mode='PARK')
    ]}
    layer = {'id':'turn-bottom','label':'③ 扣上两层，只拧底层','frames':[
        frame(0,pose(),'转台停止，魔方支承在矮杯。',mode='PARK'),
        frame(650,pose(slide=0),'扣头固定上两层；反扭矩回到底架。',mode='HOLD'),
        frame(1530,pose(table=90,slide=0),'转台只拖底层，不转整方。',turn=90,mode='LAYER'),
        frame(1580,pose(table=90,slide=0),'D 层到位，停稳后才能退夹头。',moves=('D',),mode='HOLD'),
        frame(2200,pose(table=90),'已停稳，放开扣头。',moves=('D',),mode='PARK')
    ]}
    return {'id':'turntable','label':'单臂 + 转台','status':'真实件布局 / 动作几何概念，带载禁用',
            'description':'单大 EV3 + 手拨；双大 EV3 是自动化目标。中 EV3 仅是可选扫描，不参与上述动作。',
            'units':'mm','axes':'RH_Y_UP','cube':56,'cubeCenter':[0,0,0],'nodes':nodes,'joints':joints,
            'actions':[yaw,flip,layer],'physicalAcceptance':False,
            'modes':[{'id':'manual','label':'1 大 EV3 + 手拨定位'},
                     {'id':'dual','label':'2 大 EV3：机械自动化目标'},
                     {'id':'scan','label':'中 EV3：可选扫描，不参与复原机构'}]}


def verify():
    # Dedicated analytic bounds only; no claim for whole-machine triangles.
    ag = {'flip_table_gap_mm':round(FLIP_RISE - CUBE_RADIUS - (-20.0), 4),
          'arm_lower_slice_gap_mm':round((8-7) - (-CUBE_SIDE/6), 4),
          # longest active yoke longitudinal part at z=-8±43.6
          'park_yaw_gap_mm':round(PARK - (-8+43.6) - CUBE_RADIUS, 4),
          'reseat_side_corridor_mm':round((35-7) - (24+3.6), 4),
          'cup_nominal_side_play_mm':round(2*((32-3.6)-HALF), 4)}
    return {'scope':'analytic design envelopes for the cube, low lips, pads and yoke. Native-mesh full-body verification is NOT asserted.',
            'analytic':ag,'orientation_count':len(orientations()),
            'unverified':['pivot and slide carrier/actual pin axes','roll capture and drive mode sequencer',
                          'installation path and shifting motor bracket under load','full fork/table/frame mesh sweep including wire loom',
                          'hard rim, tooth engagement, real friction, preload, retention and safe fault modes']}


def mpd_defs():
    groups = {}
    for line in FROZEN.read_text(encoding='utf-8').splitlines():
        if line.startswith('0 FILE '):
            group = line[7:].lower().replace('\\','/')
            groups[group] = [line]
        elif not line.startswith('0 NOFILE'):
            groups[group].append(line)
    for p in sorted(LDRAW_PATCH.rglob('*.dat')):
        name='/'.join(p.relative_to(LDRAW_PATCH).parts[1:]).lower()
        groups[name]=['0 FILE '+name]+p.read_text(encoding='utf-8-sig').splitlines()
    return groups


def vector(m,p):
    return tuple(sum(a*b for a,b in zip(r,p)) for r in m)


def compose(ma,pa,mb,pb):
    return mmul(ma,mb),tuple(a+b for a,b in zip(pa,vector(ma,pb)))


def export_mpd(path, pose_spec=None):
    """Embed the needed recursive raw LDraw definitions, including documented gear source."""
    transform = {'frame':(mat(I),(0,0,0))}
    model_pose = pose() if pose_spec is None else pose_spec
    p = model_pose
    joints = {'table':(rot('y',p['table']),(0,0,0)),
              'input_drive':(rot('y',p['drive']),(0,0,0)),
              'arm_slide_stage':(I,(0,0,-p['arm_slide'])),
              'arm_lift_stage':(I,(0,p['arm_lift'],0)),
              'arm_roll_stage':(rot('x',p['arm_roll']),(0,0,0))}
    cv = ((1,0,0),(0,-1,0),(0,0,-1))
    files, top = mpd_defs(), ['0 FILE '+path.name.removesuffix('.mpd')+'.ldr',
        '0 TURN TABLE STUDY - NOT FOR POWERED VALIDATION',
        '0 MPD embeds native parts, with original individual LDraw authors and license headers.',
        '0 View package records CAD pose only: mount, braces, preload and sequencer not released.']
    need = {}
    def include(name):
        if name in need:
            return
        if name not in files:
            raise ValueError('Native LDraw dependency absent: '+name)
        need[name] = files[name]
        for row in files[name]:
            t = row.split()
            if t and t[0]=='1':
                include(' '.join(t[14:]).lower().replace('\\','/'))
    for n in geometry():
        name, parent = n['id'], n['parent']
        if parent is None:
            continue
        base = compose(*transform[parent],mat(n['quaternion']),n['position'])
        if name in joints:
            q, offset = joints[name]
            base = compose(*base,mat(q),offset)
        transform[name] = base
        if 'partId' not in n:
            continue
        if n.get('optional'):
            top.append('0 // optional second EV3 large motor, target mode')
        partfile = n['meshId']
        include(partfile)
        m,w = base
        ml = mmul(cv,mmul(m,cv))
        w = tuple(v/.4 for v in vector(cv,w))
        top.append(' '.join(['1',str(n['color']),*(f'{v:.8g}' for v in w),
                   *(f'{v:.8g}' for row in ml for v in row),partfile]))
    path.write_text('\n'.join(top+['0 NOFILE']+sum([rows+['0 NOFILE'] for rows in need.values()],[]))+'\n',encoding='utf-8')


def build(out):
    s = scene()
    (out/'scene.js').write_text('QUADCUBER_3D.register('+json.dumps(s,ensure_ascii=False,separators=(',',':'))+');\n',encoding='utf8')
    (out/'verification.json').write_text(json.dumps(verify(),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (out/'orientations.json').write_text(json.dumps([{'matrix':k,'path':v} for k,v in orientations().items()],indent=2)+'\n',encoding='utf8')
    bom = Counter((n['partId'],n['color'],'optional' if n.get('optional') else 'base') for n in s['nodes'] if n.get('includeInBom'))
    with (out/'bom.csv').open('w',encoding='utf8',newline='') as fp:
        w = csv.writer(fp)
        w.writerow(['part_id','ldraw_color','mode','nominal_mapped_qty','source_limit'])
        for (pid,col,mode),qty in sorted(bom.items()):
            w.writerow([pid,col,mode,qty,'native instance in geometry layout; complete build not released'])
    export_mpd(out/'turntable-study.mpd')
    # Second MPD for deterministic clamp-to-layer fixture inspection without browser.
    export_mpd(out/'turntable-hold.mpd', pose(slide=0))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=HERE)
    args=p.parse_args()
    build(args.output)
