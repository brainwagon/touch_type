#!/usr/bin/env python3
"""Build web/index.html (self-contained) from web/app.template.html.

Inlines the vendored Three.js modules (as source strings imported at runtime
via Blob URLs), web/keyboard_layout.json and web/keyboard.glb (base64) into
the template. The result works when opened directly from file:// -- where
browsers CORS-block external ES module imports and fetch() of local files,
which previously left the 3D viewport entirely black -- as well as served
over HTTP.

Edit web/app.template.html (not the generated web/index.html), then run:

    python3 scripts/build_standalone.py
"""

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"

VENDOR = {
    "three": WEB / "vendor/three.module.js",
    "BufferGeometryUtils": WEB / "vendor/addons/utils/BufferGeometryUtils.js",
    "OrbitControls": WEB / "vendor/addons/controls/OrbitControls.js",
    "RoundedBoxGeometry": WEB / "vendor/addons/geometries/RoundedBoxGeometry.js",
    "RoomEnvironment": WEB / "vendor/addons/environments/RoomEnvironment.js",
    "GLTFLoader": WEB / "vendor/addons/loaders/GLTFLoader.js",
}


def js_string(text: str) -> str:
    """JSON string literal, escaped so it cannot terminate the <script> tag."""
    return json.dumps(text, ensure_ascii=False).replace("</script", "<\\/script")


def main() -> None:
    template = (WEB / "app.template.html").read_text(encoding="utf-8")

    sources = {name: path.read_text(encoding="utf-8") for name, path in VENDOR.items()}
    # As a JS object literal of string literals (JSON-compatible).
    vendor_js = "{\n" + ",\n".join(
        f"{json.dumps(name)}: {js_string(src)}" for name, src in sources.items()
    ) + "\n}"

    layout = (WEB / "keyboard_layout.json").read_text(encoding="utf-8")
    # Re-emit compactly; it is embedded as an object literal, not a string.
    layout_js = json.dumps(json.loads(layout), ensure_ascii=False)
    layout_js = layout_js.replace("</script", "<\\/script")
    glb_b64 = base64.b64encode((WEB / "keyboard.glb").read_bytes()).decode("ascii")

    out = template
    for token, replacement in [
        ("/*__VENDOR_SOURCES__*/", vendor_js),
        ("/*__EMBEDDED_LAYOUT__*/", layout_js),
        ('/*__EMBEDDED_GLB__*/""', js_string(glb_b64)),
    ]:
        assert token in out, f"placeholder {token} not found in template"
        out = out.replace(token, replacement, 1)
    assert "</script" in out  # the real closing tag(s) exist...
    # ...and no vendor source smuggles in an early terminator.
    for name, src in sources.items():
        assert "</script" not in src, f"{name} contains </script"

    dest = WEB / "index.html"
    dest.write_text(out, encoding="utf-8")
    print(f"wrote {dest} ({dest.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
