# 600 离线轨迹审阅 · 技术预览，浏览器待验

**HOLD，实机贴纸提交0。** 这个单文件是名义轨迹的审阅器，不是原厂整机3D、求解运行画面、装置或遥控入口。没有进而声称夹持、传力、连续净空或实机解方。本预览不改变原3D入口和源日志。页面重新打开时不需要后端、账号、CDN或第三方网页，不上传任何文件。

本地保存 `600-offline-trace-review.html` 后，用支持 WebCrypto 和 DecompressionStream 的浏览器打开。选 A/B、数学第几步、该步的具体动作，拖滑块或拖轴曲线查看**某个原样点**，也可用首／末／前／后。曲线线段仅把已记录的点相连，不生成额外帧，也不是真实秒数。左侧54格仅在底层段末帧显示对应的**数学预测**，整方朝向单独用四元数、朝下的逻辑面与方心坐标表示。右侧是原日志的机构名义轴值，特别是左右 q 不是实体读回。HOLD、实机0、当前证据范围和缺证原因在主画面一直可见。当前600底层D的已知硬碰也单列，不从数字轨迹借放行。

## 来源与复现

源是已提交的 `9b1bc6115f4940d5227bad8dd282f9b5c32c9e27` `mechanical/experiments/three-way/stock-technic/turntable/offline-trace/evidence/` 的两份 `legal-*.trace.json.gz`。压缩字节本身未改动，构建与打开时均按各自固定SHA校验。只解包当前所选例；切换时放下旧解析对象。HTML约4.59MB，单文件本地使用。所有资料和生成物不依赖浏览器缓存。工具只读原证，最终源码和预览留在独立目录，不改仓或发布到站点。

```sh
# 如果将源码放在 turntable/trace-review/，该路径指向相邻冻结源；也可用固定commit的独立提取。
E=../offline-trace/evidence
python -B pack_trace_review.py "$E"
QC_TRACE_EVIDENCE="$E" python -B -m unittest -v test_pack_trace_review
node verify_trace_node_dom.cjs 600-offline-trace-review.html "$E"
# 真浏览器未通过的复跑入口：需装好的本地Chromium和Playwright，仍关闭网络。
CHROMIUM_BIN=/path/to/existing/chromium python -B smoke_trace_review.py "$E"
```

## 验证范围

- **已核**：四项封包回归、两份gzip精确字节及SHA；HTML无外部脚本，CSP拒绝网络连接。Node执行交付物中的同一段JS，使用真实解压和哈希、合成DOM验证样本切换、段选择、首末帧、步进、拖轴、预测层只在末帧改变、整方朝向变化不改变54格，且篡改源被拒。Node中发起fetch尝试为0；计时只是Node，不代表用户浏览器性能或独立设备读回。
- **未核**：真实 Chromium 排版、触屏、网络面板及出图。此机的 Chromium 启动器找不到其程序，进程未进页面；云浏览器策略拒绝 `file://` 本地导航。没有改用HTTP托管、上传或者开启外站。`browser-qa-status.json` 标为 BLOCKED，`smoke_trace_review.py` 保留独立真实测试计划。UI交互尚未在实际浏览器验收。
