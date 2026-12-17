#!/usr/bin/env python3
"""Draft real Chromium gate for exact local QuadCuber HTML, no install/download."""
import argparse, hashlib, importlib.util, json, re, subprocess, sys
from pathlib import Path

EXACT={
 'r8': ('6d490f755cf7be1dec955e4c4ea57729facc6d84dd7b45190f0b0c3168448342','feed72','axial-core.ldr'),
 'palm': ('403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e','approach-00','c-approach-00.ldr'),
 'table': ('542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c','yf34','outboard50-yf34-hold-nominal-withdrawal-only.ldr'),
}
class Blocked(Exception):pass
def digest(b):return hashlib.sha256(b).hexdigest()
def pin(k,p):
 if not p.is_file():raise Blocked(f'ARTIFACT_MISSING: {k}')
 b=p.read_bytes()
 if digest(b)!=EXACT[k][0]:raise Blocked(f'ARTIFACT_SHA_MISMATCH: {k}; received {digest(b)}')
 m=re.search(rb'<script id="payload"[^>]*>([\s\S]*?)</script>',b)
 if not m:raise Blocked(f'MISSING_FROZEN_PAYLOAD: {k}')
 return json.loads(m[1])
def version(bin):
 p=Path(bin)
 if not p.is_absolute() or not p.is_file():raise Blocked('NO_CHROMIUM_EXECUTABLE: give an existing absolute binary')
 try:
  r=subprocess.run([str(p),'--version'],capture_output=True,text=True,timeout=8)
 except (OSError,subprocess.TimeoutExpired) as e:raise Blocked('NO_CHROMIUM_EXECUTABLE: version command could not run') from e
 if r.returncode or not re.search(r'(?i)(?:chromium|chrome|headless.shell).*?\d+\.',r.stdout):
  raise Blocked(f'NO_CHROMIUM_EXECUTABLE: version command exit={r.returncode}; controlled browser runner absent')
 return r.stdout.strip().splitlines()[0]
def midpoint(rect,v):
 l=max(0,rect['x']);r=min(v['width'],rect['x']+rect['width']);t=max(0,rect['y']);b=min(v['height'],rect['y']+rect['height'])
 safe=min((r-l)/2,(b-t)/2)
 if safe<35:raise Blocked('CANVAS_CLIPPED: no room for the gestures in this viewport')
 return (l+r)/2,(t+b)/2,min(76,safe-2)
def key(d):
 return tuple(d.get(f) for f in ('family','version','sample','root','poseSha256','fault','drawnTriangles'))
def same_pose(a,b):
 assert key(a)==key(b),(key(a),key(b))
 assert b.get('ready')=='true'
def env_ok(browser_bin):
 binver=version(browser_bin)
 if importlib.util.find_spec('playwright') is None:raise Blocked('NO_PREINSTALLED_PLAYWRIGHT')
 return binver
def dom(page):
 return page.locator('#view').evaluate('(el)=>({...el.dataset})')
def ready(page,pair):
 try:
  page.wait_for_function("""([root,id])=>{
   const d=document.getElementById('view').dataset;
   return d.root===root&&d.sample===id&&d.ready==='true'&&Number(d.drawnTriangles)>100;
  }""",arg=list(pair),timeout=35000)
 except Exception as e:
  if '3D 未能载入' in page.locator('#render-status').inner_text():raise Blocked('REAL_WEBGL_UNAVAILABLE: artifact cannot initialize local WebGL') from e
  raise
 d=dom(page)
 assert 'HOLD' in page.locator('#status-badge').inner_text()
 return d
def changed(page,a):
 page.wait_for_function("(v)=>document.getElementById('view').dataset.camera!==v",
  arg=a['camera'],timeout=8000)
 b=dom(page);same_pose(a,b)
 return b
def initial(k,page):
 if k=='table':page.locator('#sample').select_option('yf34')
 return ready(page,(EXACT[k][2],EXACT[k][1]))
def visible_rect(page):
 node=page.locator('#view canvas')
 assert node.count()==1
 node.scroll_into_view_if_needed()
 b=node.bounding_box()
 if not b:raise Blocked('CANVAS_CLIPPED: no browser canvas box')
 x,y,r=midpoint(b,page.viewport_size)
 assert page.evaluate('([x,y])=>document.elementFromPoint(x,y)===document.querySelector("#view canvas")',[x,y]),'Canvas is not the hit target'
 return node,x,y,r
def sample_pixel_block(canvas):
 # Actual framebuffer translated through Chromium compositor. No PNG is saved.
 return digest(canvas.screenshot(animations='disabled',timeout=10000))
def move_camera(page,context,mobile):
 canvas,x,y,r=visible_rect(page)
 info=canvas.evaluate("""canvas=>{
   const c=canvas.getContext('webgl2');
   return c&&!c.isContextLost()?{width:c.drawingBufferWidth,height:c.drawingBufferHeight,api:c.getParameter(c.VERSION)}:null;
 }""")
 if not info or min(info['width'],info['height'])<=1:raise Blocked('REAL_WEBGL_UNAVAILABLE: no active WebGL2 framebuffer')
 cdp=context.new_cdp_session(page) if mobile else None
 def touch(t,*points):
  cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[
   dict(x=x+dx,y=y+dy,id=i+1) for i,(dx,dy) in enumerate(points)]})
 before=dom(page); orig_pixels=sample_pixel_block(canvas)
 if mobile:
  touch('touchStart',(0,0))
  for j in (1,2,3):touch('touchMove',(r*j/4,-r*j/9))
  touch('touchEnd')
 else:
  page.mouse.move(x,y);page.mouse.down()
  page.mouse.move(x+r*.7,y-r*.32,steps=4)
  page.mouse.up()
 after=changed(page,before)
 rotated=sample_pixel_block(canvas)
 assert orig_pixels!=rotated,'Camera changed numerically, but actual displayed pixels did not'
 if mobile:
  f=r*.3
  touch('touchStart',(-f,0),(f,0))
  for j in (1,2,3):touch('touchMove',(-f-j*3,0),(f+j*3,0))
  touch('touchEnd')
 else:page.mouse.wheel(0,-420)
 scaled=changed(page,after)
 scaled_pixels=sample_pixel_block(canvas)
 assert rotated!=scaled_pixels,'Zoom did not change actual displayed pixels'
 return dict(actualFramebuffer=info,viewport=page.viewport_size,camera=[before['camera'],after['camera'],scaled['camera']],
     pixelFrameHashes=[orig_pixels,rotated,scaled_pixels],sourceKeyUnchanged=key(scaled)==key(before))
def negative(k,page):
 entry=dom(page)
 if k=='r8':
  page.locator('#request-collar').click()
  assert '无同版 Y58' in page.locator('#route-stop').inner_text()
  same_pose(entry,dom(page))
  for name in ['feed40','feed395','feed355','feed115','feed0']:
   page.locator('#next').click();ready(page,('axial-core.ldr',name))
  assert page.locator('#next').is_disabled()
  out=dom(page)
  page.locator('#request-collar').click();same_pose(out,dom(page))
  return ['unmatched Y58 retains exact pose','six same-root exact ids','seat hard hold']
 if k=='palm':
  page.locator('#cassette-unmatched').select_option('侧向装入四枚盒销')
  assert '无匹配' in page.locator('#cassette-missing').inner_text()
  same_pose(entry,dom(page))
  page.locator('#cassette-next').click()
  ready(page,('c-approach-01.ldr','approach-01'))
  page.locator('#cassette-fault').click()
  red=ready(page,('c50-no-carrier-pins-escape-plus8.ldr','no-pin-escape'))
  assert page.locator('#cassette-next').is_disabled()
  page.locator('#cassette-unmatched').select_option('U层转动')
  same_pose(red,dom(page))
  return ['missing carrier-pin motion retains exact pose','manual native next','independent red retains pose and blocks normal next']
 if k=='table':
  # Explicit negative input to existing UI, not a browser security bypass.
  page.locator('#sample').evaluate("(s)=>{s.value='old-600';s.dispatchEvent(new Event('change',{bubbles:true}))}")
  assert '无匹配' in page.locator('#evidence-feedback').inner_text()
  same_pose(entry,dom(page))
  page.locator('#missing-d').click()
  same_pose(entry,dom(page))
  page.locator('#inspect-shaft-fault').click()
  red=ready(page,('outboard50-single-shaft-ax0-fault.ldr','ax0'))
  assert red['fault']=='shaft-latched'
  assert page.locator('#sample').is_disabled() and page.locator('#inspect-fault').is_disabled()
  page.locator('#sample').evaluate("(s)=>{s.value='yf0';s.dispatchEvent(new Event('change',{bubbles:true}))}")
  same_pose(red,dom(page))
  page.locator('#exit-shaft-fault').click()
  restored=ready(page,(EXACT[k][2],EXACT[k][1]));same_pose(entry,restored)
  return ['old-600 choice cannot switch','unmatched D retains exact pose','independent shaft-Red blocks other models','explicit same-version return']
 raise AssertionError(k)
def run_browser(chromium,paths,progress):
 from playwright.sync_api import sync_playwright
 expected=[]
 with sync_playwright() as pw:
  try:
   browser=pw.chromium.launch(executable_path=chromium,headless=True,chromium_sandbox=True,
    args=['--disable-background-networking'])
  except Exception as e:raise Blocked('CHROMIUM_LAUNCH_BLOCKED: installed binary or required sandbox unavailable') from e
  progress['browserWindowActuallyExecuted']=True
  progress['completedRealBrowserScenes']=expected
  try:
   for k,path in paths.items():
    cases=[]
    for mobile in (False,True):
     context=browser.new_context(viewport={'width':390 if mobile else 1110,'height':844 if mobile else 900},
                       is_mobile=mobile,has_touch=mobile,device_scale_factor=1,offline=True,
                       service_workers='block',accept_downloads=False)
     net=[];errors=[]
     def route(r):
      net.append(r.request.url.split(':',1)[0]);r.abort()
     context.route(re.compile(r'^(?:https?|wss?)://',re.I),route)
     page=context.new_page()
     page.on('pageerror',lambda e:errors.append(type(e).__name__))
     page.goto(path.as_uri(),wait_until='domcontentloaded')
     info=initial(k,page)
     gesture=move_camera(page,context,mobile)
     n=negative(k,page)
     assert not net and not errors,(net,errors)
     cases.append(dict(mode='Chromium touch emulation' if mobile else 'Chromium mouse',nativePose=key(info),
      gesture=gesture,negativeChecks=n,networkAttempts=len(net),scriptErrors=errors))
     context.close()
    expected.append(dict(case=k,artifactSHA256=EXACT[k][0],cases=cases))
  finally:browser.close()
 return expected
def main():
 p=argparse.ArgumentParser()
 for k in EXACT:p.add_argument('--'+k,type=lambda x:Path(x).resolve(),required=True)
 p.add_argument('--chromium',required=True);p.add_argument('--report',type=Path,required=True)
 p.add_argument('--preflight',action='store_true')
 args=p.parse_args();paths={k:getattr(args,k) for k in EXACT}
 report=dict(status='NOT_TESTED',browserWindowActuallyExecuted=False,webglRenderedPixelsValidated=False,touchHardwareValidated=False,
             physicalMovement=False,productionSolve=False,deploy=False)
 code=0
 try:
  for k,path in paths.items():pin(k,path)
  report['verifiedInputArtifactSHA256']={k:EXACT[k][0] for k in paths}
  report['browserVersion']=env_ok(args.chromium)
  if args.preflight:
   report['status']='PREREQUISITES_PRESENT_NOT_TESTED'
  else:
   run_browser(args.chromium,paths,report)
   report.update(status='PASS_REAL_CHROMIUM_WEBGL_AND_INPUT',browserWindowActuallyExecuted=True,webglRenderedPixelsValidated=True)
 except Blocked as e:report.update(status='BLOCKED_NOT_A_PASS',reason=str(e));code=3
 except Exception as e:
  report.update(status='TEST_FAILED_NOT_A_PASS',error=type(e).__name__,reason=re.sub(r'file://[^\s\]]+|/(?:tmp|home|workspace)/[^\s\]]+','<local-path>',str(e))[:650]);code=1
 args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(report['status']+((': '+report['reason']) if 'reason' in report else ''))
 return code
if __name__=='__main__':sys.exit(main())
