# QuadCuber 三案机构实验：从乱方到逐步执行

三个模型使用 56 mm 魔方和同一套相机/动作控件。它们是独立数字原型。先输入 54 格或随机打乱，再由离线两阶段求解器从该方块状态求解；按方案播放机构动作。不使用打乱历史来求解。不会连接、控制或更改实体设备。不要以动画作为装配、带载、碰撞裕量或安全联锁的实物验收。

| 方案 | 查看重点 | 设计边界 |
| --- | --- | --- |
| 四臂 | 优化前/U 形杠杆与优化后/下置双 9L 短臂、分轴的同角度对照；托盘装卸、对臂交接、分层旋转 | R5 加固底盘、原夹头沿用；不能把局部净空当整机无碰撞或动态受力通过 |
| 掌内单手 | 固定腕座、上下套口、正交翻方与掌内反力路径 | 不准借桌面或人工转方；接触或力闭合不足即停止，不直接旋转贴纸冒充完成 |
| 单臂＋转台 | 低杯承托、四连杆翻面、夹紧上两层后只转底层 | 四杆的数字运动学不等于实物夹持、受力和复位；运行条件以方案页面和各案证据为准 |

## 本地使用

在仓库根目录运行以下命令。需要 Node，以及仓库机械构建所用的 Python、NumPy 和 SciPy；零件网格内嵌，不需要联网下载。

```sh
python -B mechanical/experiments/three-way/four-arm/build.py
python -B mechanical/experiments/three-way/turntable/build_complete.py
node mechanical/experiments/three-way/viewer/build-assets.cjs
node mechanical/experiments/three-way/viewer/build-offline.cjs "$PWD/QuadCuber-3D.html"
```

双击生成的 HTML。鼠标拖动环绕、Shift＋拖动平移、滚轮或双指缩放。先用方案标签选择三案，再点「随机打乱」或粘贴依 URFDLB 排列的 54 格；点「求解并准备动作」，再点「执行」或「单步」。四臂的对照入口独立于求解播放。用动作列表检查局部机构；前后步、播放/暂停和进度条可检查关键姿态。也可在构建资源后直接双击此目录 `index.html`。离线单文件尾部列出 LDraw/Three 资产来源与许可。

## 验证与隔离

- 分支 `feat/three-way-end-to-end` 从上版实验 `8cecf468efa26f1181e683948211a01e964843f4` 分出；改动仅限 `mechanical/experiments/three-way/`。不覆盖主线、旧机械设计或上版实验。
- 同一相机界面中，真实零件网格、近似件/代理与缺网格分别统计；工位或力学尚未验证的关键帧应看屏幕提示。方块转层是数字状态，不能证明机械结构能输出相应动作。
- `qa/check-viewer.py` 使用本机 Chromium 和 Playwright 验证交互；`qa/check-full-run.py` 独立复算完整演示记录。两者可用 `QC_ENTRY=/path/to/QuadCuber-3D.html` 指定离线单文件，用 `CHROMIUM` 指定 Chromium 可执行路径。

- [统一端到端验收标准](ACCEPTANCE.md)
- [四臂设计、零件清单与扫掠结果](four-arm/README.md) · [掌内单手结构与小样判据](in-hand/README.md) · [单臂转台结构、姿态与验收](turntable/README.md)
