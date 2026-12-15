import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser()
ap.add_argument('html',type=Path);ap.add_argument('chrome',type=Path)
a=ap.parse_args()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=a.chrome,args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':1180,'height':800})
 errors=[]; requests=[]
 page.on('pageerror', lambda x:errors.append(str(x)))
 page.on('request', lambda x:requests.append(x.url) if x.url.startswith(('http:', 'https:')) else None)
 page.context.set_offline(True)
 page.goto(a.html.resolve().as_uri(),wait_until='domcontentloaded',timeout=35000)
 page.wait_for_selector('#views canvas',timeout=15000)
 assert page.locator('#views canvas').count()==3
 shots=page.locator('.shot')
 counts=[int(shots.nth(i).get_attribute('data-instances')) for i in range(3)]
 assert min(counts)>=160
 for label in ['全张开','滚转 45°','滚转 180°']:
  page.get_by_role('button',name=label,exact=True).evaluate('(b)=>b.click()')
  assert page.locator('#status').inner_text().startswith(label)
 page.get_by_role('button',name='只看夹端',exact=True).evaluate('(b)=>b.click()')
 assert [int(shots.nth(i).get_attribute('data-instances')) for i in range(3)]==[20,26,86]
 box=page.locator('#views canvas').first.bounding_box()
 init=page.locator('body').get_attribute('data-orbit')
 page.mouse.move(box['x']+80,box['y']+80);page.mouse.down();page.mouse.move(box['x']+100,box['y']+94);page.mouse.up()
 assert page.locator('body').get_attribute('data-orbit')!=init
 page.set_viewport_size({'width':390,'height':830})
 assert page.locator('html').evaluate('e=>e.scrollWidth')<=390
 assert not requests and not errors, (requests,errors)
 print('three native-mesh canvases; three tested poses; focus filtering; synchronized drag; 390px; no network or page errors',counts)
 b.close()
