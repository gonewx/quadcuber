# 本机 Chromium 三页验收（HOLD，不是已通过）

这是一条待在用户自己具有本机文件读取权限的 Linux 上执行的验收命令。它只认实验分支 `b682067` 的 [统一构建](README.md) 生成的三份确切 HTML；不使用受限云浏览器的本地文件入口，不上传、部署、启动服务器、改浏览器安全设置或安装浏览器。不带 HTML、网格、截图或第三方代码；原厂依赖及许可仍由各原始构建核对。

**条件：**用户机器已有可运行的 Linux Chromium/Google Chrome，当前 Python 已有 Playwright（不运行安装器），系统 Chromium 能以正常 sandbox 启动，环境支持 WebGL 2。请在该用户机器上断外网执行；脚本另用 Playwright 离线上下文、禁止 service worker、拦截并检查页面网络企图。报告中的网络计数只针对页面活动，不是操作系统流量审计。不得为了让测试通过而放开 sandbox、安全策略或本地文件权限。

从包含冻结历史对象的仓库根目录执行；选择一个新的本地输出目录：

```sh
v=mechanical/experiments/three-way/stock-technic/native-viewer/three-local-previews
sh "$v/build-all.sh" . ./quadcuber-local-preview
python3 -B "$v/chromium-smoke.py" --previews ./quadcuber-local-preview --chromium /usr/bin/chromium
```

退出 `0` 只表示三个同版页面都实际完成 Chromium/WebGL 和鼠标验收。坏图、缺浏览器或许可/沙箱/WebGL受限返回非零，不得用旧 SHA 或 DOM/Three CPU 结果代填。可选 `--preflight` 只检查文件和安装条件，其退出码也非零（即使条件齐全）。程序读取并校验三个 SHA，以仅当前用户可访问的临时本地副本运行独立浏览器，退出后清理副本。JSON 打印到标准输出，仅留 SHA、状态和坐标，不写截图。可用 `python3 -B "$v/test-chromium-preflight.py"` 复跑单元拒绝门；那不是浏览器验收。

| 页面 | 真实浏览器应检验 | 始终禁止 |
| --- | --- | --- |
| 11478 | 两窗各独立拖动和滚轮，核 5 个同版具体姿态、红色拒绝、56 mm 数字方与历史参考切换互不影响；错版本选项为负例 | 实物夹紧/承载、带方转层、整机复原 |
| 239 | 原生提销/退让共 73 CAD 站，真实前进点击逐站匹配源和相机固定，首/末保护，末站后回退；像素比较为 0/32/72 站 | A 同步、开位/失电保持、夹方/转 D 层、整机复原 |
| 16/16+24 | 两窗独立拖/缩，193 CAD 齿面站逐站匹配同版签名，首末保护，红色轴孔和 q24 独立参考都不带动左窗 | Geekservo 实物输入/保持、四柱撤离/掌内持方、转层/翻转、整机复原 |

检查使用真实 Chromium 鼠标事件、WebGL2 上下文和绘制三角面、画布合成像素及同一版页面发布的姿态键。转台页面另在每次正常提交内部核真实实例矩阵；另两页有独立早期 CPU 源核，像素 smoke 不是逐网格坐标回读。陌生 select 键使用单独的合成坏输入负例，不计作真实鼠标/姿态。即使真浏览器都通过，也不是触屏设备、实体负载、硬件锁止或完整解方的验收。

本云机已实际重建并验证三份输入 SHA；`/usr/bin/chromium --version` 退出 127，脚本退出 3、未启动浏览器，**暂无实际 WebGL、鼠标拖/缩或现场像素证据**。
