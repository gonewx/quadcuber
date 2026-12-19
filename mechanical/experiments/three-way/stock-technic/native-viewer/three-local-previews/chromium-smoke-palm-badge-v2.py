#!/usr/bin/env python3
"""Validate the separately pinned palm-badge-v2 local HOLD batch on authorized Linux Chromium."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

CASES = {
    "jaw": ("11478-LOCAL-HOLD.html", "d108724b13776911dff533146786162596be80afaa5b0563955d64fd3a3fe836"),
    "turntable": ("239-bound-HOLD.html", "d1e0c77aa7d50f614990915566ec54e4d21fd4845bd35055206d17ef2bc18026"),
    "palm": ("Palm-16-24-LOCAL-HOLD.html", "01f70a30562d62b1b1b51eddbeb4978babf7a1e314a466656c4c89e00c6ecc33"),
}
JAW_FIELDS = ("pose", "flag")
TABLE_FIELDS = ("step", "poseSourceSha256", "fixtureSourceSha256")
PALM_FIELDS = ("station", "poseSHA256")
REF_FIELDS = ("reference",)
BENCH_FIELDS = ("sourceKey", "state")
NETWORK = re.compile(r"^(https?|wss?)://", re.I)


class PreflightError(Exception):
    pass


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def verify(folder, name):
    basename, expected = CASES[name]
    path = folder / basename
    if path.is_symlink() or not path.is_file():
        raise PreflightError(f"INPUT_MISSING: {name} requires a regular file named {basename}")
    actual = sha256(path.read_bytes())
    if actual != expected:
        raise PreflightError(f"INPUT_MISMATCH: {name} received SHA-256 {actual}")
    return path


def freeze_inputs(source, target):
    paths = {}
    for name, (basename, _) in CASES.items():
        shutil.copyfile(verify(source, name), target / basename)
        paths[name] = verify(target, name)
    return paths


def chromium_version(path):
    if not path.is_absolute() or not path.is_file():
        raise PreflightError("CHROMIUM_UNAVAILABLE: specify an existing absolute executable path")
    try:
        proc = subprocess.run([str(path), "--version"], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PreflightError("CHROMIUM_UNAVAILABLE: unable to execute --version") from exc
    version = proc.stdout.strip()
    if proc.returncode or not re.fullmatch(r"(Chromium|Google Chrome) \d+(?:\.\d+){2,3}[^\r\n]*", version):
        raise PreflightError(f"CHROMIUM_UNAVAILABLE: --version exit={proc.returncode}; no working system Chromium/Chrome")
    return version


def browser_pass(report):
    rows = report["cases"]
    return (report["browserStarted"] and len(rows) == len(CASES) and
            {entry["id"] for entry in rows} == set(CASES) and
            all(row["webgl"] and row["checksComplete"] for row in rows))


def locate(page, ident):
    return page.locator(f"#{ident}")


def dataset(page, host):
    return locate(page, host).evaluate("(node)=>({...node.dataset})")


def wait_fields(page, host, fields):
    page.wait_for_function("""([id, pairs]) => {
      const d = document.getElementById(id)?.dataset;
      return d && Object.entries(pairs).every(([key,val])=>d[key]===val);
    }""", arg=[host, fields])


def bound_key(page, host, fields):
    d = dataset(page, host)
    need(all(k in d and d[k] for k in fields), f"{host}: incomplete runtime source identity")
    return {k: d[k] for k in fields}


def camera(d):
    raw = d["camera"]
    xyz = json.loads(raw) if raw.startswith("[") else list(map(float, raw.split(",")))
    need(len(xyz) == 3 and all(math.isfinite(x) for x in xyz), "nonfinite rendered camera")
    return xyz


def state(page, host, fields):
    d = dataset(page, host)
    return bound_key(page, host, fields), camera(d), d.get("triangles", d.get("drawnTriangles"))


def webgl(page, host):
    el = page.locator(f"#{host} canvas")
    el.wait_for(state="visible")
    page.wait_for_function("""id=>{
      const d = document.getElementById(id)?.dataset;
      return d?.camera && d.ready!=='false' && Number(d.triangles ?? d.drawnTriangles)>0;
    }""", arg=host, timeout=18000)
    info = el.evaluate("""canvas => {
      const gl = canvas.getContext('webgl2');
      return gl && !gl.isContextLost() && gl.canvas === canvas &&
        {version: gl.getParameter(gl.VERSION), width: gl.drawingBufferWidth, height: gl.drawingBufferHeight};
    }""")
    need(info and "WebGL 2" in info["version"] and min(info["width"], info["height"]) > 20,
         f"{host}: no live WebGL2 drawing buffer")
    d = dataset(page, host)
    need(d.get("ready") != "false" and int(d.get("triangles", d.get("drawnTriangles", "0"))) > 0,
         f"{host}: renderer did not report native triangles")
    return info


def shot(page, host):
    img = page.locator(f"#{host} canvas").screenshot(timeout=15000)
    need(img[:8] == b"\x89PNG\r\n\x1a\n" and min(struct.unpack(">II", img[16:24])) >= 60,
         "no usable browser canvas pixels")
    return sha256(img)


def move_camera(page, host, fields):
    canvas = page.locator(f"#{host} canvas")
    canvas.scroll_into_view_if_needed()
    h0 = shot(page, host)
    box = canvas.bounding_box()
    need(box, f"{host}: canvas never occupies the active viewport")
    view = page.viewport_size
    a, b = max(0, box["x"]), min(view["width"], box["x"] + box["width"])
    c, d = max(0, box["y"]), min(view["height"], box["y"] + box["height"])
    x, y, r = (a+b)/2, (c+d)/2, min(80, (b-a)/4, (d-c)/4)
    need(r >= 24 and canvas.evaluate("(el,[x,y])=>document.elementFromPoint(x,y)===el", [x, y]),
         f"{host}: no direct user hit target on canvas")
    k0, p0, n0 = state(page, host, fields)
    before = dataset(page, host)["camera"]
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x+r, y-r/2, steps=6)
    page.mouse.up()
    wait_for_camera_change(page, host, before)
    k1, p1, n1 = state(page, host, fields)
    h1 = shot(page, host)
    before = dataset(page, host)["camera"]
    need(canvas.evaluate("(el,[x,y])=>document.elementFromPoint(x,y)===el", [x, y]),
         f"{host}: no direct wheel target after drag")
    page.mouse.move(x, y)
    page.mouse.wheel(0, -480)
    wait_for_camera_change(page, host, before)
    k2, p2, n2 = state(page, host, fields)
    h2 = shot(page, host)
    need(k0 == k1 == k2 and n0 == n1 == n2, f"{host}: gestures changed the native scene/key")
    need(p0 != p1 and p1 != p2 and len({h0, h1, h2}) == 3,
         f"{host}: drag/wheel did not change both camera and browser pixels")
    return {"sourceKey": k0, "cameraPositions": [p0, p1, p2], "pixelSHA256": [h0, h1, h2]}


def wait_for_camera_change(page, host, previous):
    page.wait_for_function("""([id, previous])=>{
      const value=document.getElementById(id)?.dataset.camera;
      return value && value!==previous;
    }""", arg=[host, previous], timeout=8000)


def same_scene(page, host, fields, before, expected_hash=None):
    need(state(page, host, fields) == before, f"{host}: rejected/independent input changed this scene")
    if expected_hash is not None:
        need(shot(page, host) == expected_hash, f"{host}: disallowed input changed display pixels")


def press_disabled(page, option):
    need(option.is_disabled(), "visible prohibited action became enabled")
    option.scroll_into_view_if_needed()
    box = option.bounding_box()
    need(box, "prohibited control was replaced by a hidden placeholder")
    x, y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
    need(option.evaluate("(el,[x,y])=>el.contains(document.elementFromPoint(x,y))", [x, y]),
         "disabled control not under the real pointer")
    page.mouse.click(x, y)
    need(option.is_disabled(), "prohibited action escaped disabled state")


def no_prohibited_actions(page, panels, expected_names):
    field = locate(page, "unverified-actions")
    need(field.evaluate("node=>node.disabled===true"), "the prohibition fieldset is not disabled")
    buttons = field.get_by_role("button")
    names = buttons.all_text_contents()
    need(names == expected_names, "prohibited controls absent or mislabeled")
    before = [(host, fields, state(page, host, fields), shot(page, host)) for host, fields in panels]
    for button in buttons.all():
        press_disabled(page, button)
    for host, fields, snapshot, pix in before:
        same_scene(page, host, fields, snapshot, pix)
    return names


def reject_foreign_select(page, select, host, fields):
    before = state(page, host, fields)
    pixels = shot(page, host)
    element = locate(page, select)
    old = element.input_value()
    # Intentionally malformed synthetic input ONLY for this negative; not a native gesture claim.
    element.evaluate("""(node)=>{
      const option = new Option('wrong source', 'alien-revision');
      node.add(option); node.value = option.value;
      node.dispatchEvent(new Event('change',{bubbles:true}));
      option.remove();
    }""")
    need(element.input_value() == old, f"{select}: wrong key not rolled back")
    same_scene(page, host, fields, before, pixels)
    return "foreign source option rejected without changing displayed scene"


def verify_jaw(page, payload):
    # Known names plus immutable payload; red is a displayed reject, not a drive command.
    roots = [
        ("oem-11478-close.ldr", "HOLD"), ("oem-11478-open8.ldr", "HOLD"),
        ("oem-11478-open8-roll45-reject.ldr", "REJECT"),
        ("oem-11478-open8-axial10-park.ldr", "HOLD"), ("oem-11478-open12p5-park.ldr", "HOLD"),
    ]
    need([(frame["key"], frame["status"]) for frame in payload["frames"]] == roots,
         "unexpected 11478 source pose list")
    host = "jaw-view"
    start = shot(page, host)
    before_camera = camera(dataset(page, host))
    keys, images = [], {}
    for i, (key, flag) in enumerate(roots):
        locate(page, "jaw-pose").select_option(key)
        wait_fields(page, host, {"pose": key, "flag": flag})
        need(camera(dataset(page, host)) == before_camera, "jaw pose selection moved the camera")
        keys.append(bound_key(page, host, JAW_FIELDS))
        if i in (1, 2, 4):
            images[key] = shot(page, host)
    need(len({start, *images.values()}) == 4, "jaw pose selection did not produce distinct rendered pixels")
    malformed = reject_foreign_select(page, "jaw-pose", host, JAW_FIELDS)
    left = state(page, host, JAW_FIELDS)
    cube = shot(page, "ref-view")
    locate(page, "ref-kind").select_option("baseline")
    wait_fields(page, "ref-view", {"reference": "baseline"})
    old = shot(page, "ref-view")
    need(cube != old and "886" in locate(page, "ref-state").inner_text(), "reference switch did not draw separate old baseline")
    same_scene(page, host, JAW_FIELDS, left)
    return {"poses": keys, "posePixelSHA256": images, "wrongInput": malformed,
            "independentRightReference": [cube, old]}


def verify_strip(page, payload, palm):
    host, fields = ("tooth-view", PALM_FIELDS) if palm else ("view", TABLE_FIELDS)
    ids = ("tooth-next", "tooth-prev") if palm else ("orth-next", "orth-prev")
    index_key, sha_key = fields[:2]
    expected_root = {} if palm else {"fixtureSourceSha256": payload["sourceSHA256"]}
    count = 193 if palm else 73
    stages = payload["stages"]
    need(len(stages) == count, "wrong number of signed CAD source stations")
    middle = 96 if palm else 32
    start = state(page, host, fields)
    marks = {"0": shot(page, host)}
    authored = []
    press_disabled(page, locate(page, ids[1]))
    same_scene(page, host, fields, start)
    for index, stage in enumerate(stages):
        if index:
            locate(page, ids[0]).click()
        sig = stage["placementSHA256" if palm else "nativeSignedMoveSHA256"]
        expect = {index_key: str(index), sha_key: sig, **expected_root}
        wait_fields(page, host, expect)
        row = state(page, host, fields)
        need(row[1:] == start[1:], "pose changed the camera or draw triangles")
        authored.append(sig)
        if index in (middle, count-1):
            marks[str(index)] = shot(page, host)
    need(len(set(authored)) == count and len(set(marks.values())) == 3, "station loop lacks distinct identity or rendered pixels")
    endpoint = state(page, host, fields)
    press_disabled(page, locate(page, ids[0]))
    same_scene(page, host, fields, endpoint, marks[str(count-1)])
    locate(page, ids[1]).click()
    wait_fields(page, host, {index_key: str(count-2), sha_key: authored[-2], **expected_root})
    report = {"forwardClickChecks": count-1, "samples": count, "sourceSequenceSHA256": sha256("".join(authored).encode()),
              "posePixelSHA256": marks, "endpointStopAndReverse": True}
    if palm:
        none = state(page, host, fields)
        wait_fields(page, "bench-view", {"sourceKey": "bearing-reject-q025", "state": "REJECT"})
        need("名义 CAD 分面冲突，实物间隙未知" in locate(page, "bench-note").inner_text(), "bearing reject misrepresented")
        red = shot(page, "bench-view")
        locate(page, "bench-case").select_option("bench-q24")
        wait_fields(page, "bench-view", {"sourceKey": "bench-q24"})
        other = shot(page, "bench-view")
        need(red != other, "the bearing red visual did not change on the alternate valid reference")
        same_scene(page, host, fields, none)
        report["independentBearingPixels"] = [red, other]
        report["wrongInput"] = reject_foreign_select(page, "bench-case", "bench-view", BENCH_FIELDS)
    return report


PANELS = {
    "jaw": [("jaw-view", JAW_FIELDS), ("ref-view", REF_FIELDS)],
    "turntable": [("view", TABLE_FIELDS)],
    "palm": [("tooth-view", PALM_FIELDS), ("bench-view", BENCH_FIELDS)],
}
BANNED = {
    "jaw": ["实物夹紧／承载", "带方转层", "整机复原"],
    "turntable": ["A 同步", "开位／失电保持", "夹方／转 D 层", "整机复原"],
    "palm": ["Geekservo输入／保持", "四柱撤离／掌内持方", "转层或整方翻转", "整机复原"],
}


def run_case(browser, name, path):
    context = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1,
                                  offline=True, service_workers="block", accept_downloads=False)
    network, errors = [], []
    try:
        def intercept(route):
            network.append("blocked external page request")
            route.abort()

        context.route(NETWORK, intercept)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on("request", lambda request: network.append("external URL") if NETWORK.match(request.url) else None)
        page.on("websocket", lambda _: network.append("websocket"))
        page.on("pageerror", lambda error: errors.append(type(error).__name__))
        uri = path.as_uri()  # Direct file open in the user's own OS browser; never in managed cloud CDP.
        need(uri.startswith("file:///"), "expected a native Linux local document")
        page.goto(uri, wait_until="load", timeout=35000)
        need(page.url == uri and not page.evaluate("navigator.onLine"), "not the intended offline local page")
        need("HOLD" in locate(page, "status-badge").inner_text(), "HOLD badge missing")
        payload = json.loads(locate(page, "payload").text_content())
        evidence = {host: webgl(page, host) for host, _ in PANELS[name]}
        for host, fields in PANELS[name]:
            evidence[host]["gesture"] = move_camera(page, host, fields)
        different = verify_jaw(page, payload) if name == "jaw" else verify_strip(page, payload, name == "palm")
        controls = no_prohibited_actions(page, PANELS[name], BANNED[name])
        need("HOLD" in locate(page, "status-badge").inner_text() and page.url == path.as_uri(),
             "scene escaped its readonly HOLD page")
        need(not network and not errors, f"external network attempts: {len(network)}; page exceptions: {len(errors)}")
        return {"id": name, "artifactSHA256": CASES[name][1], "webgl": True, "checksComplete": True,
                "canvases": evidence, "poseChecks": different, "prohibited": controls, "networkAttempts": 0, "pageErrors": 0}
    finally:
        context.close()


def run_browser(executable, paths, report):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(executable_path=str(executable), headless=True,
                                             chromium_sandbox=True, args=["--disable-background-networking"])
        except Exception as exc:
            raise PreflightError("CHROMIUM_LAUNCH_BLOCKED: working, sandboxed system browser could not start") from exc
        report["browserStarted"] = True
        try:
            for name, path in paths.items():
                report["activeCase"] = name
                report["cases"].append(run_case(browser, name, path))
            report.pop("activeCase")
        finally:
            browser.close()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--previews", type=Path, required=True, help="fresh palm-badge-v2 directory verified with SHA256SUMS.palm-badge-v2")
    cli.add_argument("--chromium", type=Path, default=Path("/usr/bin/chromium"),
                     help="existing absolute system Chromium/Chrome executable")
    cli.add_argument("--preflight", action="store_true", help="check prerequisites only (always a non-pass)")
    args = cli.parse_args()
    report = {"inputLockVersion": "palm-badge-v2", "status": "NOT_TESTED", "browserStarted": False, "realBrowserChecksPassed": False,
              "physicalAcceptance": False, "wholeRobotSolve": False, "published": False, "cases": []}
    code = 3
    try:
        for name in CASES:
            verify(args.previews, name)
        report["verifiedInputSHA256"] = {name: info[1] for name, info in CASES.items()}
        if not sys.platform.startswith("linux"):
            raise PreflightError("UNSUPPORTED_HOST: this entry is for the user's authorized Linux system only")
        report["chromiumVersion"] = chromium_version(args.chromium)
        if not importlib.util.find_spec("playwright"):
            raise PreflightError("PLAYWRIGHT_UNAVAILABLE: preinstalled Python Playwright required; no downloads made")
        if args.preflight:
            report["status"] = "PREREQUISITES_PRESENT_NOT_TESTED"
            code = 4
        else:
            with tempfile.TemporaryDirectory(prefix="qc-local-browser-smoke-") as root:
                run_browser(args.chromium, freeze_inputs(args.previews, Path(root)), report)
            need(browser_pass(report), "report missing a complete real case")
            report.update(status="PASS_EXACT_LOCAL_CHROMIUM", realBrowserChecksPassed=True)
            code = 0
    except PreflightError as exc:
        report.update(status="BLOCKED_NOT_A_PASS", reason=str(exc))
    except Exception as exc:
        reason = re.sub(r"file://[^\s]+|/(?:tmp|home|workspace)/[^\s]+", "<local-path>", str(exc))
        report.update(status="FAILED_NOT_A_PASS", error=type(exc).__name__, reason=reason[:400])
        code = 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
