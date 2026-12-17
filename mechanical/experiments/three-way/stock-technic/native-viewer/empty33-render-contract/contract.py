#!/usr/bin/env python3
"""Unintegrated optional test for one real click on the empty 33 coupon. Default is HOLD."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sys

SOURCE_SHA='d7989f03f9650d1d7e4929cf408cd39d2ef1bef434147198f1e64bf6591d5a5c'
TRIAL='95658-empty33-local-v1'
SCOPE='unpowered-empty-local-coupon'
HOOK='qcEmpty33Witness'
BUTTON='button[data-qc-empty33-next]'
ATTRS=('data-trial-key','data-route-sha256','data-from-sha256','data-target-sha256')
HEX=re.compile(r'^[a-f0-9]{64}$')


def need(ok,reason):
    if not ok:raise ValueError(reason)


def exact_proof(path):
    raw=path.read_bytes();need(sha256(raw).hexdigest()==SOURCE_SHA,'wrong exact numerical source identity')
    d=json.loads(raw);need(d['scope']==SCOPE and not d['fullActionGateEligible'] and not d['countsTowardCompleteAction32'] and d['uniqueAnglesTested']==9,'wrong source purpose')
    neg,pos=d['signed'];need([x['angle'] for x in pos['points']]==[0,22.5,45,67.5,90] and [x['angle'] for x in neg['points']]==[0,-22.5,-45,-67.5,-90],'wrong signed source order')
    [f]=[x for x in d['fixedRows'] if x['id']=='99550c01-case'];need(f['posLdu']==[0,0,0] and f['part']=='99550c01.dat','wrong native case body')
    k=f['rotationRowMajor'];case=k[:3]+[0]+k[3:6]+[0]+k[6:]+[0,0,0,0,1]
    need(len(case)==16,'invalid pinned mount')
    return dict(route=pos['orderedSampleDigest'],levels=pos['points'],otherRoute=neg['orderedSampleDigest'],
        negativeFirst=neg['points'][1]['jointMatrixInFixedOemCaseRowMajor'],fixedRows=d['fixedRowsSHA256'],fixedCase=case)


def vector(v,n):
    need(isinstance(v,(list,tuple)) and len(v)==n and all(type(x) in (float,int) and math.isfinite(x) for x in v),'not a finite rendered matrix/vector')
    return v


def near(a,b,tol=1e-6):return max(abs(x-y) for x,y in zip(a,b))<=tol


def mul(a,b):return [sum(a[4*r+i]*b[4*i+c] for i in range(4)) for r in range(4) for c in range(4)]


def inverse_rigid(m):
    m=vector(m,16);need(near(m[12:],[0,0,0,1]),'wrong homogeneous row convention')
    t=[m[3],m[7],m[11]];r=[m[i] for i in (0,4,8,1,5,9,2,6,10)]
    d=r[0]*(r[4]*r[8]-r[5]*r[7])-r[1]*(r[3]*r[8]-r[5]*r[6])+r[2]*(r[3]*r[7]-r[4]*r[6])
    inv=[x for j in (0,3,6) for x in (*r[j:j+3],-sum(q*v for q,v in zip(r[j:j+3],t)))] + [0,0,0,1]
    need(abs(d-1)<1e-6 and near(mul(inv,m),[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]),'fixture/rotor observer read non-rigid basis')
    return inv


def observe(v,ref,n):
    need(isinstance(v,dict) and v.get('schema')=='quadcuber.33.empty.render-witness/v1','actual rendered-witness hook unsupported')
    need(v['scope']==SCOPE and v['trialKey']==TRIAL and v['routeSHA256']==ref['route'],'wrong empty case or sequence')
    need(v['stationIndex']==n and v['poseSHA256']==ref['levels'][n]['posePlacementSHA256'],'wrong or skipped native placement')
    need(v['rotorId']=='99617c01-rotor' and v['statorId']=='99550c01-case','rendered wrong stock endpoints')
    need(v['fixedRowsSHA256']==ref['fixedRows'],'fixed source identity mutated')
    need(v['drawnTriangles']>0 and min(vector(v['viewport'],3))>0,'no actual geometry or invalid viewport')
    vector(v['cameraWorld'],16);vector(v['cameraProjection'],16)
    need(all(type(v[k]) is int and v[k]>=0 for k in ('requestSerial','commitSerial','frameSerial')),'missing render/intent counters')
    return v


IMMOBILE=('cameraWorld','cameraProjection','viewport','fixtureRootWorld','statorWorld','fixedRowsSHA256','drawnTriangles')


def check_single_step(before,after,ref):
    b=observe(before,ref,0);a=observe(after,ref,1)
    for k in IMMOBILE:need(a[k]==b[k],k+' moved during fixed-camera empty click')
    need(a['requestSerial']==b['requestSerial']+1 and a['commitSerial']==b['commitSerial']+1 and
         a['frameSerial']>b['frameSerial'] and a['lastOutcome']=='accepted' and a['lastReason'] is None,'not exactly one accepted next click observed after render')
    need(a['rotorWorld']!=b['rotorWorld'],'signed rotor did not move')
    for i,s in enumerate((b,a)):
        fixture_case=mul(inverse_rigid(s['fixtureRootWorld']),s['statorWorld'])
        need(near(fixture_case,ref['fixedCase']),'stator not mounted at original OEM case basis')
        rel=mul(inverse_rigid(s['statorWorld']),s['rotorWorld'])
        need(near(rel,ref['levels'][i]['jointMatrixInFixedOemCaseRowMajor']),'wrong signed rotor joint relative-to-stator matrix')


def check_reject(before,after,reason,ref):
    b=observe(before,ref,0);a=observe(after,ref,0)
    for k in IMMOBILE+('rotorWorld',):need(a[k]==b[k],k+' changed after a rejected click')
    need(a['requestSerial']==b['requestSerial']+1 and a['commitSerial']==b['commitSerial'] and a['frameSerial']>=b['frameSerial'] and
         a['lastOutcome']=='rejected' and a['lastReason']==reason,'invalid request was not explicitly rejected or committed instead')


class Hold(ValueError):
    pass


def html_gate(path,approved):
    raw=path.read_bytes();need(HEX.fullmatch(approved) and sha256(raw).hexdigest()==approved,'not the individually authorized exact HTML artifact')
    if (HOOK.encode() not in raw or b'data-qc-empty33-next' not in raw):raise Hold('HOLD_UNSUPPORTED_EMPTY33_WITNESS')


def read_frame(page):
    return page.evaluate('() => window.qcEmpty33Witness()')


def sync_on_intent(page,old):
    page.wait_for_function('n => typeof window.qcEmpty33Witness === "function" && window.qcEmpty33Witness().requestSerial > n', arg=old['requestSerial'],timeout=9000)
    return read_frame(page)


def live_attempt(path,chromium,ref,progress):
    # Only runs on a separately approved local Chromium after explicit CLI opt-in.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(chromium),headless=True,chromium_sandbox=True,
            args=['--disable-background-networking'])
        progress['browserExecuted']=True
        try:
            context=browser.new_context(offline=True,service_workers='block',viewport={'width':1110,'height':900},device_scale_factor=1)
            external=[]
            def deny(route):external.append(route.request.url.split(':',1)[0]);route.abort()
            context.route(re.compile(r'^(https?|wss?)://',re.I),deny)
            page=context.new_page();errors=[];page.on('pageerror',lambda exc:errors.append(type(exc).__name__))
            page.goto(path.as_uri(),wait_until='domcontentloaded')
            page.wait_for_function('() => typeof window.qcEmpty33Witness === "function" && window.qcEmpty33Witness()?.frameSerial > 0',timeout=9000)
            button=page.locator(BUTTON)
            canvas=page.locator('#view canvas')
            need(button.count()==1 and button.is_visible() and button.is_enabled() and canvas.count()==1 and canvas.is_visible(),'no genuine empty coupon selector/canvas')
            gl=canvas.evaluate('(c)=>{const g=c.getContext("webgl2");return !!(g&&!g.isContextLost()&&g.drawingBufferWidth>1&&g.drawingBufferHeight>1)}')
            need(gl,'no active real WebGL2 canvas')
            want=dict(zip(ATTRS,(TRIAL,ref['route'],ref['levels'][0]['posePlacementSHA256'],ref['levels'][1]['posePlacementSHA256'])))
            get=lambda: button.evaluate('(b, ks) => Object.fromEntries(ks.map(k=>[k,b.getAttribute(k)]))',list(ATTRS))
            put=lambda k,v: button.evaluate('(b,[k,v])=>b.setAttribute(k,v)',[k,v])
            need(get()==want,'unbound default next-button request')
            rejected=[]
            for key,v,reason in [('data-trial-key','outboard50:fixture-only','foreign-trial'),
                                  ('data-route-sha256',ref['otherRoute'],'wrong-route'),
                                  ('data-target-sha256',ref['levels'][2]['posePlacementSHA256'],'wrong-next')]:
                before=read_frame(page)
                # Deliberately change only one untrusted button intent attribute. Real browser click;
                # no pose writes, no replacement hook, no reuse of a mock DOM.
                put(key,v);button.click();after=sync_on_intent(page,before)
                check_reject(before,after,reason,ref)
                put(key,want[key]);need(get()==want,'default button did not restore to exact authorized request');rejected.append(reason)
            before=read_frame(page);button.click();after=sync_on_intent(page,before)
            page.wait_for_function('n=>window.qcEmpty33Witness().frameSerial > n',arg=before['frameSerial'],timeout=9000)
            after=read_frame(page);check_single_step(before,after,ref)
            need(not external and not errors,'unexpected external request or page error')
            progress.update(renderedEmptyClickVerified=True,rejections=rejected,poseSHA256=after['poseSHA256'],sameCameraAndStator=True)
        finally:browser.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for v in ('proof','html'):p.add_argument('--'+v,type=lambda s:Path(s).resolve(),required=True)
    p.add_argument('--approved-html-sha256',required=True);p.add_argument('--chromium',type=Path);p.add_argument('--run-browser',action='store_true')
    a=p.parse_args();r=dict(scope=SCOPE,browserExecuted=False,renderedEmptyClickVerified=False,completeActionGatePassed=False,physicalDVerified=False)
    try:
        ref=exact_proof(a.proof);html_gate(a.html,a.approved_html_sha256)
        if not a.run_browser:raise Hold('HOLD_NO_REAL_BROWSER_EXECUTION_REQUESTED')
        if not (a.chromium and a.chromium.is_absolute() and a.chromium.is_file() and os.access(a.chromium,os.X_OK)):raise Hold('HOLD_NO_APPROVED_LOCAL_CHROMIUM_PATH')
        live_attempt(a.html,a.chromium,ref,r)
        r['status']='PASS_ONE_EMPTY_COUPON_CLICK_ONLY';code=0
    except Hold as e:r['status']=str(e);code=3
    except Exception as e:r.update(status='HOLD_NOT_A_PASS',reason=type(e).__name__+': '+str(e).splitlines()[0]);code=2
    print(json.dumps(r,indent=2));return code

if __name__=='__main__':sys.exit(main())
