"""Verify the six inspection roots, actual rendering and gestures, and local native downloads."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright
from build import model
from smoke import ds, track, wait, sdiff

HERE = Path(__file__).resolve().parent
SURFACES = [('four','四机械臂','out8'), ('table','单臂＋转台','table600'), ('palm','单掌原厂夹具','palm472')]

def gestures(page, context, mobile):
    page.evaluate('window.scrollTo(0,0)')
    r = page.locator('canvas').bounding_box()
    x = r['x']+r['width']*.5
    y = r['y']+r['height']*.55
    assert 0 < x < page.viewport_size['width'] and 0 < y < page.viewport_size['height'],r
    before = ds(page)['camera']
    if mobile:
        c = context.new_cdp_session(page)
        def touch(kind,*pairs):
            c.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[{'x':x+dx,'y':y+dy,'id':i+1} for i,(dx,dy) in enumerate(pairs)]})
        touch('touchStart',(0,0))
        for i in range(1,4): touch('touchMove',(14*i,-4*i))
        touch('touchEnd')
    else:
        page.mouse.move(x,y)
        page.mouse.down()
        page.mouse.move(x+115,y-40,steps=3)
        page.mouse.up()
    page.wait_for_function('(a)=>document.querySelector("#view").dataset.camera!==a',arg=before)
    after = ds(page)['camera']
    if mobile:
        touch('touchStart',(-22,0),(22,0))
        for i in range(1,4): touch('touchMove',(-22-i*6,0),(22+i*6,0))
        touch('touchEnd')
    else:
        page.mouse.wheel(0,-510)
    page.wait_for_function('(a)=>document.querySelector("#view").dataset.camera!==a',arg=after)
    drag,zoom=sdiff(before,after),sdiff(after,ds(page)['camera'])
    assert min(drag,zoom)>1,(drag,zoom)
    return dict(dragCameraDelta=drag,zoomCameraDelta=zoom)

def download(page, variant, sample):
    p = HERE/'input'/sample['file']
    original = p.read_bytes()
    assert hashlib.sha256(original).hexdigest() == sample['sha']
    source = model(original.decode('utf-8-sig'),sample.get('root'),p.name)
    with page.expect_download() as dl:
        page.locator('#download').click()
    target=dl.value
    assert target.suggested_filename==f"QuadCuber-{variant['id']}-{sample['id']}.mpd"
    found = target.path().read_bytes()
    assert found == source['mpd'].encode()
    assert found.startswith(f"0 FILE {source['root']}\n".encode())
    root_block = found.split(b'\n0 FILE ',1)[0]
    assert len(re.findall(rb'^4 40 ',root_block,re.M)) == sample.get('auditTriangles',0)//2
    assert (b'!LICENSE' in found) or (b'!LDRAW_ORG' in found)
    return dict(filename=target.suggested_filename,sha256=hashlib.sha256(found).hexdigest(),blocks=source['files'])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('file',type=Path)
    ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args()
    manifest=json.loads((HERE/'manifest.json').read_text())
    variants={v['id']:v for family in manifest['families'] for v in family['variants']}
    results=[]
    cmd=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium')
    with sync_playwright() as pw:
        for mobile in (False,True):
            br=pw.chromium.launch(executable_path=cmd,headless=True,args=['--no-sandbox','--single-process','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
            size={'width':390,'height':844} if mobile else {'width':1110,'height':900}
            cx=br.new_context(viewport=size,screen=size,has_touch=mobile,is_mobile=mobile,device_scale_factor=1.5 if mobile else 1,offline=True,accept_downloads=True)
            q=cx.new_page()
            requests=[];errors=[];track(q,requests,errors)
            q.goto(a.file.resolve().as_uri(),wait_until='domcontentloaded')
            r8=wait(q,'r8','s0')
            frames=[]; gesture=None
            for family,button,vid in SURFACES:
                if ds(q)['family']!=family:q.get_by_role('button',name=button,exact=True).click()
                v=variants[vid]
                q.locator('#version').select_option(label=v['label'])
                for i,f in enumerate(v['samples']):
                    if i>0:
                        if mobile:q.locator('#sample').select_option(label=f['label'])
                        else:q.locator('#next').click()
                    info=wait(q,vid,f['id'])
                    assert info['family']==family
                    assert int(info['auditTriangles'])==f.get('auditTriangles',0)
                    assert str(f['leaves']) in q.locator('#model-stats').inner_text()
                    badge=q.locator('#status-badge')
                    text=badge.inner_text()
                    assert 'HOLD' in text
                    assert ('拒绝' in text)==f.get('rejected',False)
                    assert ('全转已拒' in text)==v.get('rotationRejected',False)
                    assert ('reject' in (badge.get_attribute('class') or '').split())==bool(f.get('rejected') or v.get('rotationRejected'))
                    if vid=='palm472':
                        note=q.locator('#version-note').inner_text()
                        assert all(x in note for x in ('−25°','−60°','不装方、不接动力'))
                    if f.get('auditTriangles'):
                        assert '不计入零件' in q.locator('#model-stats').inner_text()
                    if vid=='out8' and i==1: gesture=gestures(q,cx,mobile)
                    native = download(q,v,f) if not mobile or f.get('rejected') else None
                    assert q.evaluate('document.documentElement.scrollWidth===window.innerWidth')
                    frames.append(dict(variant=vid, sample=f['id'], root=info['root'], triangles=int(info['drawnTriangles']), vertices=int(info['vertices']), auditedSurfaceTriangles=int(info['auditTriangles']), badge=text, download=native))
                    print(('mobile' if mobile else 'desktop'),vid,f['id'],info['drawnTriangles'],flush=True)
                assert q.locator('#next').is_disabled()
                if vid=='out8':
                    q.locator('#prev').click()
                    wait(q,vid,'rearward-rejected')
            assert len({f['root'] for f in frames if f['variant']=='out8'})==4
            assert not requests and not errors,(requests,errors)
            results.append(dict(surface='mobile viewport Chromium with injected touch' if mobile else 'desktop Chromium with mouse',version=br.version,viewport=size,legacyDefaultTriangles=int(r8['drawnTriangles']),gestures=gesture,widthFits=True,requests=requests,errors=errors,frames=frames))
            br.close()
    a.output.write_text(json.dumps(dict(htmlSha256=hashlib.sha256(a.file.read_bytes()).hexdigest(),surfaces=results),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
