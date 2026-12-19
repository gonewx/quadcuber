# 两套本地 3D 浏览器验收入口

三案均未做整机解方验收。此页区分两批**互不替代**的局部 HTML。源文件、输出哈希和 CPU 矩阵已核；当前未实跑真实 Chromium、WebGL、拖动或缩放。GitHub 文件页不执行本地 HTML。

## 先做三案当前局部预览

**当前已知阻塞：** 固定版单手页面没有浏览器测试必查的 `#status-badge`。即使 Chromium 正常，这批原版三页也不能据此通过。底下命令保留用于复现固定版；不要更改原哈希或补标记后沿用原版通过结果。补标记的新页面目前只有离线 DOM/CPU 验证，应另按输出哈希做真实浏览器验收。

在已有 Python、NumPy、Node、Playwright 和可用 Chromium 的获准 Linux 工作树，从实验分支仓根执行。工作树须有固定的原始 Git 对象（见各构建入口），目录必须新建，不覆盖已有输出：

```sh
V=mechanical/experiments/three-way/stock-technic/native-viewer
OUT=/path/to/new-preview-directory
CHROMIUM=/absolute/path/to/chromium
GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL='' GIT_TERMINAL_PROMPT=0 \
  sh "$V/three-local-previews/build-all.sh" "$PWD" "$OUT"
```

构建脚本只生成页面和本地入口，不会跑各页的 CPU 检查。要核对本次构建，在同一工作树另外执行：

```sh
(cd "$OUT" && sha256sum --strict -c <<'SUMS'
d108724b13776911dff533146786162596be80afaa5b0563955d64fd3a3fe836  11478-LOCAL-HOLD.html
d1e0c77aa7d50f614990915566ec54e4d21fd4845bd35055206d17ef2bc18026  239-bound-HOLD.html
6680c8621f8a6677a3fd5a7cd3f0eab75ee21dd2c121483162a83cd929bae877  Palm-16-24-LOCAL-HOLD.html
SUMS
) || exit 1
for lane in four-arm-11478-local-preview orthogonal239-bound-preview palm-16-24-drive-local-preview; do
  env -u PYTHONOPTIMIZE -u QC239_TEST_STAGING -u NODE_OPTIONS \
    GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL='' GIT_TERMINAL_PROMPT=0 \
    sh "$V/$lane/verify.sh" "$PWD" || exit 1
done
```

这些命令需完整本地历史、Python 和 NumPy 2.3.5、Node、Git 与 GNU coreutils。每个验证器在临时目录独立重建，不检查整机操作，也不代替 Chromium、键盘或手机触控验收。

上述检查通过后，浏览器是独立的验收步骤。当前固定版单手页仍有前述已知阻塞，因此不要用这批命令报告三页浏览器通过：

```sh
env -u PYTHONOPTIMIZE python3 -B "$V/three-local-previews/chromium-smoke.py" \
  --previews "$OUT" --chromium "$CHROMIUM"
```

这一批是薄夹 11478、转台 239 守护版和单手 16/16＋24。只有报告的 `PASS_EXACT_LOCAL_CHROMIUM` 才表示临时测试页真实渲染并接受相机拖动、滚轮和切换证据样点。相机手势须改变实际画布像素但不改变姿态键。预检、CPU 或匹配文件哈希都不是该通过。

## 另一批独立试验：R8、单掌轴盒、外置 50

从 [local-action-source](local-action-source/) 和 [离线输入门](preflight/OFFLINE-INPUTS.md) 准备三份固定的 HTML。在允许本地浏览器读精确文件和写报告的环境执行：

```sh
# ACTIONS 指三份固定页目录；REPORT 指已存在的本次独立输出目录。
env -u PYTHONOPTIMIZE python3 -B "$V/browser-ci/real-browser-smoke.py" \
  --chromium "$CHROMIUM" \
  --r8 "$ACTIONS/R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html" \
  --palm "$ACTIONS/PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html" \
  --table "$ACTIONS/QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html" \
  --report "$REPORT/actions.json"
```

仅 `PASS_REAL_CHROMIUM_WEBGL_AND_INPUT` 算本地真浏览器通过；`--preflight` 即使退出 0 也不能算通过。不得用 Python `-O` 或开启 `PYTHONOPTIMIZE`，否则会跳过部分姿态断言。触控模拟不是手机 Safari 验收。这批脚本并未作为实验分支推送的浏览器 CI 运行。

两套都不会接设备，不能证明持方、转层或解出实物魔方。不要为跑测试关闭浏览器沙箱或更改访问限制。
