"""Test the user's standalone tolerance visual in Chromium, with requests blocked."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parent
CHROME=os.getenv("CHROMIUM","/usr/bin/chromium")
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME)
    page=browser.new_page(offline=True,viewport={"width":1280,"height":910})
    errors=[];requests=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.on("request",lambda request:requests.append(request.url) if request.url.startswith(("http://","https://")) else None)
    page.goto((ROOT/"view.html").as_uri())
    el=lambda id:page.locator("#"+id)
    expect(el("release")).to_contain_text("HOLD")
    expect(el("hard-result")).to_contain_text("1.333")
    expect(el("rubber-result")).to_contain_text("6.333")
    for kind,side in (("plus","正侧"),("minus","负侧"),("coherent","正侧")):
        page.locator("button[data-offset='"+kind+"']").click()
        expect(el("hard-result")).to_contain_text(side)
        expect(el("hard-result")).to_have_attribute("data-state","risk")
        expect(el("rubber-result")).to_have_attribute("data-state","nominal-only")
    el("support").fill("")
    expect(el("hard-result")).to_have_attribute("data-state","unknown")
    expect(el("shift-summary")).to_contain_text("空值不按 0")
    page.locator('button[data-offset="zero"]').click()
    for angle,inside in ((0,"false"),(45,"true"),(90,"false"),(-45,"true")):
        el("turn-angle").evaluate("(el,a)=>{el.value=a;el.dispatchEvent(new Event('input'))}",angle)
        expect(el("angle-result")).to_have_attribute("data-inside",inside)
    el("mesh-case").select_option("mix_dz0.8_roll1")
    expect(el("mesh-body")).to_contain_text("L-138 32449.dat")
    expect(el("mesh-body")).to_contain_text("-0.058")
    expect(el("mesh-body")).to_contain_text("79.188")
    expect(el("measured-data")).to_contain_text("没有可核的 MEASURED")
    if os.getenv("QC_CAPTURE"):
        page.locator('button[data-offset="coherent"]').click()
        el("turn-angle").evaluate("(el)=>{el.value=45;el.dispatchEvent(new Event('input'))}")
        page.screenshot(path=os.environ["QC_CAPTURE"],full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
    assert not errors and not requests,(errors,requests)
    browser.close()
print("Offline visual checks: signed overflow, invalid input, swept angles, real witness and physical HOLD; no remote requests or JS errors.")
