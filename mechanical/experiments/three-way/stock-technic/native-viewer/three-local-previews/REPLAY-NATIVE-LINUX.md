# Linux 一次复跑：三案预览、四翼无方六态和 U96 对照

全用同一个已授权的 **gonewx/quadcuber 实验分支完整本机工作树**。依赖在 feat/stock-technic-mechanics 的 76f61fc52953ef6a9f8bdbf2c5a31fea83ed4405 核对；这个节点同时包含三案入口 b682067、空开六态 7144040、U96 c5eca464 和后续的对照核验。**不要用浅克隆、网页下载 ZIP、缺 blob 的离线副本或裁掉依赖的稀疏树。** 新工作树可继续用，只要冻结输入的 SHA 不变。

已有 Linux、Git、Python 3＋NumPy、Node 18+、GNU tar/coreutils（复测 Python 3.12.16／NumPy 2.3.5／Node 24.24.0）。无需安装 LDraw、下载模型、联网、开服务器或启动真实浏览器。脚本只读本仓，生成仅当前用户可访问的本机预览和审计日志。选择**尚不存在**的目录，最好在仓外：

    v=mechanical/experiments/three-way/stock-technic/native-viewer
    out="$HOME/quadcuber-local-replay"
    sh "$v/three-local-previews/verify-four-previews-linux.sh" . "$out"

末行看到 PASS_LOCAL_CPU_AND_OFFLINE_CAD_ONLY，表示四份精确 HTML、原 Three CPU 审核和 U96 数字对照都通过。打开 **index.html** 看原三案（5／73／193 个采样），单独打开 **11478-four-wing-empty-HOLD.html** 看无方四翼六态。六态是前三案之一的独立四臂备选，**不是第四种整机**；每态源 988 件，本机显示 940 件，许可未闭的 48 个固定 62462 只是不画，仍纳入机械复核。U96 只有局部 R 双开与源六态相符；两个 R 单半不可能由共轴产生，R/L 只认 R 投影。没有真实壳固定，因此未生成联机页。

## 为什么一份工作树就够

| 本次使用的资料 | 从哪里读取 |
| --- | --- |
| 三案预览／四翼六态的当前构建输入 | native-viewer 中各本地构建和 CPU 校验；共用 local-action-source/source/common 的模板、CSS 和几何解析器。四臂用 11478-flat-jaw、11478-relocated-ring-root 的 MPD/报告；转台还用旧 58 渲染模块、原 239 renderer、239-discrete-pose-bridge 和 193-Z-following-double-stop 的同版数字源；单掌用同仓 palm-geekservo-offset-16-16-24-drive。 |
| 固定历史 dd9887f89cb694b91a218a5c93368be3f4a5aa34 | 三案／六态依各自许可读取原模型、配色和本仓 Three r170。U96 需要的旧 candidate.py、mechanical/inputs 和 mechanical/parts 由 **git archive** 从同一仓取到私有临时目录，不要求第二份克隆或切分支。 |
| 固定历史 c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f | 转台的原件嵌入模型／Three，单掌名义传动的 FB0 原件和仓内 ZIP，六态与 U96 的本仓原厂资产包和固定源；保留真实作者／许可记录，不外发网格或生成 HTML。 |
| U96 真正边界 | 当前 7144040 六态与 c5eca464 配对报告／生成器均校 SHA；5,928 个源根变换和 132 侧孔／连杆检查，数字 CAD 不推出壳部装配、掉电保持或整机动作。 |

缺历史、许可或输入 SHA 错时验收停下，不找替代网格、不自动补件或放开权限；已存在的输出目录不覆盖。

## 真实浏览器单列

只有用户自己已获准访问本机文件且有**已安装**的系统 Chromium/Chrome、Python Playwright 和 WebGL 2 时，才在该 Linux 上断外网另跑原三页真实 smoke。不能用受限云浏览器的本机文件通道、上传、绕安全设置或代用 Node：

    python3 -B "$v/three-local-previews/chromium-smoke.py" --previews "$out" --chromium /usr/bin/chromium

它只验原三页的鼠标／滚轮、WebGL 像素、对应快照和禁止动作，不涵盖第四份六态 HTML。六态真实拖视角、缩放、六个快照与禁用控件仍要单独人工验。本云机上 Chromium --version 返回 127，真实浏览器未启动。**所有结果仍为 HOLD，不接硬件、不放方、不自动解方。**
