"""Independent offline-visual QA: no mesh truncation, proper transforms, control behavior."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
from pathlib import Path

import numpy as np


def static(path):
    html=path.read_text()
    assert path.stat().st_size<(15*1024*1024)
    assert not re.search(r"<script[^>]+\bsrc=",html,re.I)
    data=json.loads(re.search(r'<script type="application/json" id="model-data">([\s\S]*?)</script>',html)[1])
    assert data["status"]=="HOLD"
    assert data["old"]["arm"]==data["new"]["arm"]=="L"
    assert data["new"]["sourceSHA256"]==hashlib.sha256(Path(__file__).with_name("head_model.py").read_bytes()).hexdigest()
    assert len(data["old"]["states"])==len(data["new"]["states"])==3
    buffers={}
    for key, encoded in data["meshes"].items():
        raw=base64.b64decode(encoded,validate=True)
        assert hashlib.sha256(raw).hexdigest()==key
        points=np.frombuffer(raw,dtype="<f4").reshape(-1,3)
        assert len(points)%3==0 and np.isfinite(points).all()
        buffers[key]=points
    inspected=0
    stats={}
    for version,count in [("old",73),("new",57)]:
        for state in data[version]["states"]:
            parts=state["parts"]
            assert len(parts)==count==len({p["id"] for p in parts})
            stats[version+"."+state["id"]]=sum(p["triangles"] for p in parts)
            for p in parts:
                xyz=buffers[p["mesh"]]
                assert len(xyz)==p["triangles"]*3
                m=np.asarray(p["rotation"],dtype=float)
                o=np.asarray(p["origin"],dtype=float)
                assert np.allclose(m.T@m,np.eye(3),rtol=0,atol=1e-6)
                assert np.isclose(np.linalg.det(m),1,rtol=0,atol=1e-6)
                pose=xyz@m.T+o
                lo,hi=np.asarray(p["box"],dtype=float)
                assert np.allclose(lo,pose.min(axis=0),rtol=0,atol=4e-5),(version,state["id"],p["id"],lo,pose.min(axis=0))
                assert np.allclose(hi,pose.max(axis=0),rtol=0,atol=4e-5),(version,state["id"],p["id"],hi,pose.max(axis=0))
                inspected+=1
    assert stats["old.hold"]==97343
    assert stats["new.hold"]>0
    faults=data["faults"]
    assert faults["hardwarePermission"] is False
    assert {f["id"] for f in faults["rows"]}>={"single_hold_loss","wrong_layer","unknown_clearance"}
    assert all(f["failed"] and f["completed"]==0 and f["stickerInvariant"] and not f["autoMove"] and not f["autoRelease"] for f in faults["rows"])
    print(json.dumps({"assetBytes":path.stat().st_size,"meshBuffers":len(buffers),
          "poseTransformsChecked":inspected,"trianglesPerPose":stats,"physical":"HOLD"},ensure_ascii=False))


def browser(path):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),args=["--enable-unsafe-swiftshader"])
        page=browser.new_page(viewport={"width":1320,"height":900},offline=True)
        events=[];req=[]
        page.on("pageerror",lambda e:events.append(str(e)))
        page.on("request",lambda r:req.append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto(path.as_uri())
        el=lambda id:page.locator("#"+id)
        stage=el("stage")
        expect(stage).to_have_attribute("data-old-count","73",timeout=20000)
        expect(stage).to_have_attribute("data-new-count","57")
        expect(el("new-empty")).to_be_hidden()
        expect(el("failure")).to_be_hidden()
        expect(el("hold")).to_contain_text("HOLD")
        page.wait_for_function("document.getElementById('stage').dataset.camera")
        camera=stage.get_attribute("data-camera")
        frame=stage.bounding_box()
        x,y=frame["x"]+frame["width"]*.3,frame["y"]+frame["height"]*.39
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+70,y+36,steps=5);page.mouse.up()
        page.wait_for_function("(before)=>document.getElementById('stage').dataset.camera!==before",arg=camera)
        page.evaluate("document.getElementById('reset-view').click()")
        expect(stage).to_have_attribute("data-camera",camera)
        el("pose").select_option("open")
        expect(el("old-meta")).to_contain_text("打开")
        expect(el("new-meta")).to_contain_text("打开")
        el("pose").select_option("mid")
        expect(stage).to_have_attribute("data-pose","mid")
        el("part").select_option("new:L-upper-finger")
        expect(el("part-dims")).to_contain_text("head_model.py SHA-256")
        for button, angle in (("forward-step","5"),("reverse-step","0"),("reverse-step","-5")):
            page.evaluate("(id)=>document.getElementById(id).click()",button)
            expect(stage).to_have_attribute("data-angle",angle)
        for id in ("fault-loss","fault-layer","fault-uncertain"):
            page.evaluate("(id)=>document.getElementById(id).click()",id)
            expect(el("fault-result")).to_have_attribute("data-committed","0")
            expect(el("fault-result")).to_contain_text("贴纸不改")
            expect(stage).to_have_attribute("data-angle","-5")
        page.evaluate("document.getElementById('reset-pose').click()")
        expect(stage).to_have_attribute("data-pose","hold")
        expect(stage).to_have_attribute("data-angle","0")
        if os.getenv("QC_CAPTURE"):
            page.screenshot(path=os.environ["QC_CAPTURE"],full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        expect(el("panes")).to_have_attribute("data-vertical","true")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert not events and not req,(events,req)
        browser.close()
    print("Offline Chromium passed: two real meshes, shared orbit, three supplied states, signed steps, preserved state on safety fixtures, mobile and zero remote requests.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("artifact",type=Path)
    p.add_argument("--browser",action="store_true")
    a=p.parse_args()
    static(a.artifact.resolve())
    if a.browser: browser(a.artifact.resolve())

