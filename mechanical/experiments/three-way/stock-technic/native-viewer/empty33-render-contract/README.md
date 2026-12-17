# 95658 空盘单击：渲染读回合同（源码候选，未接真实页面）

**HOLD：入仓基线没有 33 件空盘的浏览器页面、专用下一点按钮、具名实时槽位或 `qcEmpty33Witness()`。** 此候选仅供源码复跑与未来接线，不能从静态鉴权、CPU测试或旧50页面推定真实 WebGL、点击、物理空拨、D 层或整机求解。现有 viewer、CI、权限和候选 HTML 不改。

## 从同版真源到绘制，只走这条线

- 依赖 [同批五站源](../../turntable/direct-95658-fourface/empty33-five-stations/README.md) 的 `actual-five-source.json`，SHA-256 `d7989f03f9650d1d7e4929cf408cd39d2ef1bef434147198f1e64bf6591d5a5c`，不可由旧50/45补全。[五站的 `trial.py:36–46`](../../turntable/direct-95658-fourface/empty33-five-stations/trial.py#L36-L46) 已从同仓原厂 MPD 使用验证闭包，**第45行**将原95658正确拆成具原身份的 `99550c01-case` / `99617c01-rotor` 两真根；[`55–63`](../../turntable/direct-95658-fourface/empty33-five-stations/trial.py#L55-L63) 计算0和 +22.5°的全34个原生摆位行（33件）。后续独立试件构建只复用这两个已经验过的取源点和两个摆位，保留ID→真原生行，不修改锁定根/形状或原端点计算；当前 JSON 是数值与身份的独立预期，并不提供浏览器位姿或证明画过。
- 入仓基线 `e3bf60bb4697da9f94f4d6e8c1f81481092e8da2` 的 [`native_geometry.py:64–80`](../local-action-source/source/common/native_geometry.py#L64-L80) 对根保留实例变换，但桶只由形状和颜色分组，源 ID 不保留；原95658若作为一个 DAT 会在片内烘焙，不能由色槽反推两个轴体。未来只在新的 **33 独立入口** 让 build sidecar 将每个源根 ID 对到全部实际（形状、颜色、槽序），不改原 `indexed.groups` 输出。原 [`palm/viewer.js:79`](../local-action-source/source/palm/viewer.js#L79) 的 `setMatrixAt` 是最小可复用的**渲染**接点：在专用入口拿到它正写入的 `{mesh,index}`，捕获上述两根真实的每个槽（不复制目标数组）。保原坐标转换，LDU→mm 只转世界矩阵的平移，投影不转。
- `render-tap.js` [提供](render-tap.js) `createEmpty33RenderTap(THREE).render(...)/readFrame()/invalidate()`。专用入口首次上传前安装，以它调用现有的真正 `renderer.render` 并在同一上下文的完整上传、相配绘制回调里取实际 `mesh.matrixWorld × mesh.getMatrixAt(index)`。读回还包含绘制用的相机/投影、试件根、viewport及三角数；丢上下文、不可用槽、部分上传、没真正画到或缓冲与上传不符均无读回。颜色各槽必须同矩阵，不许只取其中一个。帧成功后才用提交状态标记签名和点击序号；`window.qcEmpty33Witness=()=>tap.readFrame()` 是未来新入口唯一对外冻结快照。旧页通用 [`draw()/fit()`](../local-action-source/source/palm/viewer.js#L87-L110) 会换根/相机，不得当这个试件的下一点处理。
- `contract.py` [消费](contract.py) 这个同名 schema 的独立观察结果，不读取应用目标矩阵。只准一次真实的 0→+22.5°（模型局部 +Y）；正确次序下绘制帧递增、相机/试件根/定子均不动，转子相对定子的矩阵对上五站源签序。另一试件键、同源反签路或跳到 +45°分别显式拒绝，不能提交；为让当前读回契约看到拒绝元数据，未来页面在旧槽不变时重画原帧，不能改视角或写下一位姿。须由真正按钮 click、实际 WebGL 画布与新页面固定 SHA 才能运行正验。其余三枚固定根只保源哈希，没逐件接到本tap；临时相机观察、固定哈希、上传回调都不等同像素可见性或实物。

## 仅仓内源码的最短复跑

从拥有已批准完全本地 Git 对象的仓根、在五站源同批放入之后执行（已有 Git、Node、Python 3、sha256sum 即可）：

```sh
sh mechanical/experiments/three-way/stock-technic/native-viewer/empty33-render-contract/verify.sh .
```

未入仓的审阅版可将此目录和五站目录按上述路径放在同一候选树；`verify.sh <授权的本地Quadcuber Git仓根>` 使用该 Git 只读提取缓存无关的固定 CPU 库对象，五站 JSON 和现有旧页 `table-markup.template` 仍从同一候选树的相对路径取。缺任何固定输入即失败，不联网、不生成网格/页面。Node 使用 [同仓 c5835d](https://github.com/gonewx/quadcuber/blob/c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f/web/native-presentation.json) 已存在 MIT Three 源的 Git blob `9ec0a92e8c4c2cb4ba015833b5bf118ddffd7a79`，其 CPU 段 SHA-256 `36b53a930fab4195af2e0c38ef8e0e8d6df72cbad91319d24632af9d9abb7986` 与原冻结旧50页面中的同段完全一致；不复制库二进制、原厂资产或旧HTML。

预期是**原有**3组 Node CPU适配器测试、4组 Python `unittest` 判据/拒收测试，不新增渲染模拟。默认无任何浏览器或HTML依赖：旧50仅用仓内冻结标记模板证明当前没按钮/读回；这不是实际页面行为。可选 `QC33_EXISTING_LEGACY_HTML` 指向已经授权并存在的旧50精确 HTML（SHA-256 `542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c`）时，同组测试再跑一遍真实旧文件的静态防混门：`HOLD_UNSUPPORTED_EMPTY33_WITNESS`、退出3，未启动浏览器。试件将来的实际正验需要**另外**获批的同版独立页面、具名真实消费矩阵、严格意图处理和本机安装的合法离线 Chromium；此方案不获取或变更任何浏览器权限。
