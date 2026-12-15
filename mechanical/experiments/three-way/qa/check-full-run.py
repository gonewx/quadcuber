"""Independent solver+mechanism browser acceptance; no mocked solver or adapter."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from facelets_oracle import SOLVED, apply, illegal, scramble
import json
import os
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
ENTRY=Path(os.environ.get("QC_ENTRY",ROOT/"index.html")).resolve()
CHROME=os.getenv("CHROMIUM","/usr/bin/chromium")
CAPTURE=Path(os.environ["QC_CAPTURE_DIR"]) if os.getenv("QC_CAPTURE_DIR") else None
if CAPTURE:
    CAPTURE.mkdir(parents=True, exist_ok=True)
report={"entry":ENTRY.name,"runs":[],"invalid":[]}
errors=[]; network=[]; failures=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME,args=["--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":1320,"height":970},device_scale_factor=1)
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("request",lambda r:network.append(r.url) if r.url.startswith(("http:","https:")) else None)
    page.on("requestfailed",lambda r:failures.append(r.url))
    page.context.set_offline(True)
    page.goto(ENTRY.as_uri())
    panel=page.locator("#run-panel")
    click=lambda id:page.evaluate("(id)=>document.getElementById(id).click()",id)
    fill=lambda value:page.evaluate("(v)=>{const a=document.getElementById('run-input');a.value=v;a.dispatchEvent(new Event('input',{bubbles:true}));}",value)
    expect(page.locator("#stage canvas")).to_be_visible()
    function_js="""(panel) => {
      const steps=[];
      const btn=document.querySelector('#run-step');
      const stage=document.querySelector('#stage');
      const geometry=()=>stage.dataset.jointPose+'|'+stage.dataset.cubePose;
      let before=geometry(),changed=false;
      for(let i=0;!btn.disabled&&i<2000;i++){
        const index=panel.dataset.completed,f=panel.dataset.state;
        btn.click();
        if(geometry()!==before)changed=true;
        const log=[...document.querySelectorAll('#run-log li')];
        steps.push({before:f,after:panel.dataset.state,previous:+index,next:+panel.dataset.completed,
          event:log.at(-1)?.dataset.type,seq:log.at(-1)?.dataset.seq});
      }
      return {steps,changed,state:panel.dataset.state,initial:panel.dataset.initial,status:panel.dataset.status,
        completed:+panel.dataset.completed,total:+panel.dataset.total,
        events:[...document.querySelectorAll('#run-log li')].map(e=>({type:e.dataset.type,seq:e.dataset.seq,state:e.dataset.state,text:e.textContent})),result:document.querySelector('#run-result').textContent};
    }"""
    fixed=apply(SOLVED,"R U2 F D' L2 B R2")
    random_state=apply(SOLVED,scramble(20261215))
    for invalid in illegal():
        fill(invalid)
        click("run-solve")
        expect(panel).to_have_attribute("data-status","invalid")
        expect(page.locator("#run-step")).to_be_disabled()
        assert not page.locator("#run-log li").count()
        report["invalid"].append(page.locator("#run-result").inner_text())
    click("run-random")
    ui_random=page.locator("#run-input").input_value()
    assert len(ui_random)==54 and ui_random!=SOLVED
    report["uiRandomState"]=ui_random
    ids=["four-arm","in-hand","turntable"]
    for id in ids:
        tab=page.locator("#schemes button[data-scheme='"+id+"']")
        page.evaluate("(id)=>[...document.querySelectorAll('#schemes button')].find(b=>b.dataset.scheme===id).click()",id);expect(tab).to_have_attribute("aria-pressed","true")
        if id=="four-arm":
            stage=page.locator("#stage")
            click("compare-pair")
            expect(stage).to_have_attribute("data-compare-version","pair")
            expect(page.locator("#compare-legend")).to_be_visible()
            camera=stage.get_attribute("data-camera")
            page.locator("#timeline").evaluate("(el)=>{el.value='1733';el.dispatchEvent(new Event('input'));}")
            compare_time=stage.get_attribute("data-compare-time")
            assert compare_time=="1733"
            report["comparison"]={"ms":compare_time,"sharedCamera":camera,
                "old":page.locator("#compare-caption-old").inner_text(),"new":page.locator("#compare-caption-new").inner_text()}
            assert report["comparison"]["old"].split("｜",1)[1] != report["comparison"]["new"].split("｜",1)[1]
            if CAPTURE:
                clip=stage.bounding_box()
                page.screenshot(path=str(CAPTURE/"four-arm-before-after.png"),clip=clip)
            click("compare-old")
            expect(stage).to_have_attribute("data-compare-version","old")
            expect(stage).to_have_attribute("data-camera",camera)
            expect(stage).to_have_attribute("data-compare-time",compare_time)
            click("compare-exit")
        for label,initial in [("fixed",fixed),("random",random_state),("browser-random",ui_random)]:
            fill(initial)
            click("run-solve")
            page.wait_for_function("['ready','failed','invalid','solved'].includes(document.querySelector('#run-panel').dataset.status)",timeout=35000)
            assert panel.get_attribute("data-status")=="ready",(id,label,page.locator('#run-result').inner_text())
            plan=page.locator("#run-plan").inner_text().split("：",1)[1].split()
            assert apply(initial,plan)==SOLVED,(id,label,plan)
            if label=="fixed":
                page.locator("#run-play").dispatch_event("click")
                expect(page.locator("#run-play")).to_have_text("暂停")
                page.locator("#run-play").dispatch_event("click")
                expect(page.locator("#run-play")).to_have_text("执行")
            out=panel.evaluate(function_js)
            assert len(out["steps"])<2000 and out["initial"]==initial,(id,label,out["status"])
            assert out["changed"],(id,label,"no visible pose change")
            assert out["status"] in ("failed","solved"),(id,label,out["status"])
            expected=initial
            phase=defaultdict(set)
            for e in out["events"]:
                if e["seq"] not in (None,""): phase[int(e["seq"])].add(e["type"])
            for step in out["steps"]:
                assert step["before"]==expected,(id,label,step)
                if step["next"]==step["previous"]+1:
                    ix=step["previous"]
                    assert step["event"]=="layer_turn_complete" and int(step["seq"])==ix
                    assert {"support_confirmed","pose_confirmed","layer_turn_complete"}<=phase[ix]
                    expected=apply(expected,[plan[ix]])
                else:
                    assert step["next"]==step["previous"],(id,label,step)
                assert step["after"]==expected,(id,label,step)
            assert out["state"]==expected
            if id=="in-hand":
                assert out["status"]=="failed" and out["completed"]==0 and out["state"]==initial,out
                assert "安全停止" in out["result"] and any(e["type"]=="blocked" for e in out["events"])
            else:
                assert out["status"]=="solved" and out["completed"]==len(plan) and out["state"]==SOLVED, (id,label,out["result"],out["completed"],out["total"])
            summary={k:v for k,v in out.items() if k not in ("steps","changed")}
            summary.update({"scheme":id,"case":label,"plan":plan,"mechanicalSteps":len(out["steps"])})
            report["runs"].append(summary)
            if CAPTURE and label in ("fixed","random"):
                page.locator("#run-result").scroll_into_view_if_needed()
                page.screenshot(path=str(CAPTURE/(id+"-"+label+".png")),full_page=True)
    browser.close()
assert not(errors or network or failures),{"JS":errors,"http":network,"failed":failures}
report.update({"networkRequests":len(network),"browserErrors":len(errors),"failedResources":len(failures)})
if CAPTURE:
    (CAPTURE/"full-run.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({**report,"runs":[{k:v for k,v in case.items() if k!="events"} for case in report["runs"]]},ensure_ascii=False))
