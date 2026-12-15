"""Real Chromium extra-variant coverage; base equivalence is covered by sibling smoke.py."""
from pathlib import Path
import argparse,json,os
from playwright.sync_api import sync_playwright
from smoke import wait,track
H=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser();p.add_argument('file',type=Path,nargs='?',default=H/'QuadCuber-原厂三案-离线审阅-扩充.html');a=p.parse_args()
    results=[]
    with sync_playwright() as x:
      b=x.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),headless=True,args=[
          '--no-sandbox','--single-process','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
      c=b.new_context(viewport={'width':390,'height':844},screen={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1.5,offline=True)
      q=c.new_page();requests=[];errors=[];track(q,requests,errors)
      q.goto(a.file.resolve().as_uri(),wait_until='domcontentloaded')
      q.get_by_role('button',name='单臂＋转台').evaluate('(button)=>button.click()')
      until=wait(q,'table551','locked')
      assert q.locator('#next').is_disabled()
      q.locator('#version').select_option('1')
      for n in ('00','06','12'):
        if n!='00':q.locator('#next').evaluate('(button)=>button.click()')
        d=wait(q,'table494',f'q{n}'); assert '494 个' in q.locator('#model-stats').inner_text()
        print('494 real WebGL',n,d['drawnTriangles'],flush=True);results.append(d)
      q.get_by_role('button',name='单掌原厂夹具').evaluate('(button)=>button.click()')
      wait(q,'palm428','neutral')
      q.locator('#version').select_option('1')
      d=wait(q,'palm430','inspection')
      assert '429 个' in q.locator('#model-stats').inner_text() and '430件' in q.locator('#model-stats').inner_text()
      assert q.locator('#next').is_disabled()
      print('430 real WebGL',d['drawnTriangles'],flush=True);results.append(d)
      assert not requests and not errors,(requests,errors)
      b.close()
    (H/'qa').mkdir(exist_ok=True)
    (H/'qa'/'chromium-extra.json').write_text(json.dumps(dict(mode='Chromium mobile viewport 390x844 real WebGL, HTTP offline',requests=requests,errors=errors,actual_rendered=results),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
