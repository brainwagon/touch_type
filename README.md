# TouchType 3D

A 3D scene of two procedural human hands typing, in realistic touch-typing
style, on a **standard 101-key PC keyboard generated with the `forma` CLI**
(0.4.5). The hands position over the home row (ASDF / JKL;),
each finger strikes its assigned keys and returns home, thumbs take the
spacebar, and opposite-hand shifts handle capitals and symbols — all driven
by whatever script you paste in.

![forma preview of the generated keyboard](work/keyboard_preview.png)

## Run it

Just open `web/index.html` in a browser (double-click works), or serve it:

```sh
python3 -m http.server 8000 --directory web
# open http://localhost:8000
```

`web/index.html` is self-contained: `scripts/build_standalone.py` inlines the
vendored Three.js modules (`web/vendor/`, imported at runtime via Blob URLs),
`keyboard_layout.json` and `keyboard.glb` (base64) into it. This matters
because browsers CORS-block external ES-module imports and `fetch()` from
`file://` pages — loading those files at runtime from a double-clicked page
left the 3D viewport entirely black. Edit `web/app.template.html` instead of
the generated `index.html`, then rebuild:

```sh
python3 scripts/build_standalone.py
```

No network or npm needed. Node is not required.

Pushing to `main` also deploys `web/` to GitHub Pages via
`.github/workflows/pages.yml` (the published URL is shown under the repo's
Pages settings).

## Regenerating the keyboard (forma)

`scripts/generate_keyboard.py` is the single source of truth for the layout
and drives the `forma` CLI:

```sh
python3 scripts/generate_keyboard.py
```

It writes `keyboard.forma` (a forma program, mm units), exports
`web/keyboard.glb` via `forma eval --scene`, renders `work/keyboard_preview.png`,
and emits `web/keyboard_layout.json` (key centres, sizes, finger assignments)
for the web app. The script asserts the layout has exactly **101 keys** and
that the exported GLB contains 101 individually named keycap nodes
(`KeyA`, `Space`, `Numpad0`, …), which the app animates one by one.

Because `web/index.html` embeds the GLB and layout, rebuild the standalone
page afterwards or the app will keep showing the old keyboard:

```sh
python3 scripts/build_standalone.py
```

Layout: classic 101-key ANSI (IBM Model M style — no Win/Menu keys),
19.05 mm pitch, main block + navigation cluster + numpad, two tall numpad
keys, 7u spacebar, status LEDs and a cable stub. Keycaps are
`inst()`-ed bevelled boxes with per-class materials (alphas / modifiers /
red Esc / blue Enter).

## How the typing works

- **Script → strokes.** Each character is mapped to a key and finger using
  standard touch-typing assignments; capitals/symbols add an opposite-hand
  Shift stroke. A timeline is scheduled at the chosen WPM with per-keystroke
  timing jitter, punctuation pauses, and faster same-finger repeats.
- **Strokes → motion.** For every keystroke the active finger travels to a
  hover point over the target key, strikes down (the keycap itself depresses
  ~2.6 mm, with a synthesized WebAudio keyclick), then releases back toward
  home. The whole hand leans/rolls part-way toward far reaches, the other
  fingers stay parked over their home keys, and idle fingers have a small
  organic drift. Space alternates between thumbs.
- **Hands.** Raymarched signed-distance-field models: each hand is a
  bounding box whose shader sphere-traces a smooth-union SDF (rounded-box
  palm, knuckle bar, thumb mound, tapered-capsule finger segments, wrist,
  forearm, cuff and sleeve, with nail primitives coloured separately). Joint
  positions come from the per-finger planar IK solver (segment angles in the
  finger's flexion plane, solved exactly) and are streamed to the shader as
  uniforms every frame; the equivalent capsule meshes remain as invisible
  shadow proxies. The hands sit behind/above the home row far enough that
  the knuckle-to-key chord is ~0.8 of full finger length, so fingers arch
  naturally over the keys instead of folding back.

## Controls

- **Type / Pause, Restart, Loop**, speed slider (15–160 WPM).
- **Cameras:** Overview, Top, Typist (over-the-shoulder), Macro follow
  (tracks the active key). Drag to orbit, scroll to zoom.
- **Click any keycap** in 3D to press it (it types its character; Backspace
  deletes from the script).
- Toggles for the synthesized keyclick sound and the keycap labels.
- Live readout of the current key/finger, typed output pane, progress bar,
  and a live WPM estimate.

Deep-link params: `?autoplay=1&cam=macro&wpm=90&t=3200` (seek to 3.2 s).

## Layout of the repo

```
keyboard.forma              generated forma program (mm)
scripts/generate_keyboard.py  layout definition + forma export + GLB verification
scripts/build_standalone.py builds web/index.html from web/app.template.html
web/app.template.html       the app source (scene, hands, IK, scheduler, UI)
web/index.html              generated self-contained app (works from file://)
web/keyboard.glb            forma-exported keyboard (scene, 101 keycap nodes)
web/keyboard_layout.json    layout data consumed by the app
web/vendor/                 vendored three@0.160.0 modules (build inputs)
work/keyboard_preview.png   forma render of the keyboard
.github/workflows/pages.yml GitHub Pages deployment of web/ on push to main
HANDOFF.md                  notes on the file:// black-screen fix (standalone build)
```
