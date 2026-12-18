#!/usr/bin/env python3
"""Same Linux user's standard Chromium: original three pages plus two independent diagnostics."""
import argparse
from hashlib import sha256
from importlib.util import find_spec, module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PRIOR = "fe0c79616bb2f9d2e36c43ea6213655b08033ca8ce3158df4b668738d4477161"
EXTRA = {
    "ring6": ("11478-four-wing-empty-HOLD.html", "19128d07afd05345c931c0843c990bac2c0444b77ffea9f2dfbc62fbe6d680b5"),
    "foot3": ("11478-common-foot-diagnostic-HOLD.html", "dcd56606c42ed5b2f263936a19175236f2d165786a91268f753f567f1f248497"),
}
RUNTIME = {
    "ring6": dict(
        selector="state", payloadField="frames",
        keys=tuple("new-ring-empty-v-stage-"+k+".ldr" for k in (
            "zero-all-closed","r-lower-only","r-upper-only","r-both-halves","both-r-and-l","both-r-and-l-mid")),
        denied=("带方夹持／接管","旋转任一转子／转层","整机运行／复原"),
        visual=(0,4,5),
    ),
    "foot3": dict(selector="foot-state",payloadField="states",
        keys=("raised-open-empty.ldr","raised-open-static-56.ldr","lowered-open-empty.ldr"),
        denied=("接重／释放承托","带方升降／转动","启动驱动／整机复原"), visual=(0,1,2)),
}
ORDER = ("jaw","turntable","palm","ring6","foot3")
IDENTITY = ("pose","poseSHA256")


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def shared(path):
    need(path.is_file() and not path.is_symlink() and sha256(path.read_bytes()).hexdigest()==PRIOR,
         "MISSING_OR_CHANGED_SHARED_SMOKE")
    sp=spec_from_file_location("exact_three_chromium_smoke",path)
    m=module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def extra_input(root, case):
    name, expected=EXTRA[case]
    path=root/name
    need(path.is_file() and not path.is_symlink() and sha256(path.read_bytes()).hexdigest()==expected,
         "ARTIFACT_PIN_MISMATCH "+case)
    return path


def expected_frames(case,data):
    spec=RUNTIME[case]
    frames=data[spec["payloadField"]]
    need(tuple(f["key"] for f in frames)==spec["keys"] and all(
        re.fullmatch("[0-9a-f]{64}",f["poseSHA256"]) for f in frames),"DIAGNOSTIC_SOURCE_ORDER_OR_SIGNATURE")
    return frames


def browser_pass(report):
    rows=report["cases"]
    return report["browserStarted"] is True and tuple(r["id"] for r in rows)==ORDER and all(
        row["webgl"] is True and row["checksComplete"] is True for row in rows)


def deny_cross_revision(h,page,selector,bad):
    option=h.locate(page,selector)
    value=option.input_value()
    before=h.state(page,"view",IDENTITY)
    pix=h.shot(page,"view")
    # Intentional malformed select value; only this rejection input is synthetic.
    option.evaluate("""(n,key)=>{
        const item=new Option('other experiment',key);
        n.add(item);n.value=key;
        n.dispatchEvent(new Event('change',{bubbles:true}));
        item.remove();
    }""",arg=bad)
    need(option.input_value()==value,"WRONG_VERSION_KEY_ALTERED_SELECTION")
    h.same_scene(page,"view",IDENTITY,before,pix)
    return bad


def diagnostics(h,browser,name,path):
    ctx=browser.new_context(viewport={"width":1440,"height":1000},device_scale_factor=1,
        offline=True,service_workers="block",accept_downloads=False)
    network,errors=[],[]
    try:
        def blocked(route):
            network.append("external request");route.abort()
        ctx.route(h.NETWORK,blocked)
        page=ctx.new_page()
        page.on("request",lambda r: network.append("external request") if h.NETWORK.match(r.url) else None)
        page.on("websocket",lambda _:network.append("websocket"))
        page.on("pageerror",lambda e:errors.append(type(e).__name__))
        page.set_default_timeout(15000)
        uri=path.as_uri()
        need(uri.startswith("file:///"),"EXPECTED_AUTHORIZED_NATIVE_LOCAL_FILE")
        page.goto(uri,wait_until="load",timeout=35000)
        need(page.url==uri and not page.evaluate("navigator.onLine"),"NOT_PINNED_OFFLINE_LOCAL_PAGE")
        need("HOLD" in h.locate(page,"status-badge").inner_text(),"MISSING_HOLD")
        payload=json.loads(h.locate(page,"payload").text_content())
        frames=expected_frames(name,payload)
        w=h.webgl(page,"view")
        gesture=h.move_camera(page,"view",IDENTITY)
        reference_camera=h.state(page,"view",IDENTITY)[1]
        presets=[]
        pixels={}
        for i,frame in enumerate(frames):
            if i:
                if name=="ring6":
                    h.locate(page,"next").click()
                else:
                    h.locate(page,RUNTIME[name]["selector"]).select_option(frame["key"])
            keys=dict(pose=frame["key"],poseSHA256=frame["poseSHA256"])
            h.wait_fields(page,"view",keys)
            need(h.state(page,"view",IDENTITY)[1]==reference_camera,"POSE_SWITCH_MOVED_CAMERA")
            presets.append(keys)
            if i in RUNTIME[name]["visual"]:
                pixels[str(i)]=h.shot(page,"view")
        need(len(set(pixels.values()))==len(pixels),"DIAGNOSTIC_PIXELS_DID_NOT_CHANGE")
        other=RUNTIME["foot3" if name=="ring6" else "ring6"]["keys"][0]
        neg=deny_cross_revision(h,page,RUNTIME[name]["selector"],other)
        old_key=deny_cross_revision(h,page,RUNTIME[name]["selector"],"transfer-cube")
        if name=="ring6":
            state=h.state(page,"view",IDENTITY)
            h.press_disabled(page,h.locate(page,"next"))
            h.same_scene(page,"view",IDENTITY,state,pixels["5"])
            h.locate(page,"prev").click()
            h.wait_fields(page,"view",presets[-2])
        forbidden=h.no_prohibited_actions(page,[("view",IDENTITY)],list(RUNTIME[name]["denied"]))
        need(page.url==uri and "HOLD" in h.locate(page,"status-badge").inner_text(),"HOLD_REPLACED_OR_NAVIGATED")
        need(not network and not errors,"NETWORK_ATTEMPTS=%d PAGE_ERRORS=%d"%(len(network),len(errors)))
        return dict(id=name,artifactSHA256=EXTRA[name][1],webgl=True,checksComplete=True,
            webglContext=w,gesture=gesture,actualPoseKeys=presets,pixelSHA256ByOriginalIndex=pixels,
            crossRevisionRejected=neg,unboundOperationRejected=old_key,prohibited=forbidden,
            networkAttempts=0,pageErrors=0)
    finally:
        ctx.close()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--previews",type=Path,required=True)
    cli.add_argument("--chromium",type=Path,default=Path("/usr/bin/chromium"))
    cli.add_argument("--preflight",action="store_true",help="inputs and dependencies only; never a pass")
    a=cli.parse_args()
    report=dict(status="NOT_TESTED",browserStarted=False,sameLocalProcess=False,
                realBrowserChecksPassed=False,physicalAcceptance=False,wholeRobotSolve=False,cases=[])
    code=3
    try:
        h=shared(HERE/"chromium-smoke.py")
        specs={**h.CASES,**EXTRA}
        need(tuple(specs)==ORDER,"WRONG_CASE_INVENTORY")
        for k in ORDER:
            extra_input(a.previews,k) if k in EXTRA else h.verify(a.previews,k)
        report["verifiedInputSHA256"]={k:specs[k][1] for k in ORDER}
        need(sys.platform.startswith("linux"),"UNSUPPORTED_HOST")
        report["browserVersion"]=h.chromium_version(a.chromium)
        need(find_spec("playwright"),"PREINSTALLED_PLAYWRIGHT_UNAVAILABLE")
    except Exception as e:
        report.update(status="BLOCKED_NOT_A_PASS",reason=str(e)[:300])
    else:
        if a.preflight:
            report["status"]="PREREQUISITES_PRESENT_NOT_TESTED";code=4
        else:
            try:
                with tempfile.TemporaryDirectory(prefix="qc-five-local-") as real:
                    local=Path(real)
                    for k in ORDER:
                        src=extra_input(a.previews,k) if k in EXTRA else h.verify(a.previews,k)
                        shutil.copyfile(src,local/src.name)
                    paths={k:extra_input(local,k) if k in EXTRA else h.verify(local,k) for k in ORDER}
                    from playwright.sync_api import sync_playwright
                    with sync_playwright() as runtime:
                        browser=runtime.chromium.launch(executable_path=str(a.chromium),headless=True,
                            chromium_sandbox=True,args=["--disable-background-networking"])
                        report.update(browserStarted=True,sameLocalProcess=True)
                        try:
                            for k,path in paths.items():
                                report["activeCase"]=k
                                result=diagnostics(h,browser,k,path) if k in EXTRA else h.run_case(browser,k,path)
                                report["cases"].append(result)
                            report.pop("activeCase")
                        finally:
                            browser.close()
                need(browser_pass(report),"INCOMPLETE_REAL_BROWSER_CASES")
                report.update(status="PASS_FIVE_EXACT_LOCAL_CHROMIUM_ONLY",realBrowserChecksPassed=True)
                code=0
            except Exception as e:
                reason=re.sub(r"file://[^\s]+|/(?:tmp|home|workspace)/[^\s]+","<local-path>",str(e))
                report.update(status="FAILED_NOT_A_PASS",error=type(e).__name__,reason=reason[:400])
                code=1
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return code


if __name__=="__main__":
    raise SystemExit(main())
