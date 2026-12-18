# 239 件转台局部：离线 3D 查看器源码

同版 239 件、240 个原厂绘制根（电机定子和转子分开）、176 个署名的原生块。33 个提销样点与 41 个退让样点首尾共一处，故界面显示 73 站。四枚提销保留并用紫色，随 X 的外罩用青色，X/Z 台用橙色。沿用仓库原查看器鼠标拖动与缩放；不插值，不连接网络，不控制硬件。

已本地构建 HTML、校验位姿数据与 JavaScript 语法。**尚未在真实浏览器验证绘制、拖动、缩放和按钮。** 不交生成 HTML／外部网格；不宣称开位保持、单 A 同步、整机或解方。

本机需有当前实验分支及冻结 c5835d Git 对象，装 Python、NumPy。仓库根目录执行：

    d=mechanical/experiments/three-way/stock-technic/native-viewer/orthogonal239-local-preview
    o=$(mktemp -d)
    python -B "$d/render.py" --repo . --output "$o/239-HOLD.html"
    sha256sum "$o/239-HOLD.html"

预期 SHA-256 见 report.json。后续真浏览器应分别验证第 0、32、72 站、倒退回起点、相机拖动不改当前站和零网络请求。

### 真浏览器验收入口（未通过）

    python -B "$d/browser-smoke.py" "$o/239-HOLD.html" --chromium /path/to/chromium

需要已装的 Playwright 与正常可运行、启用沙箱的 Chromium。严格锁定 HTML 指纹并验证 WebGL2、画面像素随拖动和缩放变化、位姿哈希不随视角变化、全部 73 站正返、两端按钮禁用及零 HTTP 请求。环境没有可运行 Chromium 时退出 3；不得把这当成通过。本次本机读到了 Chromium 启动脚本，但底层执行文件不存在，浏览器没启动。
