"""Chromium file:// smoke and user-facing model controls. No web server."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json
import os
root = Path(__file__).resolve().parents[1]
entry = Path(os.getenv('QC_ENTRY', root/'index.html')).resolve()
errors=[]; external=[]; failures=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),args=["--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":1360,"height":900})
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.on("request",lambda r:external.append(r.url) if r.url.startswith(("http:","https:")) else None)
    page.on("requestfailed",lambda r:failures.append(r.url))
    page.context.set_offline(True)
    page.goto(entry.as_uri())
    page.locator("#schemes button").last.wait_for()
    assert page.locator("#schemes button").count()==3
    assert page.locator("#stage canvas").count()==1
    assert not page.locator("#stage-error").is_visible()
    summary=[]
    for i in range(3):
        tab=page.locator("#schemes button").nth(i);tab.click()
        expect(tab).to_have_attribute("aria-pressed","true")
        surface=page.locator("#stage canvas")
        box=surface.bounding_box()
        x,y=box["x"]+box["width"]*.5,box["y"]+box["height"]*.5
        options=page.locator("#action option").count()
        assert options>0
        camera=page.locator("#stage").get_attribute("data-camera")
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+56,y+31,steps=5);page.mouse.up()
        assert camera != page.locator("#stage").get_attribute("data-camera")
        dragged=page.locator("#stage").get_attribute("data-camera")
        page.mouse.wheel(0,-220);page.locator("#zoom-in").click()
        assert dragged != page.locator("#stage").get_attribute("data-camera")
        page.locator("#reset-view").click()
        assert camera == page.locator("#stage").get_attribute("data-camera")
        for j in range(options):
            page.select_option("#action",index=j)
            timeline=page.locator("#timeline")
            assert int(timeline.get_attribute("max"))>0
            start=timeline.input_value()
            page.locator("#next").click()
            assert timeline.input_value()!=start
            page.locator("#previous").click()
            assert timeline.input_value()==start
            play=page.locator("#play")
            play.dispatch_event("click")
            expect(play).to_have_text("暂停")
            play.dispatch_event("click")
            expect(play).to_have_text("播放")
            assert not page.locator("#stage-error").is_visible()
        summary.append({"scene":tab.inner_text(),"actions":options,"meshStatus":page.locator("#assets").inner_text()})
    page.set_viewport_size({"width":390,"height":844})
    assert page.locator("#stage canvas").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
    if os.getenv("QC_SCREENSHOT"): page.screenshot(path=os.environ["QC_SCREENSHOT"])
    browser.close()
assert not(errors or external or failures),(errors,external,failures)
print(json.dumps({"scenes":summary,"externalRequests":len(external),"failedRequests":len(failures),"errors":len(errors)},ensure_ascii=False))
