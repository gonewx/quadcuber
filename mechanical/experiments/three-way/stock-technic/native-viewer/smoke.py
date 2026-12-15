"""Desktop mouse and mobile touch/pinch, true Chromium WebGL, no HTTP."""
import argparse,json,math,os
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
def ds(page):
    return page.locator('#view').evaluate('(el)=>({...el.dataset})')
def wait(page,vid,sid):
    page.wait_for_function("([v,s])=>{let d=document.getElementById('view').dataset;return d.ready==='true'&&Number(d.drawnTriangles)>1000&&d.version===v&&d.sample===s}",
        arg=[vid,sid],timeout=90000)
    d=ds(page);assert int(d['vertices'])>1000,d
    return d
def sdiff(a,b):
    return math.dist(list(map(float,a.split(','))),list(map(float,b.split(','))))
def track(page, requests, errors):
    page.on('request',lambda r: requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('console',lambda e: errors.append(e.text) if e.type=='error' else None)
def main():
    q=argparse.ArgumentParser();q.add_argument('file',type=Path,nargs='?',default=HERE/'QuadCuber-原厂三案-离线审阅.html')
    q.add_argument('--screens',type=Path,default=HERE/'qa');a=q.parse_args();a.screens.mkdir(exist_ok=True)
    result=[]
    with sync_playwright() as pw:
      launch=lambda: pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage','--single-process'])
      br=launch()
      desktop=br.new_context(viewport={'width':1080,'height':820},offline=True,accept_downloads=True)
      p=desktop.new_page(); requests=[]; errors=[];track(p,requests,errors)
      p.goto(a.file.resolve().as_uri(),wait_until='domcontentloaded')
      r=wait(p,'r8','s0'); print('desktop R8 ready',r['drawnTriangles'],flush=True)
      node=p.locator('canvas'); rect=node.bounding_box();x=rect['x']+rect['width']*.5;y=rect['y']+rect['height']*.5
      p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+135,y-45,steps=2);p.mouse.up()
      p.wait_for_timeout(500);moved=ds(p)['camera'];assert sdiff(r['camera'],moved)>1
      p.mouse.wheel(0,-540);p.wait_for_timeout(500); wheel=ds(p)['camera'];assert sdiff(moved,wheel)>1
      print('desktop drag and wheel passed',flush=True)
      p.locator('#next').evaluate('(button)=>button.click()');wait(p,'r8','s24');p.locator('#next').evaluate('(button)=>button.click()');wait(p,'r8','s48')
      p.locator('#version').select_option('1');g=wait(p,'g24','dock');assert '零正余量' in p.locator('#version-note').inner_text()
      p.locator('#next').evaluate('(button)=>button.click()');q=wait(p,'g24','return'); print('desktop G24 both ready',g['drawnTriangles'],q['drawnTriangles'],flush=True);assert g['root']!=q['root']
      p.get_by_role('button',name='单臂＋转台').evaluate('(button)=>button.click()');t=wait(p,'table551','locked')
      assert '551' in p.locator('#model-stats').inner_text() and p.locator('#next').is_disabled()
      print('desktop 551 ready',t['drawnTriangles'],flush=True)
      with p.expect_download() as dl:p.locator('#download').evaluate('(button)=>button.click()')
      assert dl.value.suggested_filename.endswith('.mpd')
      result.append(dict(surface='Chromium desktop actual WebGL', checked='R8 3, G24 2, 551 1 + mouse drag, wheel, native MPD download',requests=requests,errors=errors,camera_drag_distance=sdiff(r['camera'],moved),wheel_camera_distance=sdiff(moved,wheel),table_vertices=t['vertices']))
      assert not requests and not errors,(requests,errors)
      (a.screens/'chromium-desktop.json').write_text(json.dumps(result[0],ensure_ascii=False,indent=2)+'\n')
      br.close();br=launch()
      phone=br.new_context(viewport={'width':390,'height':844},screen={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1.5,offline=True)
      p=phone.new_page();requests=[];errors=[];track(p,requests,errors)
      p.goto(a.file.resolve().as_uri(),wait_until='domcontentloaded');phone_r8=wait(p,'r8','s0')
      p.locator('#version').select_option('1');phone_g24=wait(p,'g24','dock');print('mobile R8 and G24 ready',phone_r8['drawnTriangles'],phone_g24['drawnTriangles'],flush=True)
      p.get_by_role('button',name='单掌原厂夹具').evaluate('(button)=>button.click()');u=wait(p,'palm428','neutral');print('mobile neutral 428 ready',u['drawnTriangles'],flush=True)
      p.locator('#sample').select_option('1');v=wait(p,'palm428','upper')
      p.locator('#sample').select_option('2');wait(p,'palm428','blocked')
      assert '穿入' in p.locator('#sample-note').inner_text()
      p.locator('#sample').select_option('1');wait(p,'palm428','upper')
      p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(350)
      c=phone.new_cdp_session(p)
      rr=p.locator('canvas').bounding_box();x=rr['x']+rr['width']*.5;y=min(690,rr['y']+rr['height']*.55)
      start=ds(p)['camera']
      c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y,'id':1}]})
      for k in range(1,6):c.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+k*12,'y':y-k*4,'id':1}]})
      c.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
      p.wait_for_timeout(450); dragged=ds(p)['camera'];assert sdiff(start,dragged)>1
      c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x-22,'y':y,'id':1},{'x':x+22,'y':y,'id':2}]})
      for k in range(1,7):
       c.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x-22-k*5,'y':y,'id':1},{'x':x+22+k*5,'y':y,'id':2}]})
      c.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
      p.wait_for_timeout(450);pinch=ds(p)['camera'];assert sdiff(dragged,pinch)>1
      assert p.evaluate('document.documentElement.scrollWidth===window.innerWidth')
      print('mobile touch gestures and layout passed',flush=True)
      result.append(dict(surface='Chromium mobile viewport actual touch',checked='largest R8 and G24 renders; 428 neutral/up/blocked + one-finger drag/two-finger pinch, scroll and width',
            requests=requests,errors=errors,R8_triangles=phone_r8['drawnTriangles'],G24_triangles=phone_g24['drawnTriangles'],vertices=v['vertices'],touch_camera_distance=sdiff(start,dragged),pinch_camera_distance=sdiff(dragged,pinch)))
      assert not requests and not errors,(requests,errors)
      br.close()
    (a.screens/'chromium-offline.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
