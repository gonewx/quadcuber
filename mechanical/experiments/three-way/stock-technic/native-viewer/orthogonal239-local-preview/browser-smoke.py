"""Require sandboxed Chromium; an unavailable browser never counts as pass."""
import argparse, hashlib, json, re, subprocess
from pathlib import Path

EXPECTED = "955133ffc6c791005c713656ab21a3963864aac8cc1183dec85ebc8cda01c4fd"

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path)
    cli.add_argument("--chromium", type=Path, required=True)
    a = cli.parse_args()
    raw = a.html.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        cli.exit(3,"HOLD: wrong HTML fingerprint\n")
    m = re.search(rb'<script id="payload"[^>]*>(.*?)</script>',raw,re.S)
    payload = json.loads(m[1])
    assert len(payload["roots"]) == 240 and len(payload["stages"]) == 73
    try:
        ver = subprocess.run([str(a.chromium.resolve()),"--version"],text=True,capture_output=True,check=True,timeout=8).stdout.strip()
    except (OSError,subprocess.SubprocessError):
        cli.exit(3,"HOLD: working local Chromium binary unavailable; browser not run\n")
    if not re.search(r"(?:Chromium|Chrome)\s+\d",ver):
        cli.exit(3,"HOLD: unrecognized browser version\n")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        cli.exit(3,"HOLD: local Playwright unavailable; browser not run\n")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(a.chromium.resolve()), headless=True, chromium_sandbox=True,
                                   args=["--disable-background-networking"])
        try:
            context = browser.new_context(offline=True,service_workers="block",accept_downloads=False,viewport={"width":1280,"height":900})
            page = context.new_page()
            net,errors = [],[]
            page.on("request",lambda req: net.append(req.url) if req.url.startswith(("https:","http:")) else None)
            page.on("pageerror",lambda err: errors.append(str(err)))
            page.goto(a.html.resolve().as_uri())
            view = page.locator("#view")
            ready = "i=>{const d=document.getElementById('view').dataset;return d.ready==='true'&&Number(d.drawnTriangles)>100&&Number(d.step)===i}"
            def state(i):
                page.wait_for_function(ready,arg=i,timeout=15000)
                d = view.evaluate("node=>({...node.dataset})")
                assert d["poseSourceSha256"] == payload["stages"][i]["nativeSignedMoveSHA256"]
                return d
            d0 = state(0)
            assert page.locator("#orth-prev").is_disabled()
            canvas=page.locator("#view canvas")
            canvas.scroll_into_view_if_needed()
            assert canvas.evaluate("c=>{const gl=c.getContext('webgl2');return !!gl&&!gl.isContextLost()&&gl.drawingBufferWidth>1}")
            def pixels():
                return hashlib.sha256(canvas.screenshot()).hexdigest()
            def camera_changed(before):
                page.wait_for_function("v=>document.getElementById('view').dataset.camera!==v",arg=before["camera"])
                return state(0)
            base=pixels()
            box=canvas.bounding_box()
            assert box is not None
            l=max(0,box["x"])
            r=min(1280,box["x"]+box["width"])
            t=max(0,box["y"])
            b=min(900,box["y"]+box["height"])
            assert min(r-l,b-t)>140
            x,y=(l+r)/2,(t+b)/2
            assert page.evaluate("([x,y])=>document.elementFromPoint(x,y)===document.querySelector('#view canvas')",[x,y])
            page.mouse.move(x,y)
            page.mouse.down()
            page.mouse.move(x+62,y-42,steps=5)
            page.mouse.up()
            rotated=camera_changed(d0)
            rpx=pixels()
            assert rpx!=base
            page.mouse.wheel(0,-340)
            zoom=camera_changed(rotated)
            assert pixels()!=rpx
            for i in range(1,73):
                page.locator("#orth-next").click()
                s=state(i)
                # Click scroll may alter viewport layout, but the camera must not orbit.
                assert s["camera"]==zoom["camera"]
            assert page.locator("#orth-next").is_disabled()
            for i in range(71,-1,-1):
                page.locator("#orth-prev").click()
                state(i)
            assert page.locator("#orth-prev").is_disabled()
            assert not errors and not net,(errors,net)
            print(json.dumps({"status":"PASS_LOCAL_BROWSER","browser":ver,"roots":240,"stepsInEachDirection":72,"webgl2":True,"networkRequests":0}))
        finally:
            browser.close()

if __name__=="__main__":
    main()
