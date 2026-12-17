# 2dc1fdf：原单掌离线预览的已观测浏览器阻断与 CI 依据

**没有实际打开或拖动通过。** 本轮重新核对了准确文件 SHA，尝试一次已授权的云浏览器真实访问，随后查看当前分支确实跑过的 CI 日志；未生成、部署或上传网页。未使用 HTTP 转送、公开地址或放宽浏览器安全设置。

## 真实观测

1. 已有本地 `PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html`，1,500,608 字节，SHA-256 `403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e`。该候选来自[同仓冻结单掌重建说明](https://github.com/gonewx/quadcuber/blob/2dc1fdf866055d4672f63f7fb06df25a7c38abf7/mechanical/experiments/three-way/stock-technic/native-viewer/OPEN-PALM-FROM-GIT.md)。本轮直接从已批准云浏览器打开该本地 `file://` URL。
2. 该动作真实返回 `Browser Use rejected this action due to browser security policy.`，详细理由 `The requested URL protocol is not allowed. Allowed protocols: "http:", "https:".`。不是文件不存在、HTML错误、CORS或WebGL报错；在访问策略层就阻断，因此没有页面内容可观察、没有拖或缩，两个布尔值都为 `false`。没有重试另一个协议或服务。复现是对同一个精确文件在**同一批准的云浏览器**作普通本地 `file://` 打开；如果将来策略有所变化，须实际看到页面并重新核试，不预判可以。
3. 当前受管命令环境的真实 `/usr/lib/chromium/chromium` 不可执行；没有重复启动旧已知失败的壳。旧三候选的全部磁盘身份本轮重核，见后面的 JSON。与云浏览器访问策略是两个独立现象，不能把一种失败解释成另一种。

## 哪条 CI 实际跑了

- [2dc1fdf 此次真实 Actions run](https://github.com/gonewx/quadcuber/actions/runs/50091576857) **成功**，[`unittest` job](https://github.com/gonewx/quadcuber/actions/runs/50091576857/job/154438873321) 的日志确实运行 `python viewer-dom-validation.py`、`node --test gravity-step-pose.test.cjs unified-reader.test.cjs viewer-workbench-ui.test.cjs operation-workbench-ui.test.cjs` 和 `node validate_integrated_models.cjs`。已读[当时实际 workflow](https://github.com/gonewx/quadcuber/blob/2dc1fdf866055d4672f63f7fb06df25a7c38abf7/.github/workflows/test.yml)。[Python 校验](https://github.com/gonewx/quadcuber/blob/2dc1fdf866055d4672f63f7fb06df25a7c38abf7/web/viewer-dom-validation.py)是 `HTMLParser`；[Node 工作台测试](https://github.com/gonewx/quadcuber/blob/2dc1fdf866055d4672f63f7fb06df25a7c38abf7/web/viewer-workbench-ui.test.cjs)自己建立VM用的 `document`/`Element`。绿灯是源码、模型、DOM及逻辑的回归结果，不是鼠标事件到真实WebGL像素的验收。
- 唯一已找到可对这三份**精确HTML身份**尝试做真实输入验收的是仓内 [real-browser-smoke.py](https://github.com/gonewx/quadcuber/blob/2dc1fdf866055d4672f63f7fb06df25a7c38abf7/mechanical/experiments/three-way/stock-technic/native-viewer/browser-ci/real-browser-smoke.py) 与 [未启用的手动workflow草案](https://github.com/gonewx/quadcuber/blob/2dc1fdf866055d4672f63f7fb06df25a7c38abf7/mechanical/experiments/three-way/stock-technic/native-viewer/browser-ci/browser-local.workflow-draft)。该脚本明确保Chromium沙箱，页面context离线；要求真实WebGL2画布、合成像素哈希与相机参数在实际Playwright拖动/滚轮、Chromium CDP模拟单指/双指后改变，同时原生姿态键及构件数不变，拒错动作和红态仍挡得住。没有已获准对此案运行的同仓自托管浏览器runner的证据；白名单草案不是 Activation，也不是测试结果。此脚本不会自动测新B0/B50、45、空载33或新单掌二维图。
- 若后来从同一授权分支跑草案，应使用已批准的、预装真实Chromium（可开沙箱和WebGL2）及Playwright的隔离执行机与完整冻结对象，不需要改变现有生产CI或安装外部东西。现工作区在禁止Git联网的条件下有真实c5835d，缺固定7529f28的同仓ZIP对象；草案默认不显式接本地ZIP副本，直接套到此不全快照还会在预备输入处停。独立 `OPEN-PALM-FROM-GIT` 已验证的同仓精确ZIP副本不等于这个草案已跑过。没有请机主找设备、安装或重新授权。

## 一条本地复验入口（待合规机，不是已跑通过）

```sh
python -B mechanical/experiments/three-way/stock-technic/native-viewer/browser-ci/real-browser-smoke.py \
  --chromium "$QC_REAL_CHROMIUM" \
  --r8 "$VIEWER_NEW/R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html" \
  --palm "$VIEWER_NEW/PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html" \
  --table "$VIEWER_NEW/QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html" \
  --report "$NEW_LOCAL_REPORT"
```

先验三个文件SHA与真实浏览器授权。没有 `--preflight`；该选项只代表条件检查，不能放行。只认同样文件SHA的 `PASS_REAL_CHROMIUM_WEBGL_AND_INPUT`，并保留位置键、像素变化及浏览器版本；移动模拟仍不是客户真手机或实体机器人。
