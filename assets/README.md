# Profile artwork and logos

## Typing introduction

`intro-typing.svg` shows **Hi, I'm Chandan** in a 7.5-second loop. It opens on the completed line and holds it for 2.7 seconds, then deletes and retypes it. The text, reveal boundary, and cursor share a fixed 20-pixel character grid. The cursor stays visible during typing/deletion and blinks only during the pause. There are two copies: `intro-typing.svg` has dark text for light themes and `intro-typing-dark.svg` has light text for dark themes. The README's `<picture>` element picks one by GitHub theme; a color-scheme query inside the SVG would follow the operating system instead, which leaves pale text on GitHub's light theme when the computer is in dark mode. Both show the complete line for reduced motion and use no external service.

## Record rack

`record-rack.svg` is the supplied 832 × 500 animated turntable illustration shown below the README's featured-projects table. A hand plays records for G.U.A.R.D., Shiksha AI, Standing vs Walking (labelled STAND VS WALK), and SupplyChain-Router (labelled SC-ROUTER) in a 72-second sequence, with a typed introduction for each project. Its own reduced-motion styles show a static presentation. The SVG is used directly.

## Raster scene assets

Each GIF has a matching `<name>-static.png` for reduced-motion viewing. These raster scenes use **120 ms per frame** (the solar system uses 140 ms, for calmer orbits), two-times nearest-neighbor enlargement, and integer animation cycles. The reef assets below are archived; the README now displays the record rack instead.

| Asset | Dimensions | Frames | Loop | Palette samples / colors | GIF KiB | Static PNG KiB |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| `sunset-cover.gif` (light mode) | 832 × 192 | 120 | 14.4 s | 4 / 128 | 294.93 | 7.00 |
| `sunset-cover-night.gif` (dark mode) | 832 × 192 | 120 | 14.4 s | 4 / 128 | 294.94 | 6.70 |
| `solar-system.gif` | 832 × 380 | 360 | 50.4 s | 4 / 128 | 1237.39 | 9.93 |
| `project-aquarium.gif` | 832 × 416 | 240 | 28.8 s | 16 / 192 | 2031.69 | 23.67 |

Sizes use 1 KiB = 1024 bytes. All GIFs fit the 2 MiB / 2048 KiB per-file budget; the reef has 16.31 KiB of headroom. Rebuilding after future art edits may change these sizes.

### Sunset cover

Orange clouds with depth-dependent drift, six-cycle reflection ripples, five-cycle opposing gaps, three-cycle reeds, a two-cycle corona pulse, warm glare, and a three-bird flock. The birds cross once per loop and flap at 30 cycles per loop. Three lens-flare rings slide together along the axis from the sun (two sweeps per loop), each growing by a pixel and twinkling on its own beat.

`sunset-cover-night.gif` is the same scene recoloured for dark mode with a luminance gradient map onto the record rack's navy, violet, pink, amber and neon-yellow palette (`night()` in `scripts/sunset_scene.py`). The README's `<picture>` element shows it when the viewer uses a dark theme.

### Solar-system skills scene

The CH mark is rendered from the checked-in `avatar-source.png`, which remains a required build input. Each of the seven planets is a tool from the featured projects, drawn as the real planet in the same position from the sun: Python, PyTorch, OpenCV and MediaPipe are Mercury, Venus, Earth and Mars inside the asteroid belt (AI / ML, cyan-tinted rings), and FastAPI, Next.js and LiveKit are Jupiter, Saturn and Uranus outside it (apps, violet-tinted rings); the legend is grouped the same way. Speeds follow Kepler's third law: all orbits share one plane tilted toward the viewer (ry/rx = 0.36), and a planet making n whole revolutions per 50.4-second loop sits at rx = 186 n^(-2/3) source pixels, so Mercury laps the sun ten times (5 s each), Venus seven, Earth five, Mars four, Jupiter three, Saturn two and Uranus once. The belt between Mars and Jupiter shears: rocks inside its middle make four revolutions per loop and rocks outside it three. Far-half planets pass behind the sun. The small rocky planets are plain dots; the giants are lit from the sun's side, with Jupiter's bands and turning red spot, Saturn's rings, and Uranus's pale band. Dotted moons: one for Earth, Jupiter's four large moons (24, 12, 6 and 3 orbits per loop, like the Io-Europa-Ganymede 1:2:4 resonance), and Titan for Saturn; each moon dims behind its planet. A static, ordered-dithered violet haze sits in two corners. Colours follow the record rack (`#0b1122` background, `#2c3555` frame). Sizes are not to scale. The comet has a gently twinkling four-point glare, completing eight sparkle cycles per loop, and a growing/shrinking trail. Near/far planets change size and highlight tint. Sun convection uses four/six cycles, the corona uses six, and stars use one/two/three. The scene title is drawn at scale 2.

### Project reef (archived)

The reef's fish and legend show the earlier project lineup and have not been regenerated.

| Project | Fish | Fin cycles per loop |
| --- | --- | ---: |
| G.U.A.R.D. | Blue puffer | 32 |
| GitReal | Purple striped reef fish | 40 |
| TeamTruth | Mint tetra school | 48 |
| ExamHub | Orange clownfish | 40 |

Fish enter and exit beyond either edge. Background kelp uses three cycles at amplitude 4; foreground kelp uses four at amplitude 6. Crab steps settle at turnarounds. Eight bubbles originate at the anchor, hull, or sponges; twelve follow ambient paths. The chain extends from the top edge to the anchor ring.

The puffer inflates by up to four source pixels for ten frames when the school first passes it, centered on frame 58. Twelve subtle caustic flecks use existing sand colors and complete four cycles. A real-text legend below the image complements the scale-2 title and the image's small color key.

## Rebuilding

Run from the repository root with Python 3.10+ and **Pillow==12.3.0**:

```sh
python -m pip install -r scripts/requirements.txt
python scripts/build_pixel_worlds.py --scene cover
python scripts/build_pixel_worlds.py --scene aquarium
python scripts/build_profile_art.py
```

The normal build reuses local avatar and icon inputs. `--refresh-icons` is an optional manual refresh of the cached Skill Icons strips. Visitors need no Python runtime or animation service.

## Social and technology icons

- `resume.svg`, `linkedin.svg`, `email.svg` — local branded buttons used in the README. The resume icon is Lucide's `file-text` (ISC license). `github.svg` is kept but no longer used.
- `stack-ai.svg`, `stack-backend.svg`, `stack-frontend.svg` — locally cached technology-logo strips, shown as labelled AI / ML, Backend & data, and Frontend & tools rows. Tools without a Skill Icons tile (MediaPipe, YOLO, LiveKit and others) are listed in text below them.
- Social paths: [Simple Icons v11.15.0](https://github.com/simple-icons/simple-icons/tree/11.15.0), distributed under [CC0](https://github.com/simple-icons/simple-icons/blob/11.15.0/LICENSE.md).
- `icon-rocket.svg`, `icon-wrench.svg` — section heading icons, drawn from [Lucide](https://lucide.dev) (ISC license).
- Tech tiles: [Skill Icons](https://github.com/tandpfun/skill-icons), with the included [MIT license](SKILL_ICONS_LICENSE.txt).

## WebP and future work

The published README uses GIFs and static PNGs. Animated WebP is not generated or selected: it must first pass a scratch public GitHub repository test in light mode, dark mode, and on mobile. The interactive project CD player is also deferred. See [future ideas](../docs/FUTURE_IDEAS.md).

See [the design notes](../docs/PROFILE_DESIGN.md) for reference links and validation measurements.
