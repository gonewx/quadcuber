# QuadCuber 三案机构实验

三个模型使用 56 mm 魔方和同一套相机/动作控件。它们是独立数字原型；不会连接、控制或更改实体设备。不要以动画作为装配、带载、碰撞裕量或安全联锁的实物验收。

| 方案 | 查看重点 | 设计边界 |
| --- | --- | --- |
| 四臂 | 托盘承重、先夹后退、单面旋转与整方换姿 | 现有机构是对照；新路径、托盘传动和容差仍要验证 |
| 掌内单手 | 持方与拨层分离、工位手动换位 | 断电小样，尚无持续持方或连续解方证明 |
| 单臂＋转台 | 竖轴分度、翻面落座、扣上两层拧底层 | 转台提供外部支撑，不属于悬空单手 |

## 本地使用

在仓库根目录运行以下命令。需要 Node，以及仓库机械构建所用的 Python、NumPy 和 SciPy；零件网格内嵌，不需要联网下载。

```sh
python -B mechanical/experiments/three-way/four-arm/build.py
python -B mechanical/experiments/three-way/turntable/design.py
node mechanical/experiments/three-way/viewer/build-assets.cjs
node mechanical/experiments/three-way/viewer/build-offline.cjs "$PWD/QuadCuber-3D.html"
```

双击生成的 HTML。鼠标拖动环绕、Shift＋拖动平移、滚轮或双指缩放。用方案标签与动作列表选择检查场景；前后步、播放/暂停和进度条可检查关键姿态。也可在构建资源后直接双击此目录 `index.html`。离线单文件尾部列出 LDraw/Three 资产来源与许可。

## 验证与隔离

- 基线：主线 `7ba85072cd3b19624e94076017a63d0361abd8eb`。提交只应新增 `mechanical/experiments/three-way/`。
- 同一相机界面中，真实零件网格、近似件/代理与缺网格分别统计；工位或力学尚未验证的关键帧应看屏幕提示。方块转层是数字状态，不能证明机械结构能输出相应动作。
- `qa/check-viewer.py` 使用本机 Chromium 和 Playwright 验证交互；可用 `QC_ENTRY=/path/to/QuadCuber-3D.html` 指定离线单文件。

- [四臂设计、零件清单与扫掠结果](four-arm/README.md) · [掌内单手结构与小样判据](in-hand/README.md) · [单臂转台结构、姿态与验收](turntable/README.md)
