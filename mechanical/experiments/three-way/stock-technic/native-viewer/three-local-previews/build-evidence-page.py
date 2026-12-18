#!/usr/bin/env python3
"""Add an offline, readonly evidence explainer beside the unchanged three local previews."""
import argparse
import gzip
import hashlib
from html import escape
import json
from pathlib import Path
import sys

OUTPUT = "evidence-HOLD.html"
STOCK = Path("mechanical/experiments/three-way/stock-technic")
PREVIEWS = {
    "11478-LOCAL-HOLD.html": "d108724b13776911dff533146786162596be80afaa5b0563955d64fd3a3fe836",
    "239-bound-HOLD.html": "d1e0c77aa7d50f614990915566ec54e4d21fd4845bd35055206d17ef2bc18026",
    "Palm-16-24-LOCAL-HOLD.html": "6680c8621f8a6677a3fd5a7cd3f0eab75ee21dd2c121483162a83cd929bae877",
}
EVIDENCE = {
    "acceptance-route-debug/REPLAY.md": "399ff2ab11fa67f4d77242d7eb3794ac8c0bf4b927341eba037b195b63ecb1b8",
    "THREE-WAY-CHECKPOINT.md": "2fedf479f09448d51b6381a0658c24a93172514d9db6847ca95967341ee2ae32",
    "acceptance-mechanical-review-v1/FIRST-PIECE-WITNESS-HOLD.md": "f91c2374ca650c8b6f696458a6e39bbc90e9d593129b9842e33e774daf615e10",
    "turntable/offline-trace/evidence/legal-a.trace.json.gz": "59250ceae15cb540eaa0b583de68be01079089b299aa7cb5491ac25c97b58f38",
    "turntable/offline-trace/evidence/legal-b.trace.json.gz": "4e2c2fc3df08b899d95337bf685c380b69a71a8f3f478bf4635264f5cd7ad9af",
}

CARDS = (
    (
        "01", "四臂", "薄夹头 11478 · 5 个独立样点", "11478-LOCAL-HOLD.html",
        "左窗看窄夹头及红色几何反例，右窗可独立看名义 56 mm 方或旧机参照。两窗不表示新夹头已装回旧四臂。",
        "F/B 先接管，高托后撤",
        "高托仍托住方；分别辨认 F 和 B 的实体夹头及所接层缝。",
        "缺同版连续见证：F、B 同时各自接重且不夹邻层，且相关轴已在真实工作锁内保持。",
        "先接管成立才可退托；返程由高托先接回，才允许放开任一臂。实际退让与正反带方转层未证。",
    ),
    (
        "02", "单臂＋转台", "239 件局部 · 73 个 CAD 样点", "239-bound-HOLD.html",
        "从四枚原闭位销的名义零位看上提，再看 X/Z 等量退让；B 定子和转子均不转。样点不是已锁开位。",
        "双侧独立开位锁成立，才可考虑启动 B",
        "分别看到两侧的真实闭位销已退出，且完成同版退让；销抬起不等于锁住。",
        "缺左、右各自保持开位及独立实止的证据；任一侧失开或未知，B 不动。",
        "即使开位锁通过，A 联动、同版杯接管与 D 层仍需各自验证。600 数字轨迹不是 239 的动作。",
    ),
    (
        "03", "真单手", "16/16+24 传动试片 · 193 个齿面站", "Palm-16-24-LOCAL-HOLD.html",
        "左窗只看 0–48 mm 的真实齿面样点；右窗是独立轴孔对照。名义 CAD 分面冲突，实物间隙未知。没有整掌传力或舵机防拔证据。",
        "中心柱仍托方，掌内双杯先接管",
        "保持原中心柱承托；独立看清两侧杯或托鞋、柱顶和停站驱动。",
        "缺两侧各自承重、正向止脱、停站驱动退净的同版读数；未证实舵机、支架与掌内双杯接重。",
        "两杯先证无外援共同接重，才考虑卸柱；返程先让柱接回。整方翻转与任何层转都未放行。",
    ),
)


class Blocked(Exception):
    pass


def read_pinned(path, expected):
    if path.is_symlink() or not path.is_file():
        raise Blocked(f"INPUT_MISSING: {path.name}")
    snapshot = path.read_bytes()
    observed = hashlib.sha256(snapshot).hexdigest()
    if observed != expected:
        raise Blocked(f"INPUT_MISMATCH: {path.name}: {observed}")
    return snapshot


def case_facts(a, b):
    facts, starts = [], []
    for doc, name, move, tag, description in [
        (a, "a", "U'", "close_on_cup", "原杯仍承托时，双夹收拢"),
        (b, "b", "R2", "whole_yaw_y", "双夹须退出，原杯带方绕 Y 轴转整方"),
    ]:
        m = doc["algorithm"]["moves"]
        f = doc["frameReplay"]
        i = doc["input"]
        if not (
            doc["schema"] == "quadcuber-600-trace/v1" and doc["mode"] == "OFFLINE_ONLY_HOLD"
            and doc["physical"] == {"release": False, "actuatorOutput": False, "observationsIngested": 0, "stickersCommitted": 0}
            and f["verified"] is True and f["physicalStickerUpdates"] == 0 and f["mathematicalLayerTransitions"] == len(m) == 22
            and i["valid"] is True and len(i["facelets"]) == 54 and m[0] == move
            and doc["stages"][0]["seq"] == 0 and doc["stages"][0]["name"] == tag
        ):
            raise Blocked(f"TRACE_NOT_SAME_OFFLINE_CASE: {name}")
        facts.append([name, str(len(m)), m[0].replace("'", "′"), description])
        starts.append(i["facelets"])
    if starts[0] == starts[1]:
        raise Blocked("TRACE_DUPLICATED_START")
    return facts


def route_rows(published, facts):
    report = {}
    prefixes = {"四臂 11478": "01", "单臂＋转台 239": "02", "单掌 16/16+24": "03"}
    moves = {f"legal-{name}": move.replace("′", "'") for name, _, move, _ in facts}
    seen = set()
    for whole in published.splitlines():
        if not whole.startswith("| legal-"):
            continue
        cells = [c.strip() for c in whole.strip("|").split("|")]
        if len(cells) != 5:
            raise Blocked("ROUTE_REPLAY_BAD_ROW_SHAPE")
        case, title, token, nominal, withholding = cells
        group = next((code for prefix, code in prefixes.items() if title.startswith(prefix)), None)
        if group is None or case not in moves or token != moves[case] or not nominal or not withholding or (case, group) in seen:
            raise Blocked("ROUTE_REPLAY_CASE_OR_ROLE_MISMATCH")
        seen.add((case, group))
        report.setdefault(group, {})[case] = nominal
    if seen != {(case, code) for case in moves for code in prefixes.values()}:
        raise Blocked("ROUTE_REPLAY_INCOMPLETE")
    return report


def card(fields, routes):
    n, name, current, href, limitation, first_stop, before, missing, after = map(escape, fields)
    stamp = PREVIEWS[href]
    phrases = routes.get(n, {})
    if phrases:
        hints = "".join(f"<p><strong>{case[-1].upper()}：</strong>{escape(phrases[case])}</p>" for case in ("legal-a", "legal-b"))
        hints = f'<details class="route"><summary>两组输入的旧名义路线 · 不能执行</summary>{hints}<p>来自旧数字模型，不表示左栏当前预览具备此动作。</p></details>'
    else:
        hints = ""
    return f"""
<article aria-labelledby="route-{n}">
<h2 id="route-{n}"><span class="number">{n}</span>{name}</h2>
<div class="pair">
  <section class="current" aria-label="当前可查看局部">
    <p class="eyebrow">当前可查看 · 局部 CAD</p>
    <h3>{current}</h3>
    <p>{limitation}</p>
    <a class="viewer" href="{href}" target="_blank" rel="noopener noreferrer">在已有局部页拖动对照 ↗</a>
    <details><summary>这份预览的 SHA-256</summary><code>{stamp}</code></details>
  </section>
  <section class="block" aria-label="关键动作未放行">
    <p class="eyebrow">关键动作缺证 · HOLD</p>
    <h3>{first_stop}</h3>
    <dl>
      <dt>前置状态</dt><dd>{before}</dd>
      <dt>当前缺口</dt><dd>{missing}</dd>
      <dt>不允许越过的门</dt><dd>{after}</dd>
    </dl>
    {hints}
  </section>
</div>
</article>
"""


def render(facts, routes=None):
    routes = routes or {}
    rows = "".join(
        f'<tr><th scope="row">{escape(name.upper())}（legal-{escape(name)}）</th>'
        f'<td><code>{escape(move)}</code> ／ {escape(count)} 步</td><td>{escape(stage)}</td></tr>'
        for name, count, move, stage in facts
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Quadcuber｜局部 3D 与整机缺证对照</title>
<style>
:root{{color-scheme:light;--ink:#182b34;--muted:#455964;--line:#cbd9df;--held:#862f34;
--teal:#194f58;--blue:#f3f9fb;--red:#fff3f0;--base:#eaf1f4}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--base);font:16px/1.65 system-ui,sans-serif;color:var(--ink)}}
main{{max-width:1100px;margin:auto;padding:38px 24px 52px}} header{{margin:0 0 28px}}
h1{{font-size:clamp(1.7rem,3.5vw,2.6rem);line-height:1.24;margin:.45rem 0 .9rem}}
h2,h3,p{{margin-top:0}} p:last-child{{margin-bottom:0}} h2{{font-size:1.33rem}}
h3{{font-size:1.07rem;line-height:1.45;margin-bottom:.6rem}}
.lead{{max-width:65rem;color:var(--muted)}} .hold{{display:inline-block;margin:0;padding:.15rem .7rem;
border:1px solid var(--held);border-radius:.4rem;font-size:.91rem;font-weight:750;color:var(--held);background:#fff}}
article, .notes{{margin:.95rem 0;padding:1rem;background:#fff;border:1px solid var(--line);border-radius:12px}}
.number{{color:var(--teal);font:750 .82rem/1 system-ui;margin-right:.72rem}} .pair{{display:grid;
grid-template-columns:minmax(0,1fr) minmax(0,1.22fr);gap:.85rem}}
.pair section{{border-radius:8px;padding:.85rem 1rem}} .current{{background:var(--blue)}}
.block{{background:var(--red);border-left:3px solid var(--held)}} .eyebrow{{color:var(--teal);
font-size:.84rem;font-weight:750;margin:0 0 .45rem}} .block .eyebrow{{color:var(--held)}}
a.viewer{{display:inline-block;min-height:44px;padding:.51rem .68rem;border:1px solid #285861;border-radius:7px;
font-weight:720;color:var(--teal);background:#fff;text-decoration-thickness:.08em;text-underline-offset:.19em}}
a.viewer:hover{{background:#e4f3f4}} a:focus-visible, summary:focus-visible{{outline:3px solid #862f34;outline-offset:3px}}
details{{margin-top:.72rem;font-size:.86rem;color:var(--muted)}} summary{{cursor:pointer}}
code{{font-family:ui-monospace,monospace;overflow-wrap:anywhere}} dl{{margin:.4rem 0 0}} dt{{font-weight:740}}
.route{{border-top:1px solid #d9b2af;padding-top:.5rem}} .route p{{margin:.55rem 0}}
dd{{margin:0 0 .65rem;color:#363d42}} dd:last-child{{margin-bottom:0}}
table{{width:100%;border-collapse:collapse;font-size:.95rem}} caption{{text-align:left;color:var(--muted);margin-bottom:.45rem}}
th,td{{border-bottom:1px solid var(--line);text-align:left;vertical-align:top;padding:.45rem}}
aside p{{margin-bottom:.55rem}} .foot{{font-size:.86rem;color:var(--muted)}}
@media(max-width:660px){{main{{padding:18px 12px 36px}} .pair{{grid-template-columns:1fr}} th,td{{padding:.28rem}}}}
</style>
</head>
<body><main>
<header>
<p class="hold">全部 HOLD · 未放行</p>
<h1>局部可以对照，整机动作仍缺证</h1>
<p class="lead">左栏仅打开此前同版的本机局部预览；右栏说明必须先看见什么，以及当前停在哪里，不是连续动作或装配图。拖相机不会转动实物或推进验收；真实浏览器拖动和 WebGL 仍待核。</p>
</header>
{"".join(card(fields, routes) for fields in CARDS)}
<aside class="notes" aria-labelledby="case-title">
<h2 id="case-title">两组合法 54 格：可以数学求解，不能作为整机动作</h2>
<table><caption>两个独立数字初态。第三列只保留已冻结的旧 600 离线轨迹首阶段，不是 239。</caption>
<thead><tr><th scope="col">数学输入</th><th scope="col">求解首步／总步</th><th scope="col">旧 600 名义首阶段</th></tr></thead>
<tbody>{rows}</tbody></table>
<p class="foot">两个数字轨迹均无实机发令、无实物贴纸提交；不是现场首扫或任何局部页的可执行路线。</p>
</aside>
<aside class="notes" aria-labelledby="limits">
<h2 id="limits">三案采用同一 v1 见证口径</h2>
<p>同版本、同一个动作窗，左右两条真实支路分别提供原始证据，另核独立实体限位；扣除时钟误差后仍覆盖全窗。原承托卸载之前要有接手证据，返程同理。不以相机画面、舵机角、标记销在位或数字签名代替承重。</p>
<p>v1 只审记录、身份与原始见证结构，不等于实体已验或已放行。未知仍是未知，不是通过也不是实物卡死。</p>
<details><summary>静态来源和范围</summary>
<p>局部 HTML 由 b682067 的统一入口独立构建。关卡来自当前三案检查点及 v1 首件见证清单。两个旧 600 数字输入取自原冻结轨迹；A/B 备注来自 6355660 冻结路线报告。两组输入与三份局部预览互不借证。本页不复制模型、没有动作播放器。</p>
</details></aside>
</main></body></html>
"""


def write_once(out, document):
    with out.open("x", encoding="utf-8", newline="\n") as target:
        target.write(document)


def build(repo, local):
    for file, sha in PREVIEWS.items():
        read_pinned(local / file, sha)
    raw = {p: read_pinned(repo / STOCK / p, pin) for p, pin in EVIDENCE.items()}
    inputs = [json.loads(gzip.decompress(raw[f"turntable/offline-trace/evidence/legal-{x}.trace.json.gz"])) for x in ("a", "b")]
    result = case_facts(*inputs)
    out = local / OUTPUT
    routes = route_rows(raw["acceptance-route-debug/REPLAY.md"].decode("utf-8"), result)
    write_once(out, render(result, routes))
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, required=True, help="local experimental checkout with the pinned evidence")
    cli.add_argument("--previews", type=Path, required=True, help="already generated three-local-previews directory")
    opts = cli.parse_args()
    try:
        out = build(opts.repo, opts.previews)
    except (Blocked, FileExistsError, OSError, KeyError, ValueError) as exc:
        print(f"HOLD — evidence page not written: {exc}", file=sys.stderr)
        return 3
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
