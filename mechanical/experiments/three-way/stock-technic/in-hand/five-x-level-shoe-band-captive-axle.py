#!/usr/bin/env python3
"""Native, refusal-first check of an independent 87083 molded-shoulder experiment."""
import argparse,hashlib,importlib.util,json,subprocess
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('service',H/'five-x-level-shoe-band-install-path.py')
V=importlib.util.module_from_spec(S);S.loader.exec_module(V)
G=V.B.a.g
MIRROR=np.diag([-1.,1.,-1.])

def serial_native(cache):
    loader="const fs=require('node:fs'),vm=require('node:vm');const c={window:{}};const f=process.argv[1];vm.runInNewContext(fs.readFileSync(f,'utf8'),c);console.log(JSON.stringify(c.window.QUADCUBER_MESHES['87083'].positions));"
    return np.asarray(json.loads(subprocess.check_output(['node','-e',loader,str(cache)]))).reshape(-1,3,3)

def run(data,stock):
    assert data['dy_mm']==-.4 and data['standMotionMm']==0 and data['layerCommits']==0
    P=data['parts'];D={}
    for o in P:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=G.native.bb(o['mesh']);D[o['id']]=o
    out={}
    for arm,sgn in [('x-p',1),('x-n',-1)]:
        p=arm+'-level-'; mirrors=np.eye(3) if sgn==1 else MIRROR
        def xyz(t):return mirrors@np.asarray(t)
        def make(original,new,centre):
            o=D[p+original];v=V.moved(o,xyz(centre)-np.asarray(o['center']));return {**v,'id':p+new,'center':xyz(centre)}
        def repro(p,parts):return [h for o in parts if (h:=G.collides(p,o))]
        wheel=D[p+'fixed-stock-groove-wheel'];drive=D[p+'moving-stock-groove-wheel'];fixed_plate=D[p+'fixed-band-second-half-key']
        keep90=D[p+'fixed-band-pulley-keeper-90']; old_col='fixed-band-pulley-keeper-82'
        rm={'fixed-band-pulley-axle',old_col,'fixed-band-pulley-keeper-102','single-fixed-crossshaft-collar-70'}
        base=[o for o in P if o['id'] not in {p+i for i in rm}]
        shaftD=stock@MIRROR.T+np.asarray([99.2,-32,8]);shoulder_mask=np.all(shaftD[:,:,0]<=84.000001,axis=1)
        A=shaftD@mirrors.T
        axle={'mesh':A,'bbox':G.native.bb(A),'id':p+'87083-integral-pulley-stop','part':'87083.dat','side':sgn}
        cage=make('fixed-band-second-half-key','inner-41677-stop-wall',[81,-40,8]);c=xyz([81,-32,8]);
        rot=mirrors@np.asarray([[1,0,0],[0,0,1],[0,-1,0]])@mirrors.T
        cage['mesh']=(cage['mesh']-c)@rot.T+c;cage['bbox']=G.native.bb(cage['mesh'])
        link=make('fixed-band-second-half-key','41677-stop-wall-to-original-crossshaft',[77,-40,16]);
        tie=make('fixed-band-pulley-axle','secondary-4519-at-z16',[79,-32,16]);
        st=make(old_col,'3708-inward-collar-relocated-x73',[73,-40,16]);
        qi=make(old_col,'secondary-inward-collar',[73,-32,16]);
        qo=make(old_col,'secondary-outward-collar',[85,-32,16]);
        new=[axle,cage,link,tie,st,qi,qo]
        known={frozenset(p+s for s in group) for group in [
            ('87083-integral-pulley-stop','fixed-band-second-half-key'),('87083-integral-pulley-stop','fixed-band-pulley-keeper-90'),
            ('87083-integral-pulley-stop','fixed-stock-groove-wheel'),('41677-stop-wall-to-original-crossshaft','single-fixed-crossshaft'),
            ('3708-inward-collar-relocated-x73','single-fixed-crossshaft'),('secondary-4519-at-z16','inner-41677-stop-wall'),
            ('secondary-4519-at-z16','41677-stop-wall-to-original-crossshaft'),('secondary-4519-at-z16','secondary-inward-collar'),
            ('secondary-4519-at-z16','secondary-outward-collar')]}
        pairs=[h for i,o in enumerate(new) for h in repro(o,[*base,*new[:i]])]
        unexplained=[h for h in pairs if frozenset((h['a'],h['b'])) not in known]
        taper=A[shoulder_mask];head={**axle,'mesh':taper,'bbox':G.native.bb(taper)}
        limits=[]
        for x in [-.3,-.21,-.2,-.19,0,.01,.02,.1]:
            model=V.moved(head,xyz([x,0,0]));limits.append({'signed_axial_shift_mm':x,'shoulder_only':repro(model,[cage,fixed_plate])})
        # Intact shoulder in the old model spoils the pre-axle service fixture phase.
        a=np.asarray(wheel['center']);b=np.asarray(drive['center']);u=a[1:]-b[1:];u/=np.linalg.norm(u)
        bad=[]
        for x in [8,4,0]:
            c=np.r_[a[0]+sgn*x,b[1:]+10*u];moved_wheel=V.moved(wheel,c-a)
            bad.append({'old_detached_wheel_outboard_mm':x,'old_detached_wheel_centre_mm':c.round(7).tolist(),
                        'strict_obstruction_by_already_installed_87083':G.collides(moved_wheel,axle)})
        inner=[]
        allowed={p+i for i in ('fixed-band-second-half-key','fixed-stock-groove-wheel','fixed-band-pulley-keeper-90')}
        for x in [-32,-28,-24,-20,-16,-12,-8,-4,0]:
            trial=V.moved(axle,xyz([x,0,0])); inner.append({'approach_from_inside_mm':x,
                'strict_against_original_unremoved_parts':[h for h in repro(trial,base) if h['b'] not in allowed]})
        out[arm]={'new_fixed_candidate_parts':len(new),'same_cup':'Original 3708 support and original fixed band support; secondary retention reliability unknown',
         'total_if_both_sides_replaced':len(P)-2*len(rm)+2*len(new),
         'named_same_bore_matches':[h for h in pairs if frozenset((h['a'],h['b'])) in known],
         'unexplained_static_native_contacts':unexplained,'static_model_only_not_real_install':True,
         'molded_shoulder_axial_span_mm':head['bbox'][:,0].round(7).tolist(),
         'stationary_retainer_wall_nominal_x_mm':sorted((83*sgn,84*sgn)),
         'head_movement_with_both_walls_fixed':limits,'can_assume_secondary_keeper_friction':False,
         'old_low_budget_service_stages_blocked_with_new_shaft_present':bad,
         'stock_87083_straight_inboard_installation_failures':inner}
    return {'status':'HOLD_NO_ASSEMBLY_SEQUENCE','layer_commits':0,'stand_motion_mm':0,'allow_power':False,
          'remaining':['Off-frame build plus in-place native assembly without opening the center stand','Independent retention force on secondary stock axle','Measured band motion/preload','Full cyclic sweep and failsafe auto release'],
          'method':'Native triangle crossings on selected poses. Same-bore fit exceptions named individually. Hard shoulder test uses its true flange triangles only.',
          'sides':out}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input',type=Path);a.add_argument('cache',type=Path);a.add_argument('--output',type=Path,default=H/'five-x-level-shoe-stock-captive-87083.json');A=a.parse_args()
    r=run(json.loads(A.input.read_text()),serial_native(A.cache));r['native_mesh_cache_sha256']=hashlib.sha256(A.cache.read_bytes()).hexdigest()
    tmp=A.output.with_suffix('.tmp');tmp.write_text(json.dumps(r,indent=2)+'\n');tmp.replace(A.output)
    for k,p in r['sides'].items():print(k,'unexpected',len(p['unexplained_static_native_contacts']),'axial turns blocked',sum(bool(e['shoulder_only']) for e in p['head_movement_with_both_walls_fixed']),'service blocks',sum(bool(e['strict_obstruction_by_already_installed_87083']) for e in p['old_low_budget_service_stages_blocked_with_new_shaft_present']))
