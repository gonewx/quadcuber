"""Four-arm B angular parking candidate screen; AABB bound or exact mesh witness."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('--models',default='/tmp/qc-stock-only/one')
p.add_argument('--sweep',default='/tmp/qc-stock-only/two')
p.add_argument('--output',type=Path)
args=p.parse_args()
sys.path[:0]=[args.models,args.sweep]
import stock_head as H
import two_fixture as F
from functools import lru_cache
from sweep_assembly import mesh_cross

@lru_cache(maxsize=200)
def nodes(arm, angle, opening=1., include_fixed=True):
    rows=H.parts('B-dogbone',arm,opening,angle,include_fixed=include_fixed)
    # Only compare assembly modules of different arms; own joint contacts excluded.
    return tuple(rows)
def b(a):
    v=a.reshape(-1,3);return v.min(0),v.max(0)
def assess(L,R,cutoff=2,only_exist=True):
    AA=np.array([b(x['triangles_mm']) for x in L]); BB=np.array([b(x['triangles_mm']) for x in R])
    G=np.maximum(AA[:,None,0]-BB[None,:,1],BB[None,:,0]-AA[:,None,1]).max(2)
    result={'aabb_min_mm':float(G.min()),'pairs_less_than_2mm':int((G<cutoff).sum()),'aabb_overlap_pairs':int((G<-1e-6).sum()),'strict':[]}
    for i,j in zip(*np.where(G<-1e-6)):
        q=mesh_cross(L[i]['triangles_mm'],R[j]['triangles_mm'])
        if q is not None:
            result['strict'].append({'left':L[i]['id'],'right':R[j]['id'],'parts':[L[i]['part_id'],R[j]['part_id']], 'point_mm':q[0].tolist()})
            if only_exist:break
    return result
def locator(A):
    cx=[]
    for id,k,t,role in F.fixture(0.):
        if role=='moving':cx.append({'id':id,'part_id':k,'triangles_mm':t})
    return assess(A,cx)

d={}
for side_angle in (75,80,85,90,95,100,105):
    left=nodes('L',side_angle)
    for front_angle in (0,10,20,30,40,45,50,55,60,65,70,75,80,85,90,95,100,105,110,115):
        front=nodes('F',front_angle)
        w=assess([a for a in left if a['rotating']],[a for a in front if a['rotating']])
        d[f'{side_angle}/{front_angle}']={'front_left_open_moving':w}
        if w['strict']:continue
        y=locator([a for a in front if a['rotating']])
        x=locator([a for a in left if a['rotating']])
        d[f'{side_angle}/{front_angle}'].update({'front_tray_raise_end':y,'left_tray_raise_end':x})
out={'scope':'B-dogbone current tray up, nominal angular pairs, two adjacent arms fully open, rotating pieces only; rigid mesh sampling, no guarantee for path, fixed pieces or cube insertion','checked_pose_pairs':len(d),'rotating_parts_without_witness':sum(not x['front_left_open_moving']['strict'] for x in d.values()),'poses':d}
out=json.dumps(out,ensure_ascii=False,indent=2)
if args.output:args.output.write_text(out+'\n')
else:print(out)
