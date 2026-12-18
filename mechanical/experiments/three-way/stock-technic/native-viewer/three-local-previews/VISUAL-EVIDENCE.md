# 三种局部预览与整机缺证对照（HOLD）

这是现有三个本机预览旁的一张独立说明页。左栏用相对链接打开原来的可拖视角局部预览，右栏统一标注“前置状态 / 当前缺口 / 不允许越过的门”。无模型复制、动画、脚本、服务器、远程 URL 或设备接口。没有嵌入三个预览；在用户本机通过链接打开所选局部页。原 `index.html`、三个原 HTML、几何和控制不变。

在完整的实验分支本地仓库根执行（Python 3、Git；无需网络）：

```sh
v=mechanical/experiments/three-way/stock-technic/native-viewer/three-local-previews
sh "$v/build-all.sh" . ./quadcuber-local-preview
python3 -B "$v/build-evidence-page.py" --repo . --previews ./quadcuber-local-preview
```

若同一目录已有三份准确预览，跳过第一步。用用户本机已获准访问这些文件的浏览器打开 `quadcuber-local-preview/evidence-HOLD.html`。脚本拒绝替换已有同名说明页，拒绝错误版本的预览或证据输入。不要使用受限云浏览器的本机文件通道，也不要上传这些临时产物。

## 证据边界

- 页面只允许从 `b682067` 构建的三个确切 SHA；分别为 5 个 11478 夹头姿态、239 局部的 73 个提销/退让姿态、单掌试片 193 个齿面站。定位不补动作，三个预览均未做实际浏览器交互验收。
- 标注用仓库中已发布的 `THREE-WAY-CHECKPOINT.md` 与 `acceptance-mechanical-review-v1/FIRST-PIECE-WITNESS-HOLD.md`。先接后放与双侧/独立实体限位要求分开写。四臂不等于薄夹头已装回原机，转台开位正锁前 B 不应转，单手中心柱承托不等于双杯已接重。
- A/B 分开读原两份 600 离线轨迹，仅显示数字首步和两种不同的旧 600 名义首阶段。卡片中的旧名义路线摘自 `6355660c9ac522601f246b16bd1cc6e07ef62844` 的 `acceptance-route-debug/REPLAY.md` 六行，固定 blob `f17ad346f5dc40fe16759a6249b20d2483d48ee6`。不展示两套 54 格、完整解序，也不把旧机 600、旧四臂或旧单掌转给新预览。
- v1 双侧/硬限位录用仅审结构、独立身份与完整时间窗；两个乱方数学复演或合成测试不发命令、不写实物贴纸，不是机械通过或自动解方。
- `python3 -B "$v/test-evidence-page.py"` 检查静态链接、错版/坏报告拒绝、A/B 不混和既有文件不覆盖。生成 HTML 或测试通过都不能替 Chromium/WebGL、实物接管或带方动作。

提交建议仅此说明、生成脚本及测试；生成页及任何原模型都留本机。
