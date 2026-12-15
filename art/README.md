# Lab pictures

The play page's bench, analyzer monitor, notebook, review report and sticky notes
are rendered with Blender from the scripts in this folder. Every shape is
modelled in code; there are no outside 3D models.

| Script | What it makes |
| --- | --- |
| `textures.py` | Flat textures painted with Pillow: supply labels, gauge dials, notebook pages, cover cloth, report and sticky-note paper. |
| `lib.py` | Shared scene helpers: materials, lathe and box shapes, lighting, camera, rendering. |
| `bench.py` | One bench piece (a gas cylinder per species, the bottle, the flask, the hot plate, the lamp) or the fume-hood backdrop, on a transparent background with its shadow. |
| `desk.py` | The open notebook, the clipped report and the sticky notes, seen from above. |
| `monitor.py` | The lab monitor; the page stretches its bezel around the analyzer app. |
| `render_all.py` | Runs all of the above, cuts the renders into the slices the page uses, compresses them to `frontend/static/img/lab/` and writes their measurements to `frontend/static/js/lab-art.js`. |

## Rendering

```sh
python -m venv .venv && .venv/bin/pip install bpy==5.3.1 Pillow numpy
.venv/bin/python art/render_all.py              # everything, 96 samples
.venv/bin/python art/render_all.py --only flask # one piece
.venv/bin/python art/render_all.py --post-only  # re-cut and re-compress only
```

Raw renders and textures go to `art/build/`, which is not committed. A full run
takes about half an hour on 4 CPU cores. `textures.py` needs the Inter font; set
`INTER_DIR` if it is not in `/usr/share/fonts/opentype/inter`.

Each picture is written as WebP (what the page loads) and as PNG, or JPEG for the
opaque backdrop, as a fallback copy.

## Credits

- **Blender 5.3** (GPL), used through the `bpy` package from PyPI, with Cycles and
  OpenImageDenoise. The renders themselves are this project's own work.
- **Lighting:** the `lab` and `studio` HDRIs in `hdri/` are Poly Haven HDRIs
  (CC0), in the 512 px copies from the npm package `@pmndrs/assets` 1.7.0 (CC0).
- **Fonts painted into textures:** Inter (SIL Open Font License).
- **Fonts on the page**, loaded from Fontsource: Atkinson Hyperlegible (Braille
  Institute), JetBrains Mono, Caveat and Courier Prime, all under the SIL Open
  Font License.
- "Kinetective Supply" and "Kinetective HP-600" on the labels are made-up brands.
