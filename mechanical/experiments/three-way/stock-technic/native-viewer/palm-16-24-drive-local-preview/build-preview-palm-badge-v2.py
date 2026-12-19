#!/usr/bin/env python3
"""Opt-in badge-v2 candidate. The original palm builder and default output stay unchanged."""
import hashlib
import sys
from pathlib import Path

SOURCE_SHA256 = "20d4a4bf5bbfc861063589ccefa3da44e8ea5e5dea60fb746bf605c20dad054c"
LEGACY_HTML_SHA256 = "6680c8621f8a6677a3fd5a7cd3f0eab75ee21dd2c121483162a83cd929bae877"
V2_HTML_SHA256 = "01f70a30562d62b1b1b51eddbeb4978babf7a1e314a466656c4c89e00c6ecc33"
BEFORE = '<span class="hold">HOLD · 不带轴承与掌架</span>'.encode()
AFTER = '<span id="status-badge" class="hold">HOLD · 不带轴承与掌架</span>'.encode()

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def checked_badge(page):
    if digest(page) != LEGACY_HTML_SHA256 or page.count(BEFORE) != 1 or AFTER in page:
        raise ValueError("legacy palm HTML differs; refusing badge-v2")
    updated = page.replace(BEFORE, AFTER, 1)
    if digest(updated) != V2_HTML_SHA256:
        raise ValueError("badge-v2 output pin mismatch")
    return updated

def load_canonical(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("legacy builder is not a regular local file")
    content = path.read_bytes()
    if digest(content) != SOURCE_SHA256:
        raise ValueError("legacy builder source pin mismatch")
    scope = {"__name__": "locked_legacy_palm", "__file__": str(path)}
    exec(compile(content, str(path), "exec"), scope)
    return scope

def v2_main(scope):
    original_render = scope["render"]
    scope["render"] = lambda data, src: checked_badge(original_render(data, src))
    try:
        return scope["main"]()
    finally:
        scope["render"] = original_render

def main():
    try:
        path = Path(__file__).resolve().with_name("build-preview.py")
        return v2_main(load_canonical(path))
    except (OSError, ValueError) as exc:
        print("HOLD: " + str(exc), file=sys.stderr)
        return 3

if __name__ == "__main__":
    sys.exit(main())
