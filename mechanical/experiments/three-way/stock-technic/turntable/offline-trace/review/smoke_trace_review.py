#!/usr/bin/env python3
"""Exercise only local file:// UI with system Chromium and the network disabled."""
import argparse,gzip,json,os,time
from pathlib import Path
from playwright.sync_api import sync_playwright

def run(D,html,output):
 src={k:json.loads(gzip.decompress((D/f'legal-{k}.trace.json.gz').read_bytes())) for k in 'ab'}
 results=[]
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
  for mobile in (False,True):
   tag='mobile-390' if mobile else 'desktop'
   c=browser.new_context(offline=True,is_mobile=mobile,has_touch=mobile,viewport={'width':390 if mobile else 1320,'height':835 if mobile else 860},device_scale_factor=1)
   page=c.new_page();page.set_default_timeout(20000)
   requests=[];errs=[]
   page.on('request',lambda req:requests.append(req.url))
   page.on('pageerror',lambda err:errs.append(str(err)))
   u=html.resolve().as_uri();page.goto(u,wait_until='domcontentloaded')
   loaded={};facts=[]
   for key in 'ab':
    start=time.perf_counter()
    if key!='a':page.locator('#case-select').select_option(key)
    page.wait_for_function("k=>!document.querySelector('#review').hidden && document.querySelector('#load-status').dataset.case===k",arg=key)
    loaded[key]={'browserHashDecodeParseRenderMs':int(page.locator('#load-status').get_attribute('data-load-ms')),
                 'observerWaitMs':round(1000*(time.perf_counter()-start))}
    assert page.locator('#sticky-hold').inner_text().count('HOLD')==1
    assert page.locator('#hardware-stickers').inner_text()=='0'
    t=src[key]
    assert page.locator('#net').get_attribute('data-facelets')==t['input']['facelets']
    assert len(page.locator('#net .tile').all())==54
    index,s=next((i,q) for i,q in enumerate(t['stages']) if q['name']=='bottom_layer_turn')
    page.locator('#step-select').select_option(str(s['seq']))
    page.locator('#stage-select').select_option(str(index))
    assert page.locator('#review').get_attribute('data-stage')=='bottom_layer_turn'
    assert '穿齿' in page.locator('#domain').inner_text() and '持矩' in page.locator('#hold-reason').inner_text()
    before,after=s['predictionOnly']['before'],s['predictionOnly']['after']
    last=len(s['frames'])-1;scroll=page.locator('#frame-scrub').get_attribute
    assert page.locator('#net').get_attribute('data-facelets')==before
    assert page.locator('#frame-scrub').input_value()=='0'
    page.locator('#last-frame').click()
    assert page.locator('#frame-scrub').input_value()==str(last)
    assert page.locator('#net').get_attribute('data-facelets')==after
    assert float(page.locator('#joint-table').get_attribute('data-value'))==s['lastPose']['joints']['table']
    page.locator('#prev-frame').click()
    assert page.locator('#frame-scrub').input_value()==str(last-1)
    assert page.locator('#net').get_attribute('data-facelets')==before
    page.locator('#first-frame').click();page.locator('#next-frame').click()
    assert float(page.locator('#joint-table').get_attribute('data-value'))==s['frames'][1]['joints']['table']
    page.locator('#axis-select').select_option('1')
    axis=page.locator('#axis-chart');axis.scroll_into_view_if_needed();bounds=axis.bounding_box()
    yy=bounds['y']+bounds['height']*.46
    xx=lambda p: bounds['x']+bounds['width']*(55+525*p)/600
    if mobile:
     cdp=c.new_cdp_session(page)
     cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':xx(.2),'y':yy}]})
     cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':xx(.63),'y':yy}]})
     cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
     cdp.detach()
    else:
     page.mouse.move(xx(.2),yy);page.mouse.down();page.mouse.move(xx(.63),yy,steps=8);page.mouse.up()
    i=int(page.locator('#frame-scrub').input_value())
    assert abs(i/last-.63)<.025,(tag,i,last)
    assert float(page.locator('#joint-drive').get_attribute('data-value'))==s['frames'][i]['joints']['drive']
    assert page.locator('#net').get_attribute('data-facelets')==before
    facts.append({'case':key,'DPhase':index,'lastFrame':last,'draggedTo':i,'signedCupEndDegrees':s['lastPose']['joints']['table']})
    # A rigid flip changes independently displayed orientation with no sticker change in the same stage.
    x,sx=next((i,q) for i,q in enumerate(t['stages']) if q['name']=='whole_flip_x')
    page.locator('#step-select').select_option(str(sx['seq']));page.locator('#stage-select').select_option(str(x))
    beforeX=page.locator('#net').get_attribute('data-facelets');q0=page.locator('#world-quaternion').inner_text()
    page.locator('#last-frame').click()
    assert page.locator('#net').get_attribute('data-facelets')==beforeX
    assert page.locator('#world-quaternion').inner_text()!=q0
    assert 'HOLD' in page.locator('#hold-reason').inner_text()
    assert page.locator('#hardware-stickers').inner_text()=='0'
   page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
   page.wait_for_timeout(150)
   assert abs(page.locator('#sticky-hold').bounding_box()['y'])<1
   assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
   assert not errs,errs
   external=[u for u in requests if u.startswith(('https:','http:','ws:','wss:'))]
   assert not external,external
   results.append({'viewport':tag,'loadings':loaded,'realSampleControls':facts,'requestsObserved':requests,'externalNetworkRequests':len(external),'pageErrors':errs,'topHoldSticky':True,'physicalStickerCommits':0,'wholeRotationDistinctFromStickerPrediction':True})
   page.screenshot(path=str(output.parent/(tag+'-review.png')),animations='disabled')
   c.close()
  browser.close()
 output.write_text(json.dumps({'mode':'offline local file Chromium; simulated mobile touch, not user hardware','browserExecutable':os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),'checked':results},indent=2)+'\n')
 return results
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('--html',type=Path,default=Path('600-offline-trace-review.html'));p.add_argument('--output',type=Path,default=Path('chromium-offline-proof.json'));a=p.parse_args()
 run(a.evidence,a.html,a.output)
 print(a.output.read_text())
