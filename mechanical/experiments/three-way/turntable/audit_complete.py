#!/usr/bin/env python3
"""Native-mesh witnesses + analytic lip bounds, separated from physical acceptance."""
import itertools
import json
import math
import os
from pathlib import Path
import subprocess

import numpy as np
import design as d
import build_complete as b
import audit_native as a

HERE=Path(__file__).resolve().parent
a.RAW=b.native()
a.mesh_points.cache_clear()
N=b.parts()
J={j['nodeId']:j for j in b.joints()}
E=.05
THREE=np.eye(3)
GEO={n['id']:a.mesh_points(n['meshId'])@a.CV for n in N if 'meshId' in n}


def layout(pose,select=lambda n:True):
    space={}
    for n in N:
        m=np.array(d.mat(n['quaternion']))
        v=np.array(n['position'],float)
        j=J.get(n['id'])
        if j:
            g=pose.get(j['id'],0)
            if j['type']=='prismatic':
                v=v+m@np.array(j['axis'])*g
            else:
                k=next(i for i,t in enumerate(j['axis']) if t)
                m=m@np.array(d.mat(d.rot('xyz'[k],g*j['axis'][k])))
        pm,pv=space.get(n['parent'],(THREE,np.zeros(3)))
        m=pm@m
        v=pm@v+pv
        space[n['id']]=(m,v)
        if n['id'] in GEO and select(n):
            yield n['id'],GEO[n['id']]@m.T+v


def signed_box(points, center, rot, lo=(-28,-28,-28), hi=(28,28,28)):
    local=(points-center)@rot
    ll=np.array(lo);hh=np.array(hi)
    if (local.max(0)<ll-E).any() or (local.min(0)>hh+E).any():
        # Exact separation along a cube face normal is conservative, while nearest stand-off needs more axes.
        face_gap=np.maximum(ll-local.max(0),local.min(0)-hh).max()
        return -float(face_gap),None
    dv=np.minimum(local-ll,hh-local)
    i=int(dv.min(1).argmax())
    return float(dv[i].min()),points[i].tolist()


def stats(windows):
    out={}
    for window,frames,spec in windows:
        seen=0; bypart={}; rough={}
        for f in frames:
            seen+=1
            cube=f['cube']
            pos=np.array(cube['position'])
            q=d.mat(cube['quaternion'])
            ext=np.array(q)
            turn=cube.get('turn')
            inside=[('whole',ext)]
            if turn:
                tq=d.mat(d.rot(turn['axis'],turn['degrees']))
                i='xyz'.index(turn['axis']);side=turn['side']
                cut=(-28,28); middle=28/3
                lo=[-28]*3;hi=[28]*3;lo[i],hi[i]=(cut[0],-middle) if side<0 else (middle,cut[1])
                otherlo=[-28]*3;otherhi=[28]*3;otherlo[i],otherhi[i]=(-middle,cut[1]) if side<0 else (cut[0],middle)
                parts=[('moving',ext@np.array(tq),lo,hi),('static',ext,otherlo,otherhi)]
            else:
                parts=[('whole',ext,[-28]*3,[28]*3)]
            for nm,v in layout(f['pose'],spec):
                for side,rot,lo,hi in parts:
                    gap,p=signed_box(v,pos,rot,lo,hi)
                    key=nm+'/'+side
                    if gap>bypart.get(key,{}).get('signed_depth_mm',-999):
                        bypart[key]={'signed_depth_mm':round(gap,4),
                                     'tMs':f['tMs'],'point_mm':None if p is None else [round(x,4) for x in p]}
        order=sorted(bypart.items(),key=lambda x:x[1]['signed_depth_mm'],reverse=True)
        out[window]={'poses':seen,'closest_model_points':dict(order[:12]),
                     'strict_inside_witnesses':dict((n,v) for n,v in order if v['signed_depth_mm']>E)}
    return out


def payload():
    js="""
const m=require('./mechanism.js'),I=[0,0,0,1],q=a=>[Math.sin(a*Math.PI/360),0,0,Math.cos(a*Math.PI/360)],base=m.initial();
function f(crank,deck,t,jaw=0){const z=m.linkage(crank);return {tMs:t,pose:m.geom({...base,crank,deckDeg:deck,jaw}),cube:{position:[0,...z.center],quaternion:q(z.roll),moves:[]}};}
const session=m.compileMove(base,{move:'U',seq:0,actionId:'audit'});
const actionByName={};for(const e of session.events){if(!actionByName[e.type])actionByName[e.type]=[];actionByName[e.type].push(...e.frames.filter((_,i,a)=>i%3===0||i===a.length-1));}
console.log(JSON.stringify({old: Array.from({length:901},(_,i)=>f(i/10,0,i)),
  flipped: Array.from({length:901},(_,i)=>f(i/10,90,i)),
  lifted: Array.from({length:181},(_,i)=>f(20,2*i,2*i)),actionByName,
  check:[...Array(901)].map((_,i)=>m.linkage(i/10))}));
"""
    return json.loads(subprocess.check_output(['node','-e',js],text=True,cwd=HERE))


def machine_pair_candidates(frames):
    def which(name):
        if name.startswith(('jaw-','input-link-','follower-link-','coupler-','carrier-','touch-clamp-')):return 'moving'
        if name.startswith(('outer-rear-frame','outer-y-brace','back-cross-rig','motor-rocker','motor-table','cross-bed')):return 'fixed'
        if name.startswith(('bottom-lip','seat-','rotating-ring','pinion-20')):return 'tray'
        return None
    groups={n['id']:which(n['id']) for n in N}
    allhits={}
    for f in frames:
        boxes={nm:(v.min(0),v.max(0)) for nm,v in layout(f['pose'],lambda n:groups[n['id']] is not None)}
        m=[(nm,bx) for nm,bx in boxes.items() if groups[nm]=='moving']
        o=[(nm,bx) for nm,bx in boxes.items() if groups[nm] in ('fixed','tray')]
        for i,(l,h) in m:
            for j,(l2,h2) in o:
                diff=np.minimum(h,h2)-np.maximum(l,l2)
                value=float(diff.min())
                if value<=E:continue
                key=i+'/'+j
                if value>allhits.get(key,{}).get('overlap_mm',0):
                    allhits[key]={'overlap_mm':round(value,4),'tMs':f['tMs']}
    return dict(sorted(allhits.items(),key=lambda x:-x[1]['overlap_mm']))


def main():
    data=payload()
    lip=lambda n:n['id'].startswith('bottom-lip-') and 'anchor' not in n['id']
    seat=lambda n:n['parent']=='table'
    targets=lambda n: not n.get('optional',False)
    phase=['turn_whole_x','recover_rocker','reorient_y','lift_for_reindex','empty_cup_home','reseat','turn_layer','approach']
    action=[(key,data['actionByName'][key],targets) for key in phase if key in data['actionByName']]
    data0=[('previous_lips_along_z_SOURCE_REJECTED',data['old'],lip),
          ('chosen_lips_along_x',data['flipped'],lip),
          ('chosen_cup_and_anchors',data['flipped'],seat),
          ('mid_lift_20_empty_cup_full_revolution',data['lifted'],seat)]
    results=stats(data0+action)
    pairs={key:machine_pair_candidates(data['actionByName'][key][::2]) for key in phase if key in data['actionByName']}
    previous=json.loads((HERE/'mesh-evidence.json').read_text(encoding='utf8'))
    old_pairs={f'{action}/{pair}':'Previous entities/path removed. No inference about their replacement components; check current AABB matrix.'
        for action,x in previous['results'].items() for pair in x['arm_to_table_or_frame_aabb_candidates']}
    slopes=data['check']
    min_figure_floor=min(z['center'][0]-28*(abs(math.sin(math.radians(z['roll'])))+
                                              abs(math.cos(math.radians(z['roll'])))) for z in slopes)
    res={'scope':'Native LDraw surface vertices and face centroids sampled against nominal 56-mm cube. Per-cube signed depths are witnesses, not whole-machine clearance. Drive-to-drive, fixture-to-fixture, skin force, wiring and tactile feedback remain unverified.',
         'independent_lip_constraint':'In quarter-indexed flip pose, both lip inner faces lie beyond ±28.4 mm in the X non-rotating world coordinate; the ideal cube stays in X=[-28,28]. Analytic guaranteed 0.4 mm separation from those 2 lip parts, before tolerances.',
         'min_nominal_floor_y_mm':round(min_figure_floor,5),
         'crank_sample_deg':0.1,
         'empty_table_sample_deg':2,'digital_numerical_acceptance':False,
         'parts_and_layout_acceptance':False,'physical_acceptance':False,
         'previous_aabb_candidates_trace':old_pairs, 'aabb_only_current_pairs_requires_narrow_phase':pairs,
         'results':results}
    (HERE/'complete-evidence.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:{'poses':v['poses'],'hits':len(v['strict_inside_witnesses']),
             'largest':next(iter(v['strict_inside_witnesses'].items()),None)} for k,v in results.items()}))

if __name__=='__main__':main()
