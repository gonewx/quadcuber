# 本地真实浏览器验收门草案（未运行浏览器）

现分支只核真实浏览器所需条件和本地代码，不从旧的 Chromium 测试借成功。可入仓候选位置：mechanical/experiments/three-way/stock-technic/native-viewer/browser-ci/ 下本 README、real-browser-smoke.py、test-preflight.py、browser-local.workflow-draft；保持 .workflow-draft，不会运行。不入仓生成 HTML、截屏、资产、凭证或旧项目内容。

## 当前仓库与环境

- [feat/stock-technic-mechanics 7529f283…](https://github.com/gonewx/quadcuber/commit/7529f2838619e0c7df78b5420e632decf3ae2c97)：[现有 test.yml](https://github.com/gonewx/quadcuber/blob/7529f2838619e0c7df78b5420e632decf3ae2c97/.github/workflows/test.yml) 只做 Python、Node、HTML 验证；[push run 50062300569](https://github.com/gonewx/quadcuber/actions/runs/50062300569) 成功但不是新浏览器门。
- [历史同仓 smoke_inspection.py](https://github.com/gonewx/quadcuber/blob/7529f2838619e0c7df78b5420e632decf3ae2c97/mechanical/experiments/three-way/stock-technic/native-viewer/smoke_inspection.py) 和 Chromium 证据针对不同候选 SHA 13504a32…。只沿用方法，不复制旧运行参数中禁用 Chromium 沙箱的做法。
- 当前 Python Playwright 模块可用，但 Chromium 版本探针退出127：启动器依赖的本机真实二进制不在。没有已确认的 quadcuber-native-browser runner。有精确候选才可测，不能用 GitHub 文件预览、公开服务器或旧输入替换。
- 7529 快照下 local-action-source/replay.py 未找到；已查 R8 wing-r8 原装入源在仓。协调员已独立找到同仓干净原掌缓存与128段 LDraw闭包的前置过程，独立预处理源码 prepare_pinned_inputs.py 已锁定 3cb67a249fe67522c460e59023e2f9ed34b75d3aa5a011205e66ecb2a56ed5f9，建议相邻 preflight/ 路径，不插入轻包目录。其三项本地测试含合法同哈希 ZIP 副本；仅 Git 直读省略该参数的模式仍需具有7529对象的 runner 首验。草案只调用它，不重复生成，也不在未验合入和 runner 之前称 Git checkout 已闭合。

## 最小运行条件与通过判据

1. 在已授权的隔离 Linux runner 预备好可开沙箱和 WebGL2 的真实 Chromium、预装 Python Playwright、现有同仓构建工具和冻结 Git 对象。禁止安装浏览器或拉外部资产。页面被设为 offline，并拒绝网页意外的外网请求，不需要 HTTP 服务。
2. 用前置入口和源码轻包重建三个本地 HTML；也可提供已授权且精确哈希匹配的同仓候选。加 --preflight 只验文件及浏览器版本，成功也是 NOT_TESTED。
3. 真运行覆盖桌面与390×844 Chromium模拟触控。必须是真实 WebGL2 canvas；拖、滚轮、单指、双指后相机和浏览器合成帧哈希都变化，而证据姿态/根键和图元数不改变。另验四臂 Y58 无假动作、单掌未装销/U仍原图、外置转台旧600/假 D/红态下不能切原姿，明确退出才回同版。不用伪 WebGL 或旧页面填补。真实 Chromium 注入触摸不等于客户手机/Safari，也不证明机器人。
4. 草案只拟用于用户明确批准的同仓手动运行，事先离线配置并使用 SHA 一致的只读 checkout；无 checkout action、外部安装、发布或工件上传。运行产物只在临时工作区，日志只留判据。若输入未获授权或 runner 不存在，不启用工作流。

    python -B test-preflight.py
    python -B real-browser-smoke.py --chromium /path/to/approved/chromium \
      --r8 /path/to/R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html \
      --palm /path/to/PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html \
      --table /path/to/QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html \
      --report /path/to/new-local-report.json --preflight

实际运行时去掉 --preflight；只有 PASS_REAL_CHROMIUM_WEBGL_AND_INPUT 才叫浏览器通过，当前没有这样的报告。
