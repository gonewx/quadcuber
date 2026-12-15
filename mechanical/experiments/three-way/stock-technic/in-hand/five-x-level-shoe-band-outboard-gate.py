#!/usr/bin/env python3
"""Stock wheel support, outside-serviced; actual force, hand reach and release are HOLD."""
from __future__ import annotations
import argparse,hashlib,importlib.util,json,math,subprocess
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location('service',H/'five-x-level-shoe-band-install-path.py')
V=importlib.util.module_from_spec(S);S.loader.exec_module(V)
G=V.B.a.g
MIR=np.diag([-1.,1.,-1.])

def source(root:Path):
    # Original 15462 plus recursively embedded native base parts; no generated mesh fallback.
    N="""const fs=require('node:fs'),path=require('node:path');const R=process.argv[1],file=process.argv[2];
const D=JSON.parse(fs.readFileSync(path.join(R,'web/native-presentation.json'),'utf8'));
const {THREE,LDrawLoader,LDrawConditionalLineMaterial}=new Function(D.library+'\\nreturn {THREE,LDrawLoader,LDrawConditionalLineMaterial};')();
const A=new Map(),G=path.join(R,'generated/mechanical/models');
for(const n of [...fs.readdirSync(G).filter(x=>x.endsWith('.mpd')).sort().map(q=>path.join(G,q)),path.join(path.dirname(file),'five-x-heel-short-inspection.mpd')])
 for(const s of fs.readFileSync(n,'utf8').replace(/\\r/g,'').split(/^0 FILE /m).slice(2)){
  const i=s.indexOf('\\n'), k=s.slice(0,i).replace(/\\\\/g,'/').toLowerCase();
  if(!A.has(k))A.set(k,s.slice(i+1).replace(/^0 NOFILE.*$/gm,''));
 }
A.set('15462.dat',fs.readFileSync(file,'utf8'));
const wanted=['87083.dat','15462.dat'];for(const n of wanted)if(!A.has(n))throw Error('Missing '+n);
const prefix='0 FILE stock-gate.ldr\\n'+fs.readFileSync(path.join(R,'web/candidate-colors.ldr'),'utf8')+'\\n'+wanted.map(n=>'1 16 0 0 0 1 0 0 0 1 0 0 0 1 '+n).join('\\n')+'\\n';
const mpd=prefix+[...A].map(([n,b])=>'0 FILE '+n+'\\n'+b).join('\\n');
const L=new LDrawLoader();L.setConditionalLineMaterial(LDrawConditionalLineMaterial);L.setFileMap(Object.fromEntries([...A.keys()].map(n=>[n,n])));let ext=0;
global.fetch=x=>{ext++;throw Error(x);};
new Promise((yes,no)=>L.parse(mpd,yes,no)).then(g=>{
 g.updateMatrixWorld(true); const O={};
 for(let k=0;k<wanted.length;k++){
 const a=[];g.children[k].traverse(o=>{if(!o.isMesh)return;const p=o.geometry.attributes.position,ix=o.geometry.index,v=new THREE.Vector3();
 for(let i=0;i<(ix?.count||p.count);i++){v.fromBufferAttribute(p,ix?ix.getX(i):i).applyMatrix4(o.matrixWorld);a.push(...[v.x*.4,-v.y*.4,-v.z*.4].map(x=>Math.round(x*1000)/1000));}});
 if(!a.length||ext||g.children.length!==2)throw Error('Native parse failed');O[wanted[k].slice(0,-4)]=a;
 } console.log(JSON.stringify(O));
}).catch(e=>{console.error(e);process.exitCode=1;});"""
    z=json.loads(subprocess.check_output(['node','-e',N,str(root),str(H/'five-stock-15462.dat')]))
    return {p:np.asarray(s).reshape(-1,3,3) for p,s in z.items()}

def run(data,native):
    assert data['dy_mm']==-.4 and data['standMotionMm']==0 and data['layerCommits']==0
    P=data['parts'];D={}
    for o in P:
        o['mesh']=np.asarray(o.pop('positions')).reshape(-1,3,3);o['bbox']=G.native.bb(o['mesh']);D[o['id']]=o
    out={}
    for arm,sign in [('x-p',1),('x-n',-1)]:
        p=arm+'-level-';mir=MIR if sign<0 else np.eye(3)
        def xyz(v):return mir@np.asarray(v)
        def get(k):return D[p+k]
        def make(k,c,name):
            s=get(k);w=V.moved(s,xyz(c)-np.asarray(s['center']))
            return {**w,'id':p+name,'center':xyz(c)}
        def native_at(k,c,name,r=np.eye(3)):
            z=(native[k]@r.T+np.asarray(c))@mir.T
            return {'part':k+'.dat','id':p+name,'mesh':z,'bbox':G.native.bb(z),'side':sign}
        def move(o,d):return V.moved(o,xyz([d,0,0]))
        def hits(x,obs):return [h for o in obs if (h:=G.collides(x,o))]
        F=get('fixed-stock-groove-wheel');M=get('moving-stock-groove-wheel')
        inner90=get('fixed-band-pulley-keeper-90');rim102=get('fixed-band-pulley-keeper-102')
        removed={'fixed-band-pulley-axle','fixed-band-pulley-keeper-82','single-fixed-crossshaft-collar-70'}
        static=[o for o in P if o['id'] not in {p+k for k in removed}]
        dname='fixed-band-second-half-key'; kname='fixed-band-pulley-keeper-82'
        pilot=native_at('87083',[88.8,-32,8],'outward-shoulder-87083')
        rail=native_at('15462',[94.2,-32,16],'inward-shoulder-15462',MIR)
        root=make(dname,[77,-40,16],'keyed-41677-arm-to-original-crossshaft')
        anchor=make(kname,[73,-40,16],'original-crossshaft-collar-relocated-x73')
        cap=make(dname,[107.2,-40,8],'outboard-removable-41677')
        q=xyz([107.2,-32,8]);turn=mir@np.asarray([[1,0,0],[0,0,1],[0,-1,0]])@mir.T
        cap['mesh']=(cap['mesh']-q)@turn.T+q;cap['bbox']=G.native.bb(cap['mesh'])
        low=make(kname,[103.2,-32,16],'cover-inboard-collar')
        high=make(kname,[111.2,-32,16],'cover-outboard-collar')
        new=[rail,root,anchor,cap,low,high,pilot]
        pairnames=[('inward-shoulder-15462',t) for t in ('keyed-41677-arm-to-original-crossshaft','outboard-removable-41677','cover-inboard-collar','cover-outboard-collar')]
        pairnames+=[('outward-shoulder-87083',t) for t in ('fixed-stock-groove-wheel','fixed-band-pulley-keeper-90','fixed-band-pulley-keeper-102',dname)]
        pairnames+=[('single-fixed-crossshaft',t) for t in ('keyed-41677-arm-to-original-crossshaft','original-crossshaft-collar-relocated-x73')]
        allowed={frozenset((p+a,p+b)) for a,b in pairnames}
        checks=[h for i,a in enumerate(new) for h in hits(a,[*static,*new[:i]])]
        def unexplained(raw):return [h for h in raw if frozenset((h['a'],h['b'])) not in allowed]
        # Frozen design attempts are labelled by what is absent so that a visible
        # collision is not hidden by declaring arbitrary piece combinations an interface.
        remount_keys=('fixed-band-first-half-key',dname,'fixed-band-offset-key','fixed-band-offset-keeper-78','fixed-band-offset-keeper-90')
        fixed_removed={p+k for k in (*remount_keys,'single-fixed-crossshaft-collar-86')}
        for_preassembly=[o for o in static if o['id'] not in fixed_removed|{F['id'],rim102['id'],inner90['id']}]+[anchor]
        frame=[]
        for d in [16,12,8,6,4,2,1,0]:
            rr=move(rail,d);rt=move(root,d)
            frame.append({'cassette_offset_outboard_mm':d,'retained_mesh_contacts':hits(rr,for_preassembly)+hits(rt,for_preassembly),
              'unexpected':unexplained(hits(rr,for_preassembly)+hits(rt,for_preassembly))})
        # Remount the original two-piece bracket as a rigid subassembly, then
        # the old original A-axis outer collar. Only that originally used A
        # mounting bore is allowed to overlap during the respective slide.
        original_bracket=[get(q) for q in remount_keys]
        old_a=frozenset((p+'fixed-band-first-half-key',p+'single-fixed-crossshaft'))
        old_k=frozenset((p+'single-fixed-crossshaft-collar-86',p+'single-fixed-crossshaft'))
        remount=[];orig_keeper=[];staged_remount=[]
        for d in [16,12,8,6,4,2,1,0]:
            native_hits=[h for o in original_bracket for h in hits(move(o,d),[*for_preassembly,rail,root])]
            remount.append({'rigid_original_band_bracket_outboard_offset_mm':d,'original_bore_matches':[h for h in native_hits if frozenset((h['a'],h['b']))==old_a],
                    'unexpected':[h for h in native_hits if frozenset((h['a'],h['b']))!=old_a]})
            native_hits=hits(move(get('single-fixed-crossshaft-collar-86'),d),[*for_preassembly,*original_bracket,rail,root])
            orig_keeper.append({'original_A_outer_keeper_offset_to_reinstall_mm':d,'original_bore_matches':[h for h in native_hits if frozenset((h['a'],h['b']))==old_k],
                    'unexpected':[h for h in native_hits if frozenset((h['a'],h['b']))!=old_k]})
        # Counterexample above means the 42610 and its own outer collar must
        # be absent while remounting the bracket; these are genuine stock
        # operations on an existing axle, not an artificial disappearing part.
        floating_mover=get('moving-collar--40-102')
        moved_away={M['id'],floating_mover['id']}
        bare_support=[o for o in for_preassembly if o['id'] not in moved_away]
        for d in [16,12,8,6,4,2,1,0]:
            raw=[h for o in original_bracket for h in hits(move(o,d),[*bare_support,rail,root])]
            staged_remount.append({'remount_with_42610_and_its_outer_collar_absent_mm':d,
              'unexpected':[h for h in raw if frozenset((h['a'],h['b']))!=old_a]})
        mover_base=[o for o in static if o['id'] not in moved_away|{F['id'],rim102['id'],inner90['id']}]+[rail,root,anchor]
        valid_mover_pairs={frozenset((p+'moving-crossshaft--40',t)) for t in moved_away}
        def mover_service(item,objects):
            return [{'outboard_service_offset_mm':d,'unexpected':[
                     h for h in hits(move(item,d),objects) if frozenset((h['a'],h['b'])) not in valid_mover_pairs]} for d in [24,16,12,8,6,4,2,1,0]]
        movable_wheel_access=mover_service(M,mover_base)
        moving_keeper_access=mover_service(floating_mover,[*mover_base,M])
        # Set the old inner stock separator at x90 first with the old bracket; verify the
        # swept tube and actual moving 3713, leaving the upper pin/cover off.
        a=np.asarray(F['center']);b=np.asarray(M['center']);v=a[1:]-b[1:];dmax=np.linalg.norm(v);v/=dmax
        hw=[o for o in static if o['id'] not in (F['id'],rim102['id'])]+[rail,root,anchor,low]
        phases=[('slide_detached_wheel_in',[(10,float(x),4.49) for x in np.linspace(8,0,17)]),
                ('guide_band_profile_closer_to_existing_groove',[(10,0,float(x)) for x in np.linspace(4.49,3.68,10)]),
                ('bring_wheel_to_original_fixed_bore',[(float(d),0,3.68) for d in np.linspace(10,dmax,13)])]
        routes=[]
        for label,sam in phases:
            for d,x,r in sam:
                c=np.r_[a[0],b[1:]+d*v]
                w=V.moved(F,c+np.asarray([x*sign,0,0])-a)
                B,L,h=V.path3(c,b,r,5.12)
                routes.append({'phase':label,'nominal_length_mm':round(L,7),'arc_line_guard_mm':round(h,7),
                 'strict_true_wheel_contacts':hits(w,hw),'ideal_tube_including_both_pulleys':V.tube_hits([*hw,w],B,h)})
        rest=[o for o in static if o['id']!=rim102['id']]+[rail,root,anchor,low]
        B0,_,h0=V.path3(a,b,3.68,5.12)
        def traverse(item,off,obs,axis='offset'):
            ret=[]
            for d in off:
                f=move(item,d);col=hits(f,obs)
                ret.append({axis:d,'named_stock_fits':[x for x in col if frozenset((x['a'],x['b'])) in allowed],
                    'unexpected':unexplained(col),'against_assumed_band_if_fitted':V.tube_hits([f],B0,h0)})
            return ret
        rings=traverse(rim102,[16,8,4,2,1,0],rest)
        pin_in=traverse(pilot,[32,24,16,12,8,4,2,1,0],rest+[rim102])
        door_in=traverse(cap,[12,8,6,4,2,1,0],rest+[rim102,pilot])
        end=traverse(high,[12,8,6,4,2,1,0],rest+[rim102,pilot,cap])
        def shoulder(o,positive_low,positive_high):
            t=o['mesh'];x=t[:,:,0]*sign;f=t[np.all((x>=positive_low-1e-7)&(x<=positive_high+1e-7),axis=1)]
            return {**o,'mesh':f,'bbox':G.native.bb(f)}
        upper_h=shoulder(pilot,104,104.8); lower_h=shoulder(rail,74.2,75)
        shifts=[-.1,-.01,0,.01,.39,.4,.41,.6]
        limits=[{'signed_outboard_trial_mm':d,'primary_shoulder_against_cap_or_original_102_collar':hits(move(upper_h,d),[cap,rim102]),
           'secondary_shoulder_against_grounded_41677':hits(move(lower_h,d),[root])} for d in shifts]
        # Explicit failure: a cover with its outer collar missing is no longer
        # bolt-like, despite both shafts having true molded shoulders.
        broken=[]
        for d in [0,1,4,8,9,12,15]:
            w=move(cap,d);obs=[o for o in [*rest,rim102,pilot] if o['id']!=rail['id']]
            xrow=sorted(w['bbox'][:,0]*sign); xr=sorted(rail['bbox'][:,0]*sign)
            broken.append({'outer_keeper_absent_and_cover_retracts_mm':d,'fully_off_15462_axial_span':bool(xrow[0]>=xr[1]),
                           'unexpected_physical_barrier':hits(w,obs)})
        out[arm]={'nominal_stock_count_if_both_sides_replaced':len(P)-2*len(removed)+2*len(new),
           'named_static_stock_fits':[h for h in checks if frozenset((h['a'],h['b'])) in allowed],
           'unexpected_static_native':unexplained(checks),'removable_cassette_install_on_X_original_crossshaft':frame,
           'straight_remount_with_42610_already_fitted_is_rejected':remount,'original_A_collar_remount':orig_keeper,
           'bracket_remount_with_disassembly_of_42610':staged_remount,'moving_wheel_remove_and_refit':movable_wheel_access,
           'its_outer_collar_remove_and_refit':moving_keeper_access,
           'manual_held_profile_samples_no_human_reach_or_material_law':routes,'wheel_keeper_install_from_outside':rings,
           'main_87083_install_from_outside':pin_in,'cover_install_from_outside':door_in,'cover_outer_keeper_install_from_outside':end,
           'signed_molded_shoulder_witnesses':limits,'cover_can_escape_if_outer_keeper_missing':broken}
    return {'status':'HOLD_UNPOWERED_MANUAL_ONLY','physical_acceptance':False,'allow_automatic_release':False,'stand_motion_mm':0,
      'layer_commits':0,'model_scope':'Native parts + deliberately generous hand-positioned ideal band profile. Discrete poses only including stated service removals. Separating installed support checks from manual reach and wear/fatigue.',
      'retainership':'Positively keyed two-cross-hole cover, shoulder load path through 15462 and fixed 41677; actual stock cover outer collar is not treated as infallible.',
      'source_15462_sha256':hashlib.sha256((H/'five-stock-15462.dat').read_bytes()).hexdigest(),'sides':out}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input',type=Path);a.add_argument('root',type=Path);a.add_argument('--output',type=Path,default=H/'five-x-level-shoe-stock-outboard-gate.json');r=a.parse_args()
    report=run(json.loads(r.input.read_text()),source(r.root))
    t=r.output.with_suffix('.tmp');t.write_text(json.dumps(report,indent=2)+'\n');t.replace(r.output)
    for k,v in report['sides'].items():
        print(k,'static',len(v['unexpected_static_native']),'belt rejected samples',sum(bool(q['strict_true_wheel_contacts'] or q['ideal_tube_including_both_pulleys']) for q in v['manual_held_profile_samples_no_human_reach_or_material_law']),
           'cassette rejects',sum(bool(q['unexpected']) for q in v['removable_cassette_install_on_X_original_crossshaft']))
