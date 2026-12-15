#!/usr/bin/env python3
"""Deterministic mesh sampling. Reports witnesses and candidates, never clearance certification."""
import argparse
import functools
import itertools
import json
import math
from pathlib import Path

import numpy as np

import design as d

GROUPS = {'table':'table','arm_roll_stage':'arm','input_drive':'pinion'}
CV = np.diag([.4,-.4,-.4])
RAW = d.mpd_defs()
EPSILON = .05


@functools.lru_cache(None)
def mesh_points(name):
    """Official type 3/4 polygon vertices and polygon centroids, recursively transformed."""
    chunks = []
    for line in RAW[name]:
        t = line.split()
        if not t:
            continue
        if t[0]=='1':
            part=' '.join(t[14:]).lower().replace('\\','/')
            vertices=mesh_points(part)
            if len(vertices):
                chunks.append(vertices @ np.array([float(v) for v in t[5:14]]).reshape(3,3).T
                              + np.array([float(v) for v in t[2:5]]))
        if t[0] in ('3','4'):
            polygon=np.array([float(v) for v in t[2:]]).reshape(-1,3)
            chunks.append(polygon)
            chunks.append(polygon.mean(axis=0,keepdims=True))
    return np.unique(np.concatenate(chunks).round(5),axis=0) if chunks else np.empty((0,3))


def lerp(a,b,t):
    return (1-t)*np.array(a)+t*np.array(b)


def frames(action):
    for i,(a,b) in enumerate(itertools.pairwise(action['frames'])):
        n=max(1,math.ceil(max(abs(b['pose'][j]-v) for j,v in a['pose'].items() if j!='drive')/2))
        for k in range(n+1):
            if i and not k:
                continue
            t=k/n
            p={j:float((1-t)*v+t*b['pose'][j]) for j,v in a['pose'].items()}
            crown=lerp(a['cube']['quaternion'],b['cube']['quaternion'],t)
            crown/=np.linalg.norm(crown)
            center=lerp(a['cube']['position'],b['cube']['position'],t)
            ms=int(round((1-t)*a['tMs']+t*b['tMs']))
            yield ms,p,center,crown


def machine(sc,p):
    cache={}
    poses={
        'table':(d.rot('y',p['table']),(0,0,0)),
        'input_drive':(d.rot('y',p['drive']),(0,0,0)),
        'arm_slide_stage':(d.I,(0,0,-p['arm_slide'])),
        'arm_lift_stage':(d.I,(0,p['arm_lift'],0)),
        'arm_roll_stage':(d.rot('x',p['arm_roll']),(0,0,0)),
    }
    for v in sc['nodes']:
        parent=cache.get(v['parent'],(np.eye(3),np.zeros(3),'frame'))
        m=parent[0]@np.array(d.mat(v['quaternion']))
        xyz=parent[0]@np.array(v['position'])+parent[1]
        group=GROUPS.get(v['id'],parent[2])
        if v['id'] in poses:
            q,tr=poses[v['id']]
            xyz=xyz+m@np.array(tr)
            m=m@np.array(d.mat(q))
        cache[v['id']]=(m,xyz,group)
        if 'meshId' in v:
            pts=(mesh_points(v['meshId'])@CV)@m.T+xyz
            yield v['id'],group,pts


def signed_box_gap(p, q):
    plo, phi=p
    qlo, qhi=q
    v=np.maximum(plo-qhi,qlo-phi)
    return np.linalg.norm(np.maximum(v,0)) if any(v>=0) else -float(min(-v))


def cube_inside_points(points, center, matrix, lo, hi):
    local=(points-center)@matrix
    depth=np.minimum(local-np.array(lo),np.array(hi)-local).min(axis=1)
    j=int(depth.argmax())
    return float(depth[j]),list(map(float,points[j]))


def evidence():
    sc=d.scene()
    for node in sc['nodes']:
        if 'meshId' in node:
            assert len(mesh_points(node['meshId'])),node['meshId']
    result={}
    for a in sc['actions']:
        hits={}
        candidates={}
        samples=0
        for ms,p,center,q in frames(a):
            samples+=1
            scene=list(machine(sc,p))
            bounds={name:(pts.min(0),pts.max(0)) for name,_,pts in scene}
            boxes=[]
            if a['id']=='turn-bottom':
                boxes.append(('upper',np.eye(3),[-28,-56/6,-28],[28,28,28]))
                boxes.append(('bottom',np.array(d.mat(d.rot('y',p['table']))),[-28,-28,-28],[28,-56/6,28]))
            else:
                boxes.append(('whole',np.array(d.mat(q)),[-28,-28,-28],[28,28,28]))
            for name,group,pts in scene:
                for cube_group,m,lo,hi in boxes:
                    depth,witness=cube_inside_points(pts,center,m,lo,hi)
                    key=f'{name}/{cube_group}'
                    if depth>EPSILON and depth>hits.get(key,{}).get('interior_mm',0):
                        hits[key]={'interior_mm':round(depth,4),'tMs':ms,'world_mm':[round(x,4) for x in witness]}
            for an,ag,ap in scene:
                if ag!='arm':
                    continue
                for bn,bg,bp in scene:
                    if bg not in ('table','frame') or bn.startswith('tower-track-'):
                        continue
                    gap=signed_box_gap(bounds[an],bounds[bn])
                    key=f'{an}/{bn}'
                    if gap < -EPSILON and gap < candidates.get(key,{}).get('signed_aabb_mm',0):
                        candidates[key]={'signed_aabb_mm':round(float(gap),4),'tMs':ms}
        order=lambda h,k:dict(sorted(h.items(),key=lambda x:x[1][k],reverse=k=='interior_mm'))
        result[a['id']]={'sample_count':samples,'native_mesh_points_inside_cube':order(hits,'interior_mm'),
                         'arm_to_table_or_frame_aabb_candidates':order(candidates,'signed_aabb_mm')}
    return {'method':'Original native mesh vertices and polygon centroids in posed cubes. Strict positive depth is a collision witness only for the model; AABB overlap is only a candidate. Sampled at <=2 deg or <=2 mm per moving segment; wire/hands/insertion not covered.',
            'epsilon_mm':EPSILON,'ignored_pairs':['tower tracks / moving arm carriage support contact requires dedicated fit check',
                'gear teeth and turntable bearing intentional mating; no inference about actual backlash, loaded mesh or axial alignment'],
            'geometry_mesh_count':len({n['meshId'] for n in sc['nodes'] if 'meshId' in n}),
            'physical_acceptance':False,
            'results':result}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    txt=json.dumps(evidence(),indent=2,ensure_ascii=False)+'\n'
    if a.output:
        a.output.write_text(txt,encoding='utf-8')
    else:
        print(txt,end='')
