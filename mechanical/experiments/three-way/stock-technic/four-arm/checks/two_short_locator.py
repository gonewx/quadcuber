"""B fixture alternative: X locating bar 32316 -> 32523 using existing holes.
The original long-end brace is omitted; fixture stiffness and axial retention
are independent gates. Physical hardware and motion not approved.
"""
from functools import lru_cache
from pathlib import Path
import argparse,json
import numpy as np
import two_fixture as G
import two_stock as A
import two_angle_window as Q
import two_infeed as I
import sweep_samples as sat

B=G.B
C=A.C
T=G.T
KEEP_PINS={'x_locator_left_upper_pin','x_locator_right_upper_pin'}
REMOVE={'x_locator_middle_spacer','x_locator_left_lower_longpin',
        'x_locator_bar_to_thinLs_pin','x_locator_native32140'}
base_fixture=G.fixture


@lru_cache(maxsize=40)
def short_fixture(drop):
    original={p.note:p for p in C.core_parts(drop)}
    fixed=[]
    for id,name,T,role in base_fixture(drop):
        if id in REMOVE:
            continue
        if id=='x_locator_upper_bar':
            old=original[id]
            p=B.native('32523.dat',old.pos*.4,old.rot,old.note,old.color)
            fixed.append((id,p.name,C.world(p),role))
        else:
            fixed.append((id,name,T,role))
    return fixed


@lru_cache(None)
def holes(name):
    out=[]
    for l in C.files[C.resolve(name)]:
        s=l.split()
        if not s or s[0]!='1':continue
        a=np.array(s[2:14],float);r=a[3:].reshape(3,3);t=.4*a[:3]
        n=' '.join(s[14:]).lower().replace(chr(92),'/')
        u=r[:,1];u=u/max(np.linalg.norm(u),1.e-8)
        if n in ('peghole.dat','npeghole.dat'):out.append((t+4*u,u))
        elif n in ('beamhole.dat','connhole.dat'):out.append((t,u))
        elif n in C.files:out.extend((r@v+t,r@d) for v,d in holes(n))
    return out


def mating():
    core={p.note:p for p in C.core_parts(0)}
    p0=core['x_locator_upper_bar']
    new=B.native('32523.dat',p0.pos*.4,p0.rot,p0.note,p0.color)
    rows=[]
    for key in KEEP_PINS:
        pin=core[key]
        x,y,z=pin.pos*.4
        host=core['x_locator_post_-8' if z<0 else 'x_locator_post_8']
        match=[]
        for q in (new,host):
            found=[]
            for v,d in holes(q.name):
                p=q.rot@v+q.pos*.4;t=q.rot@d
                if abs(abs(t[0])-1)<1e-6 and np.linalg.norm(p[1:]-[y,z])<1e-6:
                    found.append(p.tolist())
            match.append({'id':q.note,'part':q.name,'hole_centres_native_mm':found})
        rows.append({'pin':pin.note,'cone_axis_ldr':(pin.rot@[1.,0.,0.]).tolist(),
                     'pin_collar_at_native_mm':[x,y,z],'stock_hosts':match,
                     'two_round_hosts_match_holes':all(z['hole_centres_native_mm'] for z in match)})
    return rows


def stage_cube(rows,arm,roll):
    for p in rows:
        t=p.tri
        if np.any(t.reshape(-1,3).min(0)>28) or np.any(t.reshape(-1,3).max(0)<-28):continue
        # Only check hard stock here. Intended and unintended soft marks are
        # tracked in the independent cubie-band and preload audits.
        if p.kind!='hard':continue
        g=sat.sat(t,np.array([28.,28.,28.]))
        for i in np.flatnonzero(g<1e-7):
            q=sat.interior(t[i],np.array([28.,28.,28.]))
            if q is not None:return {'part':p.id,'ldraw':p.part,'triangle':int(i),'point_mm':q.tolist(),'arm':arm,'angle':roll}
    return None


def transfer(variant,seq):
    stage,changing,fixed,ob0,ob1,angle0,angle1,tray0,tray1,n=seq
    fixedheads={a:G.head_cached(variant,a,*s) for a,s in fixed.items()}
    pair=[(n,p.part,p.tri) for a,r in fixedheads.items() for p in r for n in (p.id,)]
    results=[]
    for z in np.linspace(0.,1.,n+1):
        o=ob0+(ob1-ob0)*z; a=angle0+(angle1-angle0)*z; d=tray0+(tray1-tray0)*z
        static=[(nm,k,t) for nm,k,t,r in short_fixture(round(float(d),9))]
        for arm in changing:
            subject=G.head_cached(variant,arm,float(o),float(a))
            obj=[(p.id,p.part,p.tri) for p in subject]
            f=Q.first(obj,static)
            if f:results.append({'kind':'fixture_crossing','part':f,'arm':arm,'opening':o,'roll':a,'drop':d})
            g=Q.first(obj,pair)
            if g:results.append({'kind':'cross_head','part':g,'arm':arm,'opening':o,'roll':a,'drop':d})
            hard=stage_cube(subject,arm,a)
            if hard:results.append({'kind':'hard_inside_cube','part':hard,'arm':arm,'opening':o,'roll':a,'drop':d})
        # Stop geometry at first strict witness; remaining path not simulated.
        if results:break
    return {'stage':stage,'notes':'Motion jaw/roll only, no force, mouth or synchronization certification.',
            'sample_count_evaluated':int(round(n*z))+1,'samples_if_no_proved_failure':n+1,
            'strict_witnesses_first_failed_sample':results}


def run(variant,brief=False):
    G.fixture=short_fixture
    entry=Q.pose(variant,50.,90.)
    phases=[
        ('hold_RL90_at_upper_then_drop', 'RL',{a:(1.,50.) for a in 'FB'},1.,0.,90.,90.,0.,0.,16),
        ('drop_tray_while_RL_90_closed', 'RL',{a:(1.,50.) for a in 'FB'},0.,0.,90.,90.,0.,T,22),
        ('roll_FB_open_50_to_0_with_RL_holding_lower','FB',{a:(0.,90.) for a in 'RL'},1.,1.,50.,0.,T,T,25),
        ('grip_FB0_after_lower_roll','FB',{a:(0.,90.) for a in 'RL'},1.,0.,0.,0.,T,T,17)
    ]
    reports=[]
    if not brief and entry['candidate_without_strict_hit']:
        for q in phases:
            o=transfer(variant,q)
            reports.append(o)
            print(variant,o['stage'],o['sample_count_evaluated'],len(o['strict_witnesses_first_failed_sample']),flush=True)
            if o['strict_witnesses_first_failed_sample']:break
    return {'variant':variant,'forbidden_release':True,'stock_pin_alignment':mating(),
            'removed_bridge_strength':sorted(REMOVE),
            'entry':entry,'checked_transition_chain':reports,
            'missing':'Empty tray under parked other modules must be checked separately. Geometry only; actual stiffness of the reduced locator and force transfer unverified.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--variant',default='B-dogbone')
    p.add_argument('--brief',action='store_true')
    p.add_argument('-o','--output',type=Path)
    a=p.parse_args()
    data=run(a.variant,a.brief)
    js=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(js)
    else:print(js,end='')
