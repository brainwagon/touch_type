# Handoff — TouchType 3D black-screen fix

Date: 2026-12-09
Status: Fixed and verified (headless Chrome, both `file://` and HTTP).

## Symptom

Opening `web/index.html` directly showed a completely black 3D viewport —
no hands, no keyboard (the sidebar/UI still rendered).

## Root cause

The page loaded everything at runtime from sibling files:

- ES-module imports via importmap (`three`, OrbitControls, GLTFLoader, …)
- `fetch('./keyboard_layout.json')`
- `GLTFLoader.load('./keyboard.glb')`

Browsers CORS-block external ES modules and `fetch()` from `file://` pages,
so on a double-clicked page the module never booted. The existing `#err`
overlay did not fire for that failure mode, so the viewport stayed silently
black. Served over HTTP (`python3 -m http.server`), it worked fine —
confirmed by screenshot before fixing.

## Fix: make `web/index.html` self-contained

`web/index.html` is now a **generated** file (1.75 MB) built by the new
`scripts/build_standalone.py` from the new source template
`web/app.template.html`. The build inlines:

- Vendored Three.js r160 + addons (`web/vendor/**`, incl.
  `addons/utils/BufferGeometryUtils.js` which GLTFLoader needs) as source
  strings, imported at runtime via **Blob URLs** — each keeps its own module
  scope (plain concatenation was rejected: `_ray` / `_identityMatrix`
  collide across files). The template rewrites `from 'three'` (and
  `../utils/BufferGeometryUtils.js` for GLTFLoader) to the blob URLs.
- `web/keyboard_layout.json` as an embedded object literal.
- `web/keyboard.glb` as base64, decoded with `atob()` and loaded via
  `GLTFLoader.parse(buffer, '', …)` instead of `.load(url)`.

Also changed in the template (and thus the generated page):

- Importmap and static imports removed; dynamic `await import(blobURL)`.
- A classic-script watchdog: 15 s boot timeout plus `error` /
  `unhandledrejection` handlers call `window.__ttShowErr()`, which shows the
  (now opaque, higher-contrast) `#err` overlay instead of a black screen.
  The module clears it via `window.__ttBooted = true` right before `tick()`.
- `#err` overlay text updated (page is self-contained; mentions WebGL).

## Files changed/added

| File | Change |
|---|---|
| `web/app.template.html` | **New** — the editable app source (was `web/index.html`) |
| `web/index.html` | **Generated** — do not hand-edit; rebuild instead |
| `scripts/build_standalone.py` | **New** — template + vendor + layout + GLB → `index.html` |
| `README.md` | Run instructions + repo-layout section updated |

## Rebuild (after any template/vendor/layout/GLB change)

```sh
python3 scripts/build_standalone.py
# wrote web/index.html (1.75 MB)
```

The build asserts the placeholders (`/*__VENDOR_SOURCES__*/`,
`/*__EMBEDDED_LAYOUT__*/`, `/*__EMBEDDED_GLB__*/""`) exist in the template
and that no vendor source contains `</script`.

## Verification performed

Headless Chrome (`/Applications/Google Chrome.app/…/Google Chrome
--headless=new --use-angle=swiftshader --enable-unsafe-swiftshader
--window-size=1400,900 --virtual-time-budget=10000 --screenshot=…`):

1. Before fix, `file://…/web/index.html` → black viewport (reproduced).
   HTTP → rendered correctly.
2. After fix, `file://…/web/index.html` → hands + keyboard render.
3. After fix, `file://…?autoplay=1&t=2000` → typing progresses
   ("The quic…", 12 chars, HUD "now typing R · left index").
4. After fix, `http://127.0.0.1:8765/index.html?autoplay=1&cam=typist&t=3200&wpm=90`
   → renders, 25 chars typed, HUD key S. (Test HTTP server on port 8765 was
   started for this and killed afterwards.)

Bug caught during the fix: placeholders initially left a trailing `{}`
(`const X = {...}{};`) causing a SyntaxError — the watchdog correctly surfaced
it as an overlay instead of black. Fixed by dropping the trailing `{}` in the
template.

## Caveats / notes for the next person

- **Edit `web/app.template.html`, never `web/index.html`** — rebuild after.
- `web/vendor/`, `web/keyboard.glb`, `web/keyboard_layout.json` are still
  needed as build inputs (and by `scripts/generate_keyboard.py`); don't
  delete them even though the generated page no longer fetches them.
- The generated page is ~1.75 MB; that's expected (Three.js inlined).
- Node in this environment is broken (`libllhttp` dylib load failure), so
  verification used headless Chrome + Python only. No npm step is required.

## Suggested next steps (optional, not done)

- Eyeball the scene in a real (non-headless) browser via double-click and via
  `python3 -m http.server 8000 --directory web`.
- Consider committing `HANDOFF.md` + the new build script/template alongside
  the fix; repo is currently not a git checkout (`Is directory a git repo: no`).
- If bundling is ever unwanted again, the pre-fix sources are recoverable by
  reverting to external imports/fetch — but that reintroduces the `file://`
  black screen.
