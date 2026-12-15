#!/usr/bin/env python3
"""Independent fixed-frame signed native sweep; no change to the frozen 472 service replay."""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('source',H/'five-x-level-shoe-band-outboard-gate.py')
J=importlib.util.module_from_spec(S);S.loader.exec_module(J)
G=J.G

def run(input_data,native):
    assert input_data['dy_mm']==-.4 and input_data['standMotionMm']==0 and input_data['layerCommits']==0
    P=input_data['parts'];look={}
    for o in P:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=G.native.bb(o['mesh']);look[o['id']]=o
    rows={}
    for arm,sign in [('x-p',1),('x-n',-1)]:
        stem=arm+'-level-';M=J.MIR if sign==-1 else np.eye(3)
        def q(c):return M@np.asarray(c)
        def orig(s,c,id):
            o=look[stem+s]
            return {**J.V.moved(o,q(c)-np.asarray(o['center'])),'id':stem+id}
        def real(k,c,n,r=np.eye(3)):
            t=(native[k]@r.T+np.asarray(c))@M.T
            return {'part':k+'.dat','id':stem+n,'mesh':t,'bbox':G.native.bb(t),'side':sign}
        bs='fixed-band-second-half-key';cl='fixed-band-pulley-keeper-82'
        gate=orig(bs,[107.2,-40,8],'472-outboard-removable-41677')
        pivot=q([107.2,-32,8]);mat=M@np.asarray([[1,0,0],[0,0,1],[0,-1,0]])@M.T
        gate['mesh']=(gate['mesh']-pivot)@mat.T+pivot;gate['bbox']=G.native.bb(gate['mesh'])
        selected=[gate,real('15462',[94.2,-32,16],'472-inward-shoulder-15462',J.MIR),real('87083',[88.8,-32,8],'472-outward-shoulder-87083'),
          orig(cl,[111.2,-32,16],'472-cover-outboard-collar'),orig(cl,[103.2,-32,16],'472-cover-inboard-collar'),
          orig(bs,[77,-40,16],'472-keyed-41677-arm-to-original-crossshaft'),orig(cl,[73,-40,16],'472-original-crossshaft-collar-relocated-x73')]
        scope=[o for o in P if o['group'] in ('fixed','pin-locked-only') or
               (o['group']=='sliding' and o['side']==sign and o['id'].startswith((
                  'coax','motor','actual-ev3-medium-housing','axial-shaft-retainer',arm+'-turntable-housing')))]
        def pose(a):
            x=math.radians(a);c=math.cos(x);s=math.sin(x)
            R=np.array([[1,0,0],[0,c,-s],[0,s,c]])
            out=[]
            for o in selected:
                t=o['mesh']@R.T;v={**o,'mesh':t,'bbox':G.native.bb(t)}
                for i in scope:
                    if h:=G.collides(v,i):out.append(h)
            return {'world_x_roll_deg':a,'native_rigid_crossings':out}
        coarse=[pose(a) for a in range(-180,181,5)]
        near={}
        for name,sgn in [('negative',-1),('positive',1)]:
            examined=sorted((r for r in coarse if sgn*r['world_x_roll_deg']>0),key=lambda r:abs(r['world_x_roll_deg']))
            hit=next((r for r in examined if r['native_rigid_crossings']),None)
            if hit:
                a=hit['world_x_roll_deg'];window=[pose(sgn*p) for p in np.arange(abs(a)-5,abs(a)+.0001,.5).tolist()]
                near[name]={'coarse_first_strict_sample':hit,'neighborhood_0p5_degree_samples':window,
                 'not_a_continuous_first_touch_guarantee':True}
        rows[arm]={'old_frame_members_including_actual_coax_EV3_list_only':[o['id'] for o in scope],
            'tested_472_true_native_changed_members':[{'id':p['id'],'part':p['part']} for p in selected],
            'fixed_frame_x_withdrawal_mm':0,'samples_5deg':coarse,'refinement_around_coarse_crossings':near,
            'found_signed_samples_with_native_contact':sum(bool(s['native_rigid_crossings']) for s in coarse)}
    return {'status':'REJECT_472_PENDING_WHOLE_CUP_CLEARANCE','allow_power':False,'stand_motion_mm':0,'layer_commits':0,
      'scope':'Low stop -.4 mm; assume same-side EV3/coax frame stationary while X turntable cup and seven explicitly listed attached 472 service pieces rotate around world origin +X. Native triangle crossings; no phase-rate guarantee, no decision on the whole palm, no new backup parts.',
      'fixture_is_not_symmetric':'A2 contains the real right EV3/coax frame; the opposite unpopulated frame is not equivalent. No-hit samples do not certify mechanism.',
      'sides':rows}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input',type=Path);a.add_argument('root',type=Path);a.add_argument('--output',type=Path,default=H/'five-x-level-shoe-stock-472-roll-negative.json');r=a.parse_args()
    report=run(json.loads(r.input.read_text()),J.source(r.root));report['frozen_472_MPD_sha256']=hashlib.sha256((H/'five-x-level-shoe-stock-outboard-inspection.mpd').read_bytes()).hexdigest()
    t=r.output.with_suffix('.tmp');t.write_text(json.dumps(report,indent=2)+'\n');t.replace(r.output)
    for arm,s in report['sides'].items():
      print(arm,s['found_signed_samples_with_native_contact'],len(s['samples_5deg']),
            [(k,p['coarse_first_strict_sample']['world_x_roll_deg']) for k,p in s['refinement_around_coarse_crossings'].items()])
