# HOLD：33、58、193 本机预览的静态初始标志

独立、可选的源码入口。先按既有入口精确重建 33 空盘、58 共床、193 正交退让，核对各原构建脚本与 HTML SHA，再只在顶部画布的空 HOLD badge 加上 **HOLD · 局部预览，未放行**。即使 JS 未启动也有这行提示。初始动作按钮、试件切换和图删输入仍禁用，原有的相机控制源码不改。

删除新增的这一段文字后，整个文件必须与固定旧文件逐字相等。因此原 CSS/材料着色、初始 DOM 禁用码、源网格及姿态、全部脚本、错入口拒绝和原设备范围一律不变。不会开浏览器、安全例外、联网、加视频或提交旧预览新 SHA；老精确 SHA 依然可独立复验。这里的空盘和退让不等于 D、A、带载或整机。

同仓固定源码和 Git 对象齐全时（包括三个已批准的原局部页面源码）：

    p=mechanical/experiments/three-way/stock-technic/native-viewer/browser-ci/static-hold-33-58-193
    sh "$p/verify.sh" .

仅验证新 SHA、静态 HOLD/禁用、逆向字节等同和旧33合同，不产生持续 HTML。若已有已授权本机浏览器，可为人工复验生成到独立临时目录：

    tmp=$(mktemp -d)
    python3 -B "$p/build-with-static-hold.py" --repo . --output "$tmp/local-only"

在本机文件管理器打开上述新目录内精确 HTML，闭页后清理临时目录；不部署、不改安全策略。浏览器实测仍待验，本目录也不包含生成的 HTML、原厂整套网格或许可证不清的模型。新旧 SHA 在 build-audit.json，勿把新版引用冒充旧浏览器合同已跑。
