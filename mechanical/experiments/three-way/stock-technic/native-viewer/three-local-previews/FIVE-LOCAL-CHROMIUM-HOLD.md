# 同一 Linux Chromium 的五页交互检查（待跑）

本检查只覆盖 **三案原局部预览＋两个独立四臂诊断**，不是五台机器或新的实机验收。默认构建、旧入口、三页 smoke 与物理标准均不改。只能在用户已许可直接读取本机文件的 Linux 上，用**已经安装**的标准 Chromium/Google Chrome（保留 sandbox）和浏览器现有 WebGL2。自动化另需已安装 Python Playwright。无需公开网站、代理、服务器、部署、改权限或下载模型。

## 一条自动验收路径

先按 [统一 Linux 入口](REPLAY-NATIVE-LINUX.md) 在仓外新建输出目录，然后加同足诊断，最后在用户电脑断外网运行。若前两步已做且文件 SHA 一致，可直接运行末行。

    v=mechanical/experiments/three-way/stock-technic/native-viewer
    out="$HOME/quadcuber-local-replay"
    sh "$v/three-local-previews/verify-four-previews-linux.sh" . "$out"
    python3 -B "$v/four-arm-common-foot-local-review/build-preview.py" --repo .       --output "$out/11478-common-foot-diagnostic-HOLD.html"
    python3 -B "$v/three-local-previews/chromium-smoke-five.py"       --previews "$out" --chromium /usr/bin/chromium

五份 HTML 必须与固定源码输出逐字节相同。一次启动系统 Chromium，五页分别在无网络、无共享登录的上下文中验收，合成截图留内存，只报告像素摘要。前三页直接使用已锁 SHA 的旧 smoke（真实鼠标/滚轮、实例画面、姿态以及禁止操作）；额外两页复用其 Canvas 检查和真实鼠标动作，仅添加各自的原生键、跨版拒绝和禁用按钮检查。合成输入仅用于故意给真实选择控件错误的键，未把它算成鼠标通过。

退出 0 / PASS_FIVE_EXACT_LOCAL_CHROMIUM_ONLY 才意味着五页都实际进行了 Chromium/WebGL 和输入检测。硬件仍不放行。缺依赖/错输入安全退出，页面或任一动作不满足预期也非零。可加 --preflight 核文件与环境；即使先决条件俱全仍不是 PASS。

## 不用 Playwright 的最小人工矩阵

在同一个获准本机浏览器中打开四份原视图和同足诊断，按表核对。每个相关画布只需一次真实鼠标拖动与一次滚轮缩放：必须看到相机变化而姿态不变，且不能只看一个文字计数。保持 HOLD；做不到或没试记未验。人工只核有界面可见的合法键与禁止键，主动注入跨版键的负例留给自动脚本。

| 页面 | 最少操作 | 应看到什么／不能发生什么 |
| --- | --- | --- |
| 11478 原薄夹 | 左右画布各拖/缩；左选开 8 和红态，右选旧基线 | 左、右各自响应；红态不播放；右换参考不改变左；实物夹紧、带方转层、复原始终不能点击 |
| 239 转台 | 拖/缩，前进然后退回一个实际样点 | 提销/退让样点或签名改变而相机不变；A 同步、开位/失电保持、夹方/D、复原禁用。自动版核 73 站签名；没有 B、D 动作可试 |
| 16/16+24 单掌 | 两窗各拖/缩；推进一个齿条点，右窗在红轴孔与 q24 间选 | 齿面只在左站改变；右是独立对照；不能操作舵机实物、柱杯交接、转层或解方。自动版核 193 站签名 |
| 四翼无方 6 态 | 拖/缩，从闭位按原序走过其余五个快照，再回上一态 | R 单下、R 单上、R 双、R/L 双、R/L 半程只展示源快照；相机不动，F/B 及四转子不转，不能接管、旋层或整机运行。别把 R 单半当 U96 共轴可达 |
| 18 件同足 3 态 | 拖/缩，选高位有理想方，再选低位空 | 只在中态显示理想 56 mm 方；低位仅查看同足原 d16 端位，翼背景不换，不能接重、带方升降或旋转。画面不显示四根许可未闭的 62462 足柱，不是去件指导 |

本云机的五个精确输入已重建并通过 SHA 前置检查；Chromium --version 返回 127，五页检查退出 3，**没有启动浏览器、没有实际 WebGL、没有鼠标通过证据**。抽掉或改写任一资产不会给绿色结果。数字 CPU 核查与 [原有实物放行标准](../../acceptance-mechanical-review-v1/THREE-PHYSICAL-RELEASE-CRITERIA-HOLD.md) 保持独立。
