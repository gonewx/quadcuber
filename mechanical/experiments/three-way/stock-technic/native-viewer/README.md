# Quadcuber · 原厂三案离线审阅器

**直接使用：**打开仓库的 [QuadCuber-offline.html](QuadCuber-offline.html)，点 GitHub 的 **Download raw file（下载原始文件）**，在本地浏览器打开。GitHub 文件预览本身不会执行这个 3D 页面。扩充版为 `33b5698b55236b6bda82b316827951fffe58617f7f018832b264c09aaaaa1392`（SHA-256）。[原版 Chromium 控件测试](qa/chromium-offline.json)及[本次新增帧 WebGL 测试](qa/chromium-extra.json)见档，均关闭外网，不是手机真机或硬件测试。

浏览器仅渲染冻结 MPD 的原生几何、相机和离散型号/姿态。**HOLD**，不是实体装配发布、连续动作、可操作的硬件驱动或解方工具。直接双击生成的 HTML，文件可单独拷贝，不需要服务端或互联网。桌面拖动/滚轮，手机单指旋转/双指缩放；相机预设与 MPD 导出也不联网。

## 断电检视候选 · 新增六个样点

- [QuadCuber-offline-inspection.html](QuadCuber-offline-inspection.html) 为独立检视版；下载原始文件并本地打开。[原版](QuadCuber-offline.html) 保留，不替换。此页不接设备、不允许放方、不控制步进或求解，无姿态插值与自动播放。
- **四臂 OUT8（762686e）**保留四个原生根：四翼裸支承1021、前向开口确有硬碰1033、后向全伸够不到1035、单脚缩回核数1019。两幅负例独立标红；半透明56 mm理想方使用原MPD六面量具几何，不是采购件、实物、持方或合格证明。四帧不是动作序列，不能替换 G24 R2。
- **转台600（2ab1e37）**只有一个原生姿态。历史MPD文件名含572但实际600件；两台EV3有CAD实体，真实Geekservo外壳/四耳/线束/轴仍未量测或纳模；四个独立端点、32项未测。未包含N4自动防坠；N−1仍不放行。无方、断电首验。
- **单掌472（f93fc76）**只有现检视低挡的一帧：机械清单472，原生几何根471。中央托柱保留，胶带未画；外门外侧32123a缺失时门可以退出，断电维修静态，**全转已拒**：−25°门外32123a碰右EV3原架104竖梁，−60°外门碰104横梁（单帧不是上述碰撞位）。
- [新增 Chromium QA](qa/chromium-inspection.json)、[原入口回归](qa/chromium-inspection-regression.json)、[新模型源校验](qa/source-inspection.json)：桌面和390×844手机视窗的实际 Chromium WebGL，各测试6帧；鼠标拖动/滚轮和单指拖动/双指缩放、负例提示、切姿、兼验导出真实MPD。手机是触控模拟，不是用户手机或Safari。导出是对应姿态的自包含MPD，保留本地部件几何及署名；不添加模型中没有的物料、姿态或动作。

## 原版数字范围

- 四机械臂：R8 已记录的 0/24.4/48.8 mm 三个原厂位置；G24 R2 原图两装态，记 **db028ed** 的端面零余量，不当可搭／夹持证明。
- 单臂＋转台：以 **b393087** 的551件Z向止退原模为主。它只有一个冻结稳态，禁止插值。旧490用了不允许的全圆孔薄梁32017，本版无该开关。新增 **e084542** 合规494十字薄梁的3真实站。
- 单掌 X：以 **b393087** 的428件无带角挡为主。浏览器按其原图显示427个顶级几何根，实体清单采用EV3壳/轴拆分合计428。保留原上偏图和基于原审计极值准确重放的零位、欠位；原MPD不含理想魔方，负例用标注而非合成图标掩盖风险。

## 在仓库检出复作

保留些许小型模块、原始模型复用入口和末端数据哈希；构建不会安装或下载运行依赖。原模型可整理在本目录的 input/，文件名按 manifest.json。R8/G24/551/428的未加工MPD分别从同一项目冻版署名路径复制；428的两份新增审计行由下列步骤生成亦可。版权/许可仍见原生文件头和嵌入的旧Three许可证。完整入口不依赖求解器、任意MPD下载插件或外部CDN。

    python -B -m unittest -v test_build test_native_geometry
    python -B build.py --repo /absolute/path/to/quadcuber --models input --output QuadCuber-3D-HOLD.html

如需重导428已有审计行，提供原始网络无关的DOM几何模型同一份缓存，按精确审计行导出：

    python -B palm_samples.py --repo /absolute/path/to/quadcuber --model-cache /path/to/frozen-428-input.json --output input

构建期需要 NumPy，把原生 type 3/4 三角面和 type 1 变换离线编译为分类实例；保留模型材料继承和镜像。浏览器不使用会逐件膨胀的 LDrawLoader 解析运行站，复用旧许可证 Three.js 和 OrbitControls；原始 MPD 几何、署名和输入哈希仍在单页中。未渲染 type 2/5 装饰边线。

浏览器测试依赖已安装的 Playwright＋Chromium。其中 mobile 是真实Chromium图形渲染下的手机几何与触控模拟，不冒称测过用户手机或 Safari：

    CHROMIUM_BIN=/path/to/chrome-headless-shell python -B smoke.py QuadCuber-3D-HOLD.html

每份源MPD建立闭合依赖图，任何未嵌入件、图循环或件数不匹配即停，绝不允许在线补件。颜色使用既有LDraw颜色配置；渲染根与原厂实例数在界面并列。源码渲染只规范关键字大小写、文件路径分隔和分块顺序，保留原始几何与许可证。导出的是已打开姿态的自包含MPD副本。


### 从仓库收集输入（不下载第三方件）

从当前 `native-viewer/` 目录运行，下列文件都是同一新分支已存模型。两份审计重放放在 `input/`，其余无需在子目录重复存档。

```sh
mkdir -p input
cp ../four-arm/wing-r8/evidence/twin-8184-r8-four-physical-mounts-four-*.mpd input/
cp ../four-arm/recovery/s1-g24-r2-bare-two-poses.mpd ../four-arm/recovery/out8/s1-g24-rk-out8-mounted-trials.mpd input/
cp ../turntable/correction/geekservo-fit/z-lock/oem-servo-zlock-study.mpd input/
cp ../turntable/gearless/stock-cross-ended/rocker-servo-stock-cross-ended-q*.mpd input/
cp ../in-hand/five-x-heel-short-stop-inspection.mpd ../in-hand/five-x-heel-centre-spine-inspection.mpd input/
cp ../turntable/correction/geekservo-fit/combined-preload/drive-end-n2/572-four-point-preload-trial.mpd input/
cp ../in-hand/five-x-level-shoe-stock-outboard-inspection.mpd input/
python -B -m unittest -v test_build test_native_geometry test_candidate
python -B build.py --repo "$(git rev-parse --show-toplevel)" --models input --output /tmp/QuadCuber-offline-inspection.html
CHROMIUM_BIN=/path/to/chrome-headless-shell python -B smoke_inspection.py /tmp/QuadCuber-offline-inspection.html --output /tmp/chromium-inspection.json
```
