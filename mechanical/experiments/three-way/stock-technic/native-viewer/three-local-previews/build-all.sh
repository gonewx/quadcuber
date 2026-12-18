#!/bin/sh
# Build licensed, standalone LOCAL HOLD views without a web server.
set -eu
if [ "$#" -ne 2 ]; then
    printf '%s\n' 'Usage: sh build-all.sh <experimental-repo> <new-output-directory>' >&2
    exit 2
fi
repo=$(CDPATH='' cd "$1" && pwd)
output=$2
if [ -e "$output" ] || [ -L "$output" ]; then
    printf '%s\n' 'Output must be a new directory; nothing overwritten.' >&2
    exit 3
fi
folder=$(CDPATH='' cd "$(dirname "$output")" && pwd)
destination="$folder/$(basename "$output")"
scratch=$(mktemp -d "$folder/.quadcuber-local-preview.XXXXXX")
trap '[ -z "${scratch:-}" ] || rm -rf "$scratch"' EXIT
viewer="$repo/mechanical/experiments/three-way/stock-technic/native-viewer"
python3 -B "$viewer/four-arm-11478-local-preview/build-preview.py" --repo "$repo" --output "$scratch/11478-LOCAL-HOLD.html" > "$scratch/four-arm-build.json"
python3 -B "$viewer/orthogonal239-bound-preview/build-guarded.py" --repo "$repo" --output "$scratch/239-bound-HOLD.html" > "$scratch/turntable-build.json"
python3 -B "$viewer/palm-16-24-drive-local-preview/build-preview.py" --repo "$repo" --output "$scratch/Palm-16-24-LOCAL-HOLD.html" > "$scratch/in-hand-build.json"
cat > "$scratch/index.html" <<'HTML'
<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Quadcuber 三种局部模型</title>
<style>body{max-width:44rem;margin:3rem auto;padding:0 1rem;font:18px/1.5 system-ui}a{color:#1948a9}li{margin:.9rem 0}p{color:#444}</style>
<h1>Quadcuber 三种局部模型</h1>
<p><strong>未放行。</strong>以下是同口径的局部 CAD 源预览，不是整机演示。源码/离线矩阵已复跑；真实浏览器和设备尚未验收。没有接通控制，也不能执行完整解方。</p>
<ol>
<li><a href="11478-LOCAL-HOLD.html">四臂薄夹头：五个核过的局部样点</a><br>旧整机仅作独立参照；已知碰撞单独标红。</li>
<li><a href="239-bound-HOLD.html">单臂＋转台：73 个核过的升销和退让位置</a><br>失电保持、夹方及底层转动仍未验证。</li>
<li><a href="Palm-16-24-LOCAL-HOLD.html">真单手：193 个齿轮和齿条样点</a><br>不含已验证的完整掌架、舵机防拔或持方动作。</li>
</ol></html>
HTML
if [ -e "$destination" ] || [ -L "$destination" ]; then
    printf '%s\n' 'Output appeared during build; nothing overwritten.' >&2
    exit 3
fi
mv -T -n "$scratch" "$destination"
if [ -d "$scratch" ]; then
    printf '%s\n' 'Output appeared during publication; nothing overwritten.' >&2
    exit 3
fi
scratch=
printf '%s\n' "$destination/index.html"
