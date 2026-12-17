#!/usr/bin/env python3
"""Review-only signed-action assertions plus read-only denial on present frozen coverage.

These functions check supplied observations. They cannot collect browser evidence or
issue PASS_REAL_CHROMIUM_WEBGL_AND_INPUT. The CLI has no positive runtime mode.
"""
from hashlib import sha256
import argparse
import json
import math
from pathlib import Path
import re
import sys

CURRENT_COVERAGE_SHA256='e07e2251097f429dc723636fd6e11d7c8ae0f05f2bb6e72e236446bb57416247'
HEX=re.compile(r'^[0-9a-f]{64}$')
IDENTITY_FIELDS=('mechanism','revision','artifactSHA256','geometryRootSHA256','geometryClosureSHA256',
                 'scope','actionType','actionId','signedDegrees','jointPath','fixedParentPath','axisParent',
                 'fixedAnchorIds','movingIds','witnessIds','sourceKeys','sourceActionSHA256')
HASHES=('artifactSHA256','geometryRootSHA256','geometryClosureSHA256','sourceActionSHA256')


def demand(test,msg):
    if not test:raise ValueError(msg)


def group_digest(g):
    data={k:g[k] for k in IDENTITY_FIELDS}
    return sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def require_group(approved, selected, loaded):
    # approved comes from an independently pinned, reviewed repo manifest; never from selected.
    demand(isinstance(approved,dict) and approved.get('scope')=='complete-installed-mechanism',
           'unapproved, incomplete, or partial assembly')
    demand(all(k in approved and k in selected for k in IDENTITY_FIELDS),'incomplete action binding')
    demand(all(isinstance(approved[k],str) and HEX.fullmatch(approved[k]) for k in HASHES),'invalid approved source identity')
    for k in ('artifactSHA256','geometryRootSHA256','geometryClosureSHA256'):
        demand(loaded.get(k)==approved[k],'loaded geometry/artifact is not the signed complete assembly')
    demand(type(approved['signedDegrees']) is int and approved['signedDegrees'] in (-180,-90,90,180), 'unsigned or unsupported angle')
    demand(approved['actionType'] in ('layer','whole') and len(set(approved['sourceKeys']))>=3,
           'no same-source action/ordered interior witness')
    ids=[approved[k] for k in ('fixedAnchorIds','movingIds','witnessIds')]
    demand(all(isinstance(k,list) and len(set(k))>=2 and len(set(k))==len(k) for k in ids) and not(set(ids[0])&set(ids[1])),
           'missing independent stable/witness instance identities')
    expected=group_digest(approved)
    demand(group_digest(selected)==expected and selected.get('declaredGroupSHA256')==expected,
           'selected action does not match independently signed source group')
    return expected


def vector(v,n):
    demand(isinstance(v,(list,tuple)) and len(v)==n and all(type(x) in (int,float) and math.isfinite(x) for x in v),
           'invalid numeric render witness')
    return v


def dot(a,b):return sum(x*y for x,y in zip(a,b))


def unit(v):
    v=vector(v,3);q=math.sqrt(dot(v,v));demand(q>1e-10,'zero fixture/camera direction')
    return [x/q for x in v]


def near(a,b,tol=1e-5):return max(abs(x-y) for x,y in zip(a,b))<=tol


def delta_times_transpose(a,b):
    return [dot(a[i:i+3],b[j:j+3]) for i in (0,3,6) for j in (0,3,6)]


def axis_matrix(u,degrees):
    x,y,z=u;t=math.radians(degrees);c,s=math.cos(t),math.sin(t);q=1-c
    return [c+x*x*q,x*y*q-z*s,x*z*q+y*s,y*x*q+z*s,c+y*y*q,y*z*q-x*s,z*x*q-y*s,z*y*q+x*s,c+z*z*q]


def require_signed_local_steps(axis, degrees, rotations):
    # Proper normalized rotation factors from actual parent-relative transforms;
    # extracting these cannot replace checking full local/world matrices separately.
    demand(type(degrees) is int and degrees in (-180,-90,90,180),'signed command not supported')
    u=unit(axis);intervals=abs(degrees)//45;step=45 if degrees>0 else -45
    demand(len(rotations)==intervals+1,'missing required signed interior checkpoints')
    I=[1,0,0,0,1,0,0,0,1]
    for raw in rotations:
        r=vector(raw,9)
        det=r[0]*(r[4]*r[8]-r[5]*r[7])-r[1]*(r[3]*r[8]-r[5]*r[6])+r[2]*(r[3]*r[7]-r[4]*r[6])
        demand(near(delta_times_transpose(r,r),I) and abs(det-1)<1e-5,'not true proper joint rotation')
    total=0.;observed=[]
    for old,new in zip(rotations,rotations[1:]):
        d=delta_times_transpose(new,old)
        demand(near(d,axis_matrix(u,step)), 'wrong signed joint step/axis; endpoints alone or camera motion do not count')
        sin=.5*dot(u,[d[7]-d[5],d[2]-d[6],d[3]-d[1]])
        cos=.5*(d[0]+d[4]+d[8]-1)
        total+=math.degrees(math.atan2(sin,cos));observed.append(round(total,5))
    demand(abs(total-degrees)<1e-3,'signed angle not reached')
    return observed


def require_two_views(expected_before_local, expected_final_local, group_sha, expected_body_id, views):
    # Unit-only guard on measurements from a future true browser collector.
    # Native witness visibility and pixels must be independently measured, not stated by page labels.
    need_before=vector(expected_before_local,16);need_final=vector(expected_final_local,16)
    demand(not near(need_before,need_final),'no independent final transform distinct from the signed start')
    demand(len(views)==2,'two independently replayed views required')
    viewdirs=[]
    for v in views:
        demand(v.get('selectedGroupSHA256')==group_sha,'different rendered action group between views')
        demand(v.get('canvasWebGL2') is True and v.get('fixedAnchorsStable') is True,
               'no actual framebuffer or fixed geometry witness')
        before=vector(v.get('cameraBefore'),16);after=vector(v.get('cameraAfter'),16)
        proj=vector(v.get('projectionBefore'),16);ep=vector(v.get('projectionAfter'),16)
        demand(near(before,after,1e-7) and near(proj,ep,1e-7),'camera moved during same-view action evidence')
        viewdirs.append(unit([before[8],before[9],before[10]]))  # actual column-major cameraWorld +Z
        demand(near(vector(v.get('beforeJointLocal'),16),need_before),'expected before joint transform not seen after reset')
        demand(near(vector(v.get('finalJointLocal'),16),need_final),'expected final joint transform not observed')
        demand(isinstance(expected_body_id,str) and v.get('testedBodyId')==v.get('signedBodyId')==expected_body_id, 'wrong observed joint body')
        demand(v.get('nativeMovingROIPixelsChanged') is True and v.get('witnessPresentAtBeforeAndFinal') is True and
               HEX.fullmatch(v.get('beforeCanvasSHA256','')) and HEX.fullmatch(v.get('afterCanvasSHA256','')) and
               v['beforeCanvasSHA256']!=v['afterCanvasSHA256'], 'no actual moving native feature visible in this view')
    cosine=dot(*viewdirs)
    demand(abs(cosine)<=math.cos(math.radians(30))+1e-9,'camera views are not independent by 30 degrees')


def current_denial(p):
    raw=p.read_bytes();demand(sha256(raw).hexdigest()==CURRENT_COVERAGE_SHA256,'unrecognized frozen current coverage')
    report=json.loads(raw);demand(report['browserExecuted'] is False,'current report role changed')
    counts={}
    for k,v in report['cases'].items():
        rows=v['acceptanceRows'];demand(all(not r['boundBeforeKey'] and not r['boundAfterKey'] for r in rows),'unexpected signed binding')
        counts[k]=len(rows)
    demand(counts=={'r8':8,'palm':12,'table':12},'frozen current audit changed candidates')
    return dict(status='HOLD_NO_APPROVED_SIGNED_ACTION_GROUP',by='pinned existing static source only',
                coverageSHA256=CURRENT_COVERAGE_SHA256,blockedSignedRows=sum(counts.values()),blockedByCase=counts,
                browserExecuted=False,webGLVerified=False,hardwareVerified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--current-coverage',type=Path,required=True)
    a=p.parse_args()
    try: print(json.dumps(current_denial(a.current_coverage),indent=2)); return 3
    except (ValueError,KeyError,OSError,TypeError) as exc:
        print(f'HOLD: {exc}',file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
