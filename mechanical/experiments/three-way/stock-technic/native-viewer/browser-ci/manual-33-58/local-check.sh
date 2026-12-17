#!/bin/sh
# Prepare the exact 33/58 files only. No browser, preview transport, CI or install.
set -eu
if [ "$#" -ne 2 ]; then printf '%s\n' 'usage: local-check.sh --manual|--build-only <approved-local-repo>' >&2; exit 2; fi
case "$1" in
 --manual) [ -t 0 ] || { printf '%s\n' 'HOLD: manual review needs an interactive local terminal; no browser launched.' >&2; exit 3; };;
 --build-only) ;;
 *) printf '%s\n' 'HOLD: unsupported mode; no browser launched.' >&2; exit 3;;
esac
repo=$(CDPATH='' cd -- "$2" && pwd)
viewer="$repo/mechanical/experiments/three-way/stock-technic/native-viewer"
src33="$viewer/empty33-local-preview"
src58="$viewer/opposed-bed58-local-preview"
for src in "$src33" "$src58"; do
 [ -r "$src/build-preview.py" ] && [ -r "$src/build-audit.json" ] ||
  { printf '%s\n' "HOLD: missing exact source-only case: ${src##*/}" >&2; exit 3; }
done
out=$(mktemp -d "${TMPDIR:-/tmp}/quadcuber-33-58.XXXXXX")
cleanup(){ rm -rf -- "$out"; }
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

build_one(){
 python3 -B "$1/build-preview.py" --repo "$repo" --output "$out/$2" > "$out/$2.json"
 cmp "$1/build-audit.json" "$out/$2.json"
}
build_one "$src33" Empty33-LOCAL-HOLD.html
build_one "$src58" Bed58-LOCAL-HOLD.html
(
 cd "$out"
 sha256sum -c - <<'BOUND'
8772d4f2ce548d8259deced0aead16229af40ccf5faa5bd1fbf30332f8b7149f  Empty33-LOCAL-HOLD.html
2eb47bcb5f00480b03628ece24cf05945a6b34b9637f12aca314378986c94f80  Bed58-LOCAL-HOLD.html
BOUND
)
if [ "$1" = --build-only ]; then
 printf '%s\n' 'BUILD_VERIFIED_ONLY; real_browser_status=WAITING; no browser launched; temporary output removed on exit.'
 exit 0
fi
printf '\n两份精确本地文件在同一临时目录（这段脚本不会启动浏览器）：\n  %s\n  %s\n\n' \
 "$out/Empty33-LOCAL-HOLD.html" "$out/Bed58-LOCAL-HOLD.html"
cat <<'NOTE'
保留本终端，使用已批准的本机浏览器通过文件管理器手动打开。不要部署或改变文件、安全设置。
33空盘：等看到原厂几何及 0°；拖动/缩放时仍在 0°；停手再按一次 +22.5°。
        试件转子动、定子和视角不跳；到 +22.5° 后按钮禁用，且没有 D 或后续动作。
58共床：拖动/缩放时原位件与图不变。沿真实销孔逐件高亮到右夹；分别排除 Z−8 和 Z+8，
        单删仍连通且只隐藏对应低横（57件）；全删断开（56件），无路径；取消后恢复。
若画布空白、拖动不实、切步换试件或检查结果不符，请记为未通过。
核完或决定等待后，先关闭两本地页面，再按 Enter 删除临时文件。本脚本不记录人工通过结论。
NOTE
IFS= read -r discard || :
printf '%s\n' 'REAL_BROWSER_RESULT_NOT_RECORDED_BY_SCRIPT; temporary output removed on exit.'
