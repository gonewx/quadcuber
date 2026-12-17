# 单掌轴盒：本地35／39两份静态原厂引用

只打开和核对两个已有的同版取证根。不装销、不改原始14站、不添网页。壳体/姿态来自同仓旧源：**35是0 mm处仍缺四枚轴盒销；39是四枚销名义全在的独立静态参考，不能作为35的下一步、接管或实物装成。**

| 只读源根 | 出图内容 |
|---|---|
| `C-approach-13.ldr` | 35条原始定位：22件固定可见上下文+13件到座轴盒，四个侧向盒销还没有放入。原几何验证保留的222个CAD环境件并没有被这张裁图删除。 |
| `C40-closed-stock-coupon-HOLD.ldr` | 共39条原始定位，与上图前35条**逐字相同**。只在 X±28 mm、Y88／104 mm加4枚实际3673引用；没有装入路径、真卡扣力或防退记录，不说明实体持方。 |

**可比的只有上表两份静态参考。** 另有 +8 mm 缺销退出红证，只能独立检查，不在这两份文件内。箱外的四销进给、侧垫进给、撤中央承托、换握、真U与整方换向都不随本入口出图或随序推进。

四根中心柱（每根真3713套＋3708轴）在两图最前八条定位**不动、未撤**；X/Z中心点为±4 mm，原LDraw引用中的±10 LDU。两份原生根原样保留15462轴及18938／18939局部组，没有增补驱动或改动连接；原上部驱动未实装验收，没有U层、整方翻转、带方或另一版外掌。不能拿这两图替代[四盒销的独立名义装序](README.md)、夹持/接管或[整机实测验收](../../PHYSICAL_ACCEPTANCE_MATRIX.md)。

## 直接复用现有仓工具，不建浏览器页面

需要同一批准的 `gonewx/quadcuber` 克隆的真实 `c5835d` 历史、已装的 Python、NumPy 与 Node.js。以下 `REPO` 是这个克隆；`VIEW` 是同仓现用 `mechanical/experiments/three-way/stock-technic/native-viewer`（至少已发 `a41a86d` 版的预检修正）。脚本逐SHA验该预检和 `c741b8e` 原姿导出器。默认原ZIP读本机同仓 [7529f28固定对象](https://github.com/gonewx/quadcuber/blob/7529f2838619e0c7df78b5420e632decf3ae2c97/mechanical/experiments/three-way/stock-technic/round-2026-12-16/OPEN-ROOF-CASSETTE-EVIDENCE.zip)。若本地没有7529对象，可在有权限时用已取得的**该固定ZIP字节副本**，把 `QUADCUBER_PALM_SOURCE_ZIP` 设为其路径；预检核Git blob与SHA。实际本轮复验采用 **真正c5835d Git + 逐字匹配同仓ZIP副本**；不假称本机曾走默认7529 Git分支。若c5835d缺失或ZIP不符即停，不用外部素材替换。关于已交旧浏览器的条件和边界，另见[单掌14站本地指南](../../native-viewer/OPEN-PALM-FROM-GIT.md)。

`OUT` 设为本机一个不存在的新目录。原工具用临时目录核对冻结结果；下面只保留两份 `.ldr` 纯引用。没安装东西、不拉网上零件、不影响现有工作树。没有网格随这两份输出发布；如已有获授权且匹配的本地LDraw库，可给原生查看器分别打开，本轮只证引用/来源，不证渲染。

```bash
(
  set -euo pipefail
  export GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL='' GIT_TERMINAL_PROMPT=0
  export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
  unset NODE_OPTIONS
  : "${REPO:?approved Quadcuber clone}"
  : "${VIEW:?checked-out native-viewer source directory}"
  : "${OUT:?new output directory}"
  if [ -e "$OUT" ] || [ -L "$OUT" ]; then printf '%s\n' 'OUT already exists: stop.' >&2; exit 2; fi
  prep="$VIEW/preflight/prepare_pinned_inputs.py"
  exporter="$VIEW/local-action-source/source/palm/export_source_approach.py"
  printf '%s  %s\n' 019243fe217d09ed162602256bc7591d3114e2e6baa38f00c43b04b384c5cd27 "$prep" \
    8314f466d1d16e350603728721375ed9ab0ae7161cd367ad4bc1f5f139bd4bbc "$exporter" | sha256sum -c -
  work=$(mktemp -d); trap 'rm -rf -- "$work"' EXIT
  args=(--repo "$REPO" --output "$work/inputs")
  if [ -n "${QUADCUBER_PALM_SOURCE_ZIP:-}" ]; then args+=(--palm-zip "$QUADCUBER_PALM_SOURCE_ZIP"); fi
  python -B "$prep" "${args[@]}"
  python -B "$exporter" --zip "$work/inputs/OPEN-ROOF-CASSETTE-EVIDENCE.zip" \
    --root "$work/inputs/c5835d" --embedded "$work/inputs/cassette-three-local-poses-embedded.mpd" \
    --out "$work/native"
  python -B - "$work/native" "$OUT" <<'PY'
from hashlib import sha256
from pathlib import Path
import re, sys
p, out = map(Path, sys.argv[1:])
def need(c, problem):
    if not c: raise SystemExit(problem)
def root(file, digest, title, count):
    b = (p / file).read_bytes()
    need(sha256(b).hexdigest() == digest, 'not the original refs-only source MPD')
    expr = rb'(?m)^0 FILE ' + re.escape(title.encode()) + rb'\n([\s\S]*?)^0 NOFILE\n'
    bodies = re.findall(expr, b)
    need(len(bodies) == 1, 'expected root absent or repeated')
    body = bodies[0]
    need(all(l.startswith((b'0 ', b'1 ')) for l in body.splitlines()), 'not refs-only')
    rows = [l for l in body.splitlines() if l.startswith(b'1 ')]
    need(len(rows) == count, 'wrong exact scene count')
    return body, rows
q0, a = root('cassette-approach-14.mpd', 'c6a786767581e586ea9638d7480c95846cfdc17af4d56809512c9adda6c204c8', 'C-approach-13.ldr', 35)
closed, b = root('cassette-original-3.mpd', 'd733513d043fa84b3b9ca9e1cca2c3738a32149a9fe1e20848e5b969fdc99c66', 'C40-closed-stock-coupon-HOLD.ldr', 39)
need(a == b[:35], 'nominal closure changed an original position')
need([(r.split()[2:5], r.split()[-1]) for r in b[-4:]] ==
     [([x, y, b'0'], b'3673.dat') for x in (b'-70', b'70') for y in (b'-220', b'-260')],
     'not exactly the four nominal carrier pins')
supports = set()
for i in range(0, 8, 2):
    bush, axle = (r.split() for r in a[i:i+2])
    need([bush[-1], axle[-1]] == [b'3713.dat', b'3708.dat'] and
         bush[2:5] == [axle[2], b'80', axle[4]] and axle[3] == b'190', 'wrong original pillar')
    supports.add((int(axle[2]), int(axle[4])))
need(supports == {(x, z) for x in (-10, 10) for z in (-10, 10)}, 'not all four original pillars')
output = {
    'palm-35-no-carrier-pins-static.ldr': (b'0 Independent read-only 35-reference stop: four carrier pins absent. Not a mechanical action.\n' + q0,
        'c4e4799ca34ae1f7f54c6470ebdad43bca9f377fb0c8a3af0a485b0ec6e68b3c'),
    'palm-39-nominal-closure-static.ldr': (b'0 Independent read-only 39-reference nominal assembly. Not a successor, real pickup, or U turn.\n' + closed,
        'c1f88264ef9433bb17e634e1be85afb7f39c271bd0f402353ba0ddbb989264f4'),
}
need(all(sha256(data).hexdigest() == h for data, h in output.values()), 'reference output drift')
out.mkdir()
for name, (data, digest) in output.items():
    (out / name).write_bytes(data)
    print(digest, name)
PY
)
```

两份都不含面、三角网格、电机、魔方或浏览器控件。附的 `0` 说明和 `1` 原引用没有改变零件、颜色、姿态、比例或四柱状态。缺任何参考根，不添加第15站，不从新夹持器或旧网页借姿态。
