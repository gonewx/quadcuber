#!/usr/bin/env python3
"""One native near-cup bearing/shoulder stack; geometric rejection, not a release."""
import argparse,hashlib,importlib.util,json,math,subprocess
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
z=importlib.util.spec_from_file_location('s',H/'five-x-level-shoe-band-install-path.py')
V=importlib.util.module_from_spec(z);z.loader.exec_module(V);G=V.B.a.g
MIR=np.diag([-1.,1.,-1.])
A=np.array([-40.,16.])
B=np.array([-40.,8.])
C=np.array([-40+np.sqrt(48),12.])
a=math.radians(-30);Q=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])

def run(data,S):
    assert data['dy_mm']==-.4 and data['standMotionMm']==0 and data['layerCommits']==0
    parts={};out={}
    for o in data['parts']:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=G.native.bb(o['mesh']);parts[o['id']]=o
    for arm,sign in [('x-p',1),('x-n',-1)]:
        p=arm+'-level-';mr=np.eye(3) if sign>0 else MIR
        def xyz(q):return mr@np.asarray(q)
        def raw(k,m,i):
            world=m@mr.T
            return {'mesh':world,'bbox':G.native.bb(world),'id':p+i,'part':k+'.dat','side':sign}
        def stock(k,o,i,r=np.eye(3)):
            return raw(k,S[k]@r.T+np.asarray(o),i)
        def shift(k,v,id):
            o=parts[p+k];m=V.moved(o,xyz(v)-np.asarray(o['center']));m['id']=p+id;return m
        def link(k,x,p0,p1,i):
            Y=np.asarray([1.,0,0]);E=np.r_[0,(p1-p0)/8.];Z=-E if k=='6632' else E
            basis=np.stack([np.cross(Y,Z),Y,Z],axis=1)
            target=np.r_[x,p0 if k=='6632' else (p0+p1)/2]
            if k=='6632':target=target-basis@[0,0,-8]
            return stock(k,target,i,basis)
        def collide(z,others):
            return [h for q in others if (h:=G.collides(z,q))]
        old=parts[p+'fixed-stock-groove-wheel'];mov=parts[p+'moving-stock-groove-wheel']
        move_source=xyz(mov['center'])
        changed=['moving-keyed-upright-80','moving-crossshaft--48','moving-collar--48-86']
        omitted={p+k for k in ['fixed-stock-groove-wheel','moving-stock-groove-wheel','moving-stock-belt-spacer','moving-stock-belt-spacer-forward','moving-collar--40-102',*changed]}|{k for k in parts if k.startswith(p+'fixed-band-')}
        base=[o for k,o in parts.items() if k not in omitted]
        changed4=[shift(k,xyz(parts[p+k]['center'])+[4,0,0],k+'-plus4-trial') for k in changed]
        for moved in changed4:base.append(moved)
        # Full thick 43857 round-hole piece is distinct from the banned all-round thin class.
        specs=[]
        for x in [72.,72.8,73.6]:
            y=old['mesh']@mr.T; o=xyz(old['center']); y=(y-o)@Q.T+np.r_[x,C]
            fixed=raw('3713',y,'near-upper-3713-with-true-axle-phase')
            moving=raw('3713',old['mesh']@mr.T-o+np.r_[x,move_source[1:]],'near-lower-3713')
            axis=stock('24316',np.r_[x+7.2,C],'near-24316-primary',Q@MIR)
            limb1=link('6632',x+6,A,C,'6632-base-centre-round-upper-cross')
            limb2=link('43857',x+12,B,C,'thick-43857-second-leg')
            ground=link('43857',x+20,A,B,'thick-43857-ground-two-short-axle-bearings')
            pin=shift('fixed-band-pulley-axle',[x+16,-40,8],'4519-B-bearing-with-independent-phase')
            built=[fixed,moving,axis,limb1,limb2,ground,pin]
            names=[('near-24316-primary',i) for i in ('near-upper-3713-with-true-axle-phase','6632-base-centre-round-upper-cross','thick-43857-second-leg')]
            names.extend([('single-fixed-crossshaft',i) for i in ('6632-base-centre-round-upper-cross','thick-43857-ground-two-short-axle-bearings')])
            names.extend([('4519-B-bearing-with-independent-phase',i) for i in ('thick-43857-second-leg','thick-43857-ground-two-short-axle-bearings')])
            names.extend([('near-lower-3713','moving-crossshaft--40')])
            allow={frozenset(p+k for k in j) for j in names}
            static=[h for i,t in enumerate(built) for h in collide(t,base+built[:i])]
            x0=x-4.8;t0=axis['mesh']@mr.T
            shoulder=t0[np.all((t0[:,:,0]>=x0-1e-7)&(t0[:,:,0]<=x0+.8000001),axis=1)]
            hbody=raw('24316',shoulder,'24316-preserved-integral-shoulder-face')
            signed=[]
            for d in [-1,-.1,-.01,0,.01,.1,1]:
                model=V.moved(hbody,xyz([d,0,0]))
                signed.append({'trial_axis_shift_outward_mm':d,
                 'shoulder_against_true_wheel':collide(model,[fixed]),
                 'shoulder_crosses_original_non_stop_members':collide(model,base)})
            pts,L,g=V.path3(xyz(np.r_[x,C]),xyz(np.r_[x,move_source[1:]]),3.68,3.68)
            band=V.tube_hits([*base,*built],pts,g)
            specs.append({'wheel_X_abs_position_mm':x,'positions_determined_by_true_pitch_not_synthetic_slots':True,
             'triangle_apex_world_mm':xyz(np.r_[x,C]).round(7).tolist(),
             'set_part_instances':[{'id':n['id'],'part':n['part'],'signed_abs_axial_span_mm':sorted((n['bbox'][:,0]*sign).round(7).tolist())} for n in built],
             'named_stock_coaxial_fits':[h for h in static if frozenset((h['a'],h['b'])) in allow],
             'unexplained_strict_native_hard_crossings':[h for h in static if frozenset((h['a'],h['b'])) not in allow],
             'primary_24316_shoulder_slice':signed,
             'true_band_neighbors_including_new_bearing':band,
             'assumed_belt_length_minus_nominal_free_mm':round(L-math.pi*15,7),
             'primary_stop_is_complete':False,'grounded_opposite_axial_wall_exists':False,'torsional_and_slip_tested':False})
        out[arm]=specs
    return {'status':'REJECT_NEAR_TRIANGLE_24316_AXIAL_CAPTURE_AND_STOCK_CLEARANCE','stand_motion_mm':0,'layer_commits':0,'power':False,
        'root_pitches_mm':[8,8,8],'part_6632_holes':'OEM 6632.dat axlehol4 at both ends, peghole at middle. Not all-round thin.',
        'part_43857_holes':'OEM 43857.dat two round holes, actual thickness 8 mm. This is not a thin liftarm.',
        'radial_clocking_note':'The circular lower and upper test seats by themselves do not prove anti-torque. Upper cross orientation keyed by one 6632 end at -30 deg; the other 43857 has a round aperture. Closed fixed-frame force path still needs bench evidence.',
        'stand_released_or_move_commit':False,'do_not_purchase_based_on_this':True,'sides':out}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('low',type=Path);p.add_argument('root',type=Path);p.add_argument('--output',type=Path,default=H/'five-x-level-shoe-near-seat-24316.json');a=p.parse_args()
    nat=json.loads(subprocess.check_output(['node',str(H/'five-x-level-shoe-near-seat-mesh.cjs'),str(a.root)]))
    r=run(json.loads(a.low.read_text()),{k:np.asarray(v).reshape(-1,3,3) for k,v in nat.items()})
    r['supplemental_native_source_sha256']={k:hashlib.sha256((H/f'five-stock-{k}.dat').read_bytes()).hexdigest() for k in ('6632','24316')}
    tmp=a.output.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2)+'\n');tmp.replace(a.output)
    for k,r in r['sides'].items():
        print(k,[(c['wheel_X_abs_position_mm'],len(c['unexplained_strict_native_hard_crossings']),len(c['true_band_neighbors_including_new_bearing']),c['primary_stop_is_complete']) for c in r])
