#!/usr/bin/env python3
"""Same-source 33-piece 95658 empty coupon. Outputs only signed numeric evidence."""
import argparse, hashlib, importlib.util, json, math, sys
from pathlib import Path

PIN={'refs-only.py':'10503e39b9c85c64877c24d2ab56ffe4335002604079fe48d314edf24d9fee1e',
     'zero33.json':'74e8f2d59ef0953e2aea71e17291f1abcbfdcc20514e8f882ce044399a5a257e',
     'mpd_geometry.py':'f47c714668412db6377c6e6eb7f6ea85ad6f5470e037bcd10202d76b83251c42',
     'native_fast.py':'44227eb31171cc2f146a9ddaa2535dda1b907d354bc1386b0fa5f6fdc07b7695'}
HEAD='cf5fb014d18c52c87482ef2fedfe6d5c5ab24800'


def sha(x):return hashlib.sha256(x).hexdigest()

def stable(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode())

def need(ok,message):
    if not ok:raise ValueError(message)

def verify(path):
    need(path.is_file() and sha(path.read_bytes())==PIN[path.name],f'source not verified: {path.name}')

def mod(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


def run(a):
    root=a.published_refs.resolve(); helper=a.published_helpers.resolve()
    for n in ('refs-only.py','zero33.json'):verify(root/n)
    for n in ('mpd_geometry.py','native_fast.py'):verify(helper/n)
    sys.dont_write_bytecode=True;sys.path.insert(0,str(helper))
    refs=mod(root/'refs-only.py','local_locked_empty33');mesh=mod(helper/'mpd_geometry.py','official_empty33_geometry')
    import numpy as np
    stock,bus=refs.read_git_stock(a.repo);lock=refs.read_reference_lock();closure=refs.closure(stock,lock['rows'],bus)
    mesh.PARTS.update(stock);mesh.native.cache_clear()
    fixed_expected={'99550c01-case','statorSill','ear:16.0','ear:32.0'}
    roots=[];q0=None
    for r in lock['rows']:
        k=r['id'];p=r['part'];q=np.asarray(r['matrixRowMajor'],float).reshape(3,3);t=np.asarray(r['xyzLdu'],float);color=r['color']
        if k=='nativeMotor':
            q0=q
            need(np.array_equal(t,[0,0,0]) and np.array_equal(q0@[1,0,0],[0,1,0]),'rotor axis changed')
            roots.extend([('99550c01-case',bus[0][-1],color,t,q),('99617c01-rotor',bus[1][-1],int(bus[1][1]),t,q)])
        else:roots.append((k,p,color,t,q))
    need(len(roots)==34 and {r[0] for r in roots if r[0] in fixed_expected}==fixed_expected,'34 CAD root split changed')
    exact={k:mesh.o(p[:-4]) for k,p,_,_,_ in roots}
    def packed(t):
        rounded=np.round(np.asarray(t),9)
        need(np.isfinite(rounded).all(),'nonfinite native numeric source')
        return np.where(rounded==0,0.,rounded).tolist()
    def fmt(z):
        n=round(float(z),9);return format(n if n else 0.,'g')
    def state(angle):
        R=mesh.rot('y',angle);dynamic=[];fixed=[];physical_fixed=[];rpos={};serialized=[];typed=[]
        for k,p,c,t,q in roots:
            is_fixed=k in fixed_expected
            z,v=(t,q) if is_fixed else (R@t,R@q)
            typed.append(' '.join(map(str,('1',c,*(fmt(x) for x in z),*(fmt(x) for x in v.flat),p))))
            row={'id':k,'part':p,'color':c,'posLdu':packed(z),'rotationRowMajor':packed(v.flatten())}
            if is_fixed:fixed.append(row)
            serialized.append(row);rpos[k]=packed(.4*z)
            r=(k,mesh.apply(exact[k],v,.4*z));(dynamic if not is_fixed else physical_fixed).append(r)
        need(len(physical_fixed)==4 and len(dynamic)==30,'fixed or moving grouping changed')
        piv=np.eye(4);piv[:3,:3]=q0.T@R@q0
        good=mesh.rot('x',angle)
        need(np.allclose(piv[:3,:3],good,atol=1e-10,rtol=0.),'parent-local joint is not the original +X axis')
        orphan=[];named=[]
        for x,g in dynamic:
            gl,gh=g.min((0,1)),g.max((0,1))
            for y,h in physical_fixed:
                if (gh<h.min((0,1))-1e-8).any() or (h.max((0,1))<gl-1e-8).any():continue
                w=mesh.fast_test(g,h)
                if w is None:continue
                one=[x,y,w]
                (named if (x,y)==('99617c01-rotor','99550c01-case') else orphan).append(one)
        return {'angle':angle,'posePlacementSHA256':stable(serialized),'fixedRowsSHA256':stable(fixed),
                 'rightRailOriginMm':rpos['hi-side:32.0'],'fixedEarOriginsMm':[rpos['ear:16.0'],rpos['ear:32.0']],
                 'jointMatrixInFixedOemCaseRowMajor':packed(piv.flatten()),
                 'nativeCaseRotorNamedStrict':named,'strictNonMating':orphan},typed,fixed
    unique={};zero_fixed=None
    for angle in [0,-22.5,-45,-67.5,-90,22.5,45,67.5,90]:
        q,line,fixed=state(angle)
        if zero_fixed is None:zero_fixed=fixed
        need(fixed==zero_fixed and len(line)==34,'fixed native placement or root population changed')
        if abs(angle)==90:
            published=refs.print_refs(lock['rows'],bus,angle)
            need([u for u in published.decode().splitlines() if u.startswith('1 ')]==line,'endpoint differs from published 33 refs-only')
        need(not q['strictNonMating'],f'locally disallowed strict hit on sample {angle}')
        unique[angle]=q
    signed=[]
    for sign in (-1,1):
        points=[unique[sign*t] for t in [0,22.5,45,67.5,90]]
        endpoint=sha(refs.print_refs(lock['rows'],bus,sign*90))
        identity={'scope':'unpowered-empty-local-coupon','zeroPlacementSHA256':PIN['zero33.json'],
           'orderedPosePlacementSHA256':[q['posePlacementSHA256'] for q in points], 'signedTargetAngle':sign*90,
           'nativeBodyJoint':'99617c01-rotor::99550c01-case:+X-in-parent/+Y-in-fixture'}
        signed.append(dict(sign=sign,orderedSampleDigest=stable(identity),officialEndpointSHA256=endpoint,points=points))
    for t in [0,22.5,45,67.5,90]:
        u,v=unique[-t]['rightRailOriginMm'],unique[t]['rightRailOriginMm']
        need(u[:2]==v[:2] and np.isclose(u[2],-v[2]),'expected projection relationship changed')
    ears=unique[0]['fixedEarOriginsMm'];need(ears[0][:2]==ears[1][:2],'front ear overlay does not match original fixture')
    oblique=[]
    for x in (.65,-.65):
        proj=lambda pos:round((pos[0]-x*pos[2])/math.hypot(x,1),6)
        qs=[proj(unique[q]['rightRailOriginMm']) for q in (0,-90,90)]
        es=[proj(p) for p in ears]
        need(len(set(qs))==3 and es[0]!=es[1],'candidate view projection collapsed signed endpoints or ears')
        oblique.append({'viewerDirectionUnnormalized':[x,0,1], 'rightRailProjectedX0Negative90Positive90mm':qs,
                        'fixedEarsProjectedXmm':es})
    projections={
        'obliqueSeedsNotCalibrated':oblique,
        'obliqueSeedSeparationDeg':round(math.degrees(2*math.atan(.65)),6),
        'frontXYPositiveZ':{'meaning':'math only, selected authored part origin (not a surface)',
           'negative':[m['rightRailOriginMm'][:2] for m in signed[0]['points']], 'positive':[m['rightRailOriginMm'][:2] for m in signed[1]['points']]},
        'sideZYPositiveX':{'meaning':'math only, see opposite Z signs, never pixel visibility',
           'negative':[[m['rightRailOriginMm'][2],m['rightRailOriginMm'][1]] for m in signed[0]['points']],
           'positive':[[m['rightRailOriginMm'][2],m['rightRailOriginMm'][1]] for m in signed[1]['points']]},
        'frontCollapsesTwoFixedEars':True,'frontRailCannotSeparateSigns':True,
        'realVisiblePixelsVerified':False,'actualTwoCamerasEstablished':False}
    return dict(publishedEvidenceCommit=HEAD,scope='unpowered-empty-local-coupon',sourcePins=PIN,
       originalStockObject={'commit':refs.COMMIT,'path':refs.MPD,'blob':refs.BLOB,'sha256':refs.MPD_SHA256,'closureNamesSha256':closure},
       matrixBasis='row-major, fixed motor case parent, fixture axis +Y = motor-parent local +X, origin 0',
       fixedRows=zero_fixed,fixedRowsSHA256=stable(zero_fixed),rotatingBodies=30,
       uniqueAnglesTested=len(unique),pairedNativeBroadScreens=len(unique)*len(fixed_expected)*30,signed=signed,projectionOnly=projections,
       discretelyScreenedOnly=True,fullActionGateEligible=False,DLayerActionBound=False,upperTwoLayersHeld=False,
       browserOrHardwareObserved=False,countsTowardCompleteAction32=False)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ('repo','published-refs','published-helpers'):cli.add_argument('--'+field,required=True,type=Path)
    a=cli.parse_args()
    try:print(json.dumps(run(a),indent=2));return 0
    except (ValueError,KeyError,OSError,ImportError,TypeError) as e:print(f'HOLD: {e}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
